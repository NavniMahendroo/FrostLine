#include "frostline/protocol.hpp"

namespace frostline {
namespace {

using nlohmann::json;

json point(Vec2 p) {
  return json::array({p.x, p.y});
}

}  // namespace

json make_init_message(const GameState& state, int player, const MatchInfo& info) {
  const Map& map = state.map();
  const GameConfig& cfg = state.config();
  return {
      {"type", "init"},
      {"protocol", kProtocolVersion},
      {"you", player},
      {"seed", info.seed},
      {"width", map.width},
      {"height", map.height},
      {"rows", map.rows},
      {"bases", json::array({point(map.bases[0]), point(map.bases[1])})},
      {"players", info.player_names},
      {"max_turns", cfg.max_turns},
      {"turn_ms", info.turn_ms},
      {"spawn_cost", cfg.spawn_cost},
      {"max_units", cfg.max_units},
      {"base_income", cfg.base_income},
      {"crystal_income", cfg.crystal_income},
  };
}

json make_turn_message(const GameState& state, int player) {
  const Map& map = state.map();

  json units = json::array();
  for (const Unit& u : state.units()) {
    units.push_back({{"id", u.id}, {"owner", u.owner}, {"x", u.pos.x}, {"y", u.pos.y}});
  }

  // Ownership as text rows: '.' unowned, '0' player 0, '1' player 1.
  json owners = json::array();
  for (int y = 0; y < map.height; ++y) {
    std::string row(static_cast<std::size_t>(map.width), '.');
    for (int x = 0; x < map.width; ++x) {
      const int owner = state.owner_at({x, y});
      if (owner != kNoPlayer) row[static_cast<std::size_t>(x)] = static_cast<char>('0' + owner);
    }
    owners.push_back(std::move(row));
  }

  return {
      {"type", "turn"},
      {"turn", state.turn()},
      {"you", player},
      {"energy", state.energy()},
      {"scores", state.scores()},
      {"units", std::move(units)},
      {"owners", std::move(owners)},
  };
}

json make_end_message(std::optional<int> winner, std::string_view reason, const std::array<int, kPlayerCount>& scores) {
  return {
      {"type", "end"},
      {"winner", winner ? json(*winner) : json(nullptr)},
      {"reason", reason},
      {"scores", scores},
  };
}

std::optional<std::string> parse_ready(std::string_view line) {
  const json doc = json::parse(line, nullptr, /*allow_exceptions=*/false);
  if (!doc.is_object() || doc.value("type", "") != "ready") return std::nullopt;
  if (doc.contains("name") && doc["name"].is_string()) return doc["name"].get<std::string>();
  return std::string{};
}

ParsedReply parse_reply(std::string_view line) {
  ParsedReply reply;
  const json doc = json::parse(line, nullptr, /*allow_exceptions=*/false);
  if (doc.is_discarded()) {
    reply.error = "reply is not valid JSON";
    return reply;
  }
  if (!doc.is_object()) {
    reply.error = "reply must be a JSON object";
    return reply;
  }

  if (doc.contains("turn")) {
    if (!doc["turn"].is_number_integer()) {
      reply.error = "\"turn\" must be an integer";
      return reply;
    }
    reply.turn = doc["turn"].get<int>();
  }

  if (doc.contains("orders")) {
    if (!doc["orders"].is_array()) {
      reply.error = "\"orders\" must be an array";
      return reply;
    }
    for (const json& entry : doc["orders"]) {
      const bool well_formed = entry.is_object() && entry.contains("unit") && entry["unit"].is_number_integer() &&
                               entry.contains("move") && entry["move"].is_string();
      const auto dir = well_formed ? parse_direction(entry["move"].get<std::string>()) : std::nullopt;
      if (!dir) {
        ++reply.invalid_entries;
        continue;
      }
      reply.orders.moves.push_back({entry["unit"].get<int>(), *dir});
    }
  }

  if (doc.contains("spawn")) {
    if (doc["spawn"].is_boolean())
      reply.orders.spawn = doc["spawn"].get<bool>();
    else
      ++reply.invalid_entries;
  }

  reply.ok = true;
  return reply;
}

}  // namespace frostline
