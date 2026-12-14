#pragma once

// A match spec is the JSON file the CLI receives: which map, which bots, which
// limits. The Python tooling writes these; you can also write one by hand.
// Example: engine/tests/data/example_match.json

#include <array>
#include <filesystem>
#include <optional>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>

#include "frostline/controller.hpp"
#include "frostline/game.hpp"
#include "frostline/referee.hpp"

namespace frostline {

struct BotEntry {
  PlayerInfo info;
  BotLaunch launch;
};

struct MatchSpec {
  std::filesystem::path map_path;
  GameConfig config;
  RefereeOptions options;
  std::array<BotEntry, kPlayerCount> bots;
  std::filesystem::path replay_path;  // empty: do not write a replay file
  std::filesystem::path log_dir;      // empty: discard bot stderr
};

struct SpecResult {
  std::optional<MatchSpec> spec;
  std::vector<std::string> errors;
};

SpecResult parse_match_spec(const nlohmann::json& doc);

}  // namespace frostline
