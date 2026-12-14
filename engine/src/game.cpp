#include "frostline/game.hpp"

#include <algorithm>
#include <map>
#include <unordered_map>

namespace frostline {

GameState::GameState(Map map, GameConfig config)
    : map_(std::move(map)), config_(config), owners_(map_.tiles.size(), kNoPlayer) {
  for (int player = 0; player < kPlayerCount; ++player) {
    const Vec2 base = map_.bases[static_cast<std::size_t>(player)];
    owners_[map_.index(base)] = player;
    energy_[static_cast<std::size_t>(player)] = config_.start_energy;
    units_.push_back({next_unit_id_++, player, base});
  }
}

int GameState::unit_count(int player) const {
  return static_cast<int>(
      std::count_if(units_.begin(), units_.end(), [player](const Unit& u) { return u.owner == player; }));
}

std::array<int, kPlayerCount> GameState::scores() const {
  std::array<int, kPlayerCount> scores{};
  for (const int owner : owners_) {
    if (owner != kNoPlayer) ++scores[static_cast<std::size_t>(owner)];
  }
  return scores;
}

std::optional<int> GameState::leader() const {
  const auto s = scores();
  if (s[0] == s[1]) return std::nullopt;
  return s[0] > s[1] ? 0 : 1;
}

TurnResult GameState::apply_turn(const std::array<PlayerOrders, kPlayerCount>& orders) {
  TurnResult result;

  // 1. Collect one direction per unit. The first valid order for a unit wins;
  //    orders for units that are missing, not yours, or already ordered are ignored.
  std::unordered_map<int, int> owner_of;  // unit id -> owner
  for (const Unit& unit : units_) owner_of[unit.id] = unit.owner;

  std::unordered_map<int, Direction> moves;
  for (int player = 0; player < kPlayerCount; ++player) {
    for (const Order& order : orders[static_cast<std::size_t>(player)].moves) {
      const auto it = owner_of.find(order.unit_id);
      const bool owned = it != owner_of.end() && it->second == player;
      if (!owned || !moves.emplace(order.unit_id, order.move).second) {
        ++result.ignored_orders[static_cast<std::size_t>(player)];
      }
    }
  }

  // 2. Move every unit at once. Blocked moves become STAY; stepping onto the
  //    enemy base destroys the unit.
  std::vector<Unit> moved;
  moved.reserve(units_.size());
  for (Unit unit : units_) {
    const auto order = moves.find(unit.id);
    const Direction dir = order == moves.end() ? Direction::Stay : order->second;
    const Vec2 target = step(unit.pos, dir);
    if (map_.passable(target)) unit.pos = target;

    if (unit.pos == map_.bases[static_cast<std::size_t>(opponent(unit.owner))]) {
      result.events.push_back({EventType::BaseDefense, unit.pos, unit.owner, unit.id, {}});
      continue;
    }
    moved.push_back(unit);
  }
  units_ = std::move(moved);

  // 3. Spawn. New units appear on the base after movement, so they act next turn.
  for (int player = 0; player < kPlayerCount; ++player) {
    auto& energy = energy_[static_cast<std::size_t>(player)];
    if (!orders[static_cast<std::size_t>(player)].spawn) continue;
    if (energy < config_.spawn_cost || unit_count(player) >= config_.max_units) continue;
    energy -= config_.spawn_cost;
    const Unit unit{next_unit_id_++, player, map_.bases[static_cast<std::size_t>(player)]};
    units_.push_back(unit);
    result.events.push_back({EventType::Spawn, unit.pos, player, unit.id, {}});
  }

  // 4. Clash. Where both players share a tile, the bigger group survives minus
  //    the size of the smaller group (its highest-id units fall first); equal
  //    groups wipe each other out. std::map keeps tile order deterministic.
  std::map<std::size_t, std::array<std::vector<std::size_t>, kPlayerCount>> by_tile;
  for (std::size_t i = 0; i < units_.size(); ++i) {
    by_tile[map_.index(units_[i].pos)][static_cast<std::size_t>(units_[i].owner)].push_back(i);
  }
  std::vector<bool> dead(units_.size(), false);
  for (const auto& [tile, groups] : by_tile) {
    if (groups[0].empty() || groups[1].empty()) continue;
    const std::size_t smaller = std::min(groups[0].size(), groups[1].size());
    std::array<int, kPlayerCount> losses{};
    for (std::size_t player = 0; player < kPlayerCount; ++player) {
      const auto& group = groups[player];
      // Indices are in id order, so the last `smaller` entries are the highest ids.
      for (std::size_t k = group.size() - smaller; k < group.size(); ++k) dead[group[k]] = true;
      losses[player] = static_cast<int>(smaller);
    }
    result.events.push_back({EventType::Clash, units_[groups[0].front()].pos, kNoPlayer, 0, losses});
  }
  std::vector<Unit> survivors;
  survivors.reserve(units_.size());
  for (std::size_t i = 0; i < units_.size(); ++i) {
    if (!dead[i]) survivors.push_back(units_[i]);
  }
  units_ = std::move(survivors);

  // 5. Claim every tile a surviving unit stands on.
  for (const Unit& unit : units_) {
    int& owner = owners_[map_.index(unit.pos)];
    if (owner != unit.owner) {
      owner = unit.owner;
      result.claims.push_back({unit.pos, unit.owner});
    }
  }

  // 6. Income from the base plus every crystal owned.
  for (int player = 0; player < kPlayerCount; ++player) {
    int crystals = 0;
    for (const Vec2 crystal : map_.crystals) {
      if (owner_at(crystal) == player) ++crystals;
    }
    energy_[static_cast<std::size_t>(player)] += config_.base_income + crystals * config_.crystal_income;
  }

  ++turn_;
  return result;
}

}  // namespace frostline
