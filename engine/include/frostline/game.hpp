#pragma once

// The rules of Frostline, with no I/O. GameState::apply_turn is a pure step
// function: same state + same orders always produce the same next state.
// docs/RULES.md describes these rules for players; keep the two in sync.

#include <array>
#include <cstdint>
#include <optional>
#include <vector>

#include "frostline/map.hpp"
#include "frostline/types.hpp"

namespace frostline {

struct GameConfig {
  int max_turns = 300;
  int start_energy = 10;
  int spawn_cost = 10;
  int base_income = 1;     // energy per turn from owning your base
  int crystal_income = 1;  // energy per turn for each crystal you own
  int max_units = 50;      // per player
};

struct Unit {
  int id = 0;
  int owner = kNoPlayer;
  Vec2 pos;
};

struct Order {
  int unit_id = 0;
  Direction move = Direction::Stay;
};

struct PlayerOrders {
  std::vector<Order> moves;
  bool spawn = false;
};

enum class EventType : std::uint8_t {
  Spawn,        // a unit appeared on its base
  Clash,        // opposing units met on a tile; `losses` says how many each side lost
  BaseDefense,  // a unit walked onto the enemy base and was destroyed
};

struct Event {
  EventType type = EventType::Spawn;
  Vec2 pos;
  int player = kNoPlayer;                  // Spawn, BaseDefense
  int unit = 0;                            // Spawn, BaseDefense
  std::array<int, kPlayerCount> losses{};  // Clash
};

struct Claim {
  Vec2 pos;
  int owner = kNoPlayer;
};

struct TurnResult {
  std::vector<Event> events;
  std::vector<Claim> claims;                       // tiles whose owner changed this turn
  std::array<int, kPlayerCount> ignored_orders{};  // orders for missing/enemy/duplicate units
};

class GameState {
 public:
  GameState(Map map, GameConfig config);

  [[nodiscard]] const Map& map() const { return map_; }
  [[nodiscard]] const GameConfig& config() const { return config_; }
  [[nodiscard]] int turn() const { return turn_; }
  [[nodiscard]] bool finished() const { return turn_ >= config_.max_turns; }
  [[nodiscard]] const std::vector<Unit>& units() const { return units_; }  // sorted by id
  [[nodiscard]] const std::array<int, kPlayerCount>& energy() const { return energy_; }
  [[nodiscard]] int owner_at(Vec2 p) const { return owners_[map_.index(p)]; }
  [[nodiscard]] int unit_count(int player) const;
  [[nodiscard]] std::array<int, kPlayerCount> scores() const;  // owned tiles per player
  // Player with the higher score, or nullopt for a draw.
  [[nodiscard]] std::optional<int> leader() const;

  // Plays one turn: move, spawn, clash, claim, income. See docs/RULES.md.
  TurnResult apply_turn(const std::array<PlayerOrders, kPlayerCount>& orders);

 private:
  Map map_;
  GameConfig config_;
  int turn_ = 0;
  int next_unit_id_ = 1;
  std::vector<Unit> units_;
  std::vector<int> owners_;  // kNoPlayer, 0 or 1 per tile
  std::array<int, kPlayerCount> energy_{};
};

}  // namespace frostline
