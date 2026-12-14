#pragma once

// Bot-facing messages. Every message is one line of JSON; the schemas in
// protocol/*.schema.json are the contract and docs/PROTOCOL.md explains them.

#include <cstdint>
#include <optional>
#include <string>
#include <string_view>

#include <nlohmann/json.hpp>

#include "frostline/game.hpp"

namespace frostline {

struct MatchInfo {
  std::uint32_t seed = 0;
  int turn_ms = 250;
  std::array<std::string, kPlayerCount> player_names;
};

nlohmann::json make_init_message(const GameState& state, int player, const MatchInfo& info);
nlohmann::json make_turn_message(const GameState& state, int player);
nlohmann::json make_end_message(std::optional<int> winner, std::string_view reason,
                                const std::array<int, kPlayerCount>& scores);

// Accepts {"type": "ready", "name": "..."}; returns the bot's display name
// (empty if it gave none) or nullopt if the line is not a ready message.
std::optional<std::string> parse_ready(std::string_view line);

struct ParsedReply {
  bool ok = false;          // false: the line was not a usable reply at all
  std::string error;        // why ok is false
  PlayerOrders orders;      // valid orders only
  std::optional<int> turn;  // echoed turn number, if the bot sent one
  int invalid_entries = 0;  // malformed orders that were skipped
};

// Lenient on purpose: bad individual orders are skipped and counted, so one
// typo costs a unit's move, not the whole turn.
ParsedReply parse_reply(std::string_view line);

}  // namespace frostline
