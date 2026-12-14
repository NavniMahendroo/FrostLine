#pragma once

// The referee drives a match: handshake, one request/reply round per turn,
// time limits, strikes, and the replay record. It talks to bots only through
// the Controller interface, so tests can run it with scripted fakes.

#include <array>
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>

#include "frostline/controller.hpp"
#include "frostline/game.hpp"

namespace frostline {

struct RefereeOptions {
  int turn_ms = 250;    // reply budget per turn
  int init_ms = 3000;   // budget for the handshake (interpreters need time to start)
  int max_strikes = 3;  // timeouts or malformed replies before a forfeit
  std::uint32_t seed = 0;
};

struct PlayerInfo {
  std::string name;
  nlohmann::json meta = nlohmann::json::object();  // passed through to the replay (e.g. avatar)
};

struct Fault {
  int player = kNoPlayer;
  int turn = 0;
  std::string kind;  // "init", "timeout", "malformed", "crash"
  std::string detail;
};

struct MatchOutcome {
  std::optional<int> winner;  // nullopt: draw
  std::string reason;         // "score", "draw" or "forfeit"
  std::array<int, kPlayerCount> scores{};
  int turns = 0;
  std::vector<Fault> faults;
  std::array<int, kPlayerCount> ignored_orders{};
  nlohmann::json replay;  // full record for the viewer (see protocol/replay.schema.json)
};

MatchOutcome run_match(const Map& map, const GameConfig& config, const RefereeOptions& options,
                       const std::array<Controller*, kPlayerCount>& bots,
                       const std::array<PlayerInfo, kPlayerCount>& players);

// The replay's "result" object, also printed by the CLI as the match summary.
nlohmann::json outcome_summary(const MatchOutcome& outcome);

}  // namespace frostline
