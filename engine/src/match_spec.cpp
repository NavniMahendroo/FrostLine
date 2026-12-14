#include "frostline/match_spec.hpp"

#include <cstdint>

namespace frostline {
namespace {

using nlohmann::json;

constexpr std::size_t kMaxBotNameLength = 40;

// Reads an optional integer field, enforcing [min, max]. Leaves `target` untouched when absent.
template <typename T>
void read_int(const json& doc, const char* key, T& target, long long min, long long max,
              std::vector<std::string>& errors, const std::string& where) {
  if (!doc.contains(key)) return;
  const json& value = doc[key];
  if (!value.is_number_integer() || value.get<long long>() < min || value.get<long long>() > max) {
    errors.push_back(where + "\"" + key + "\" must be an integer between " + std::to_string(min) + " and " +
                     std::to_string(max));
    return;
  }
  target = static_cast<T>(value.get<long long>());
}

// File names for bot logs come from bot names, so keep them filesystem-safe.
std::string safe_file_stem(const std::string& name) {
  std::string out;
  for (const char c : name) {
    const bool ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-' || c == '_';
    out.push_back(ok ? c : '_');
  }
  return out.empty() ? "bot" : out;
}

void parse_bot(const json& doc, std::size_t index, BotEntry& bot, std::vector<std::string>& errors) {
  const std::string where = "bots[" + std::to_string(index) + "]: ";
  if (!doc.is_object()) {
    errors.push_back(where + "must be an object");
    return;
  }
  if (!doc.contains("name") || !doc["name"].is_string() || doc["name"].get<std::string>().empty() ||
      doc["name"].get<std::string>().size() > kMaxBotNameLength) {
    errors.push_back(where + "\"name\" must be a string of 1-40 characters");
  } else {
    bot.info.name = doc["name"].get<std::string>();
  }

  if (!doc.contains("command") || !doc["command"].is_array() || doc["command"].empty()) {
    errors.push_back(where + "\"command\" must be a non-empty array of strings");
  } else {
    for (const json& part : doc["command"]) {
      if (!part.is_string()) {
        errors.push_back(where + "every \"command\" entry must be a string");
        break;
      }
      bot.launch.command.push_back(part.get<std::string>());
    }
  }

  if (doc.contains("cwd")) {
    if (doc["cwd"].is_string())
      bot.launch.working_dir = doc["cwd"].get<std::string>();
    else
      errors.push_back(where + "\"cwd\" must be a string");
  }
  if (doc.contains("meta")) {
    if (doc["meta"].is_object())
      bot.info.meta = doc["meta"];
    else
      errors.push_back(where + "\"meta\" must be an object");
  }
}

}  // namespace

SpecResult parse_match_spec(const json& doc) {
  SpecResult result;
  auto& errors = result.errors;
  if (!doc.is_object()) {
    errors.emplace_back("match spec must be a JSON object");
    return result;
  }

  MatchSpec spec;
  if (!doc.contains("map") || !doc["map"].is_string()) {
    errors.emplace_back("\"map\" must be the path to a map file");
  } else {
    spec.map_path = doc["map"].get<std::string>();
  }

  read_int(doc, "seed", spec.options.seed, 0, UINT32_MAX, errors, "");
  read_int(doc, "turn_ms", spec.options.turn_ms, 10, 10'000, errors, "");
  read_int(doc, "init_ms", spec.options.init_ms, 100, 60'000, errors, "");
  read_int(doc, "max_strikes", spec.options.max_strikes, 1, 100, errors, "");

  if (doc.contains("rules")) {
    const json& rules = doc["rules"];
    if (!rules.is_object()) {
      errors.emplace_back("\"rules\" must be an object");
    } else {
      GameConfig& cfg = spec.config;
      read_int(rules, "max_turns", cfg.max_turns, 1, 2000, errors, "rules: ");
      read_int(rules, "start_energy", cfg.start_energy, 0, 1000, errors, "rules: ");
      read_int(rules, "spawn_cost", cfg.spawn_cost, 1, 1000, errors, "rules: ");
      read_int(rules, "base_income", cfg.base_income, 0, 100, errors, "rules: ");
      read_int(rules, "crystal_income", cfg.crystal_income, 0, 100, errors, "rules: ");
      read_int(rules, "max_units", cfg.max_units, 1, 500, errors, "rules: ");
    }
  }

  if (!doc.contains("bots") || !doc["bots"].is_array() || doc["bots"].size() != kPlayerCount) {
    errors.emplace_back("\"bots\" must be an array of exactly two bots");
  } else {
    for (std::size_t i = 0; i < kPlayerCount; ++i) parse_bot(doc["bots"][i], i, spec.bots[i], errors);
  }

  if (doc.contains("replay")) {
    if (doc["replay"].is_string())
      spec.replay_path = doc["replay"].get<std::string>();
    else
      errors.emplace_back("\"replay\" must be a file path");
  }
  if (doc.contains("log_dir")) {
    if (doc["log_dir"].is_string())
      spec.log_dir = doc["log_dir"].get<std::string>();
    else
      errors.emplace_back("\"log_dir\" must be a directory path");
  }

  if (!errors.empty()) return result;

  if (!spec.log_dir.empty()) {
    for (std::size_t i = 0; i < kPlayerCount; ++i) {
      const std::string file = "p" + std::to_string(i) + "-" + safe_file_stem(spec.bots[i].info.name) + ".log";
      spec.bots[i].launch.stderr_path = (spec.log_dir / file).string();
    }
  }
  result.spec = std::move(spec);
  return result;
}

}  // namespace frostline
