#include "frostline/game.hpp"
#include "test_helpers.hpp"

using namespace frostline;
using frostline::testing::kCornerMap;
using frostline::testing::kDuelMap;
using frostline::testing::make_map;

namespace {

PlayerOrders move(int unit, Direction dir, bool spawn = false) {
  return {{{unit, dir}}, spawn};
}

const Unit* find_unit(const GameState& state, int id) {
  for (const Unit& u : state.units()) {
    if (u.id == id) return &u;
  }
  return nullptr;
}

}  // namespace

TEST_CASE("initial state: one unit and one owned tile per player") {
  const GameState state(make_map(kCornerMap), GameConfig{});
  REQUIRE(state.units().size() == 2);
  CHECK(state.units()[0].id == 1);
  CHECK(state.units()[0].owner == 0);
  CHECK(state.units()[1].pos == Vec2{7, 7});
  CHECK(state.energy() == std::array<int, 2>{10, 10});
  CHECK(state.scores() == std::array<int, 2>{1, 1});
  CHECK(state.turn() == 0);
  CHECK_FALSE(state.leader().has_value());
}

TEST_CASE("units move, claim tiles and are blocked by walls and edges") {
  GameState state(make_map(kCornerMap), GameConfig{});

  const TurnResult first = state.apply_turn({move(1, Direction::East), move(2, Direction::West)});
  CHECK(find_unit(state, 1)->pos == Vec2{1, 0});
  CHECK(state.owner_at({1, 0}) == 0);
  CHECK(state.scores() == std::array<int, 2>{2, 2});
  CHECK(first.claims.size() == 2);

  state.apply_turn({move(1, Direction::North), PlayerOrders{}});  // off the top edge
  CHECK(find_unit(state, 1)->pos == Vec2{1, 0});
}

TEST_CASE("income pays the base plus every owned crystal") {
  GameState state(make_map(kDuelMap), GameConfig{});
  // Player 0's unit walks from (2,3) to the crystal at (2,1).
  state.apply_turn({move(1, Direction::North), {}});
  CHECK(state.energy()[0] == 11);
  state.apply_turn({move(1, Direction::North), {}});
  CHECK(state.owner_at({2, 1}) == 0);
  CHECK(state.energy()[0] == 13);  // 11 + base 1 + crystal 1
  CHECK(state.energy()[1] == 12);
}

TEST_CASE("spawning costs energy and respects the unit cap") {
  GameConfig config;
  config.max_units = 2;
  GameState state(make_map(kCornerMap), config);

  const TurnResult result = state.apply_turn({PlayerOrders{{}, true}, {}});
  CHECK(state.unit_count(0) == 2);
  CHECK(state.energy()[0] == 1);  // 10 - 10 + 1 income
  REQUIRE(result.events.size() == 1);
  CHECK(result.events[0].type == EventType::Spawn);

  state.apply_turn({PlayerOrders{{}, true}, {}});  // too poor now
  CHECK(state.unit_count(0) == 2);

  GameState rich(make_map(kCornerMap), GameConfig{.start_energy = 100, .max_units = 2});
  rich.apply_turn({PlayerOrders{{}, true}, {}});
  rich.apply_turn({PlayerOrders{{}, true}, {}});  // at the cap
  CHECK(rich.unit_count(0) == 2);
}

TEST_CASE("equal groups wipe each other out") {
  GameState state(make_map(kDuelMap), GameConfig{});
  state.apply_turn({move(1, Direction::East), move(2, Direction::West)});  // (3,3) and (4,3)
  const TurnResult result = state.apply_turn({move(1, Direction::East), {}});
  CHECK(state.units().empty());
  REQUIRE(result.events.size() == 1);
  CHECK(result.events[0].type == EventType::Clash);
  CHECK(result.events[0].losses == std::array<int, 2>{1, 1});
  CHECK(state.owner_at({4, 3}) == 1);  // nobody survived to re-claim it
}

TEST_CASE("the bigger group survives, losing its highest ids first") {
  GameState state(make_map(kDuelMap), GameConfig{});
  state.apply_turn({move(1, Direction::East, /*spawn=*/true), move(2, Direction::West)});  // unit 3 spawns
  state.apply_turn({move(3, Direction::East), {}});                                        // units 1 and 3 share (3,3)
  state.apply_turn({PlayerOrders{{{1, Direction::East}, {3, Direction::East}}, false}, {}});

  REQUIRE(state.units().size() == 1);
  CHECK(state.units()[0].id == 1);
  CHECK(state.units()[0].pos == Vec2{4, 3});
  CHECK(state.owner_at({4, 3}) == 0);
}

TEST_CASE("walking onto the enemy base destroys the unit") {
  GameState state(make_map(kDuelMap), GameConfig{});
  state.apply_turn({move(1, Direction::North), move(2, Direction::West)});
  state.apply_turn({PlayerOrders{}, move(2, Direction::West)});
  const TurnResult result = state.apply_turn({PlayerOrders{}, move(2, Direction::West)});  // onto (2,3)
  CHECK(find_unit(state, 2) == nullptr);
  REQUIRE(result.events.size() == 1);
  CHECK(result.events[0].type == EventType::BaseDefense);
  CHECK(state.owner_at({2, 3}) == 0);
}

TEST_CASE("orders for missing, enemy or already-ordered units are ignored") {
  GameState state(make_map(kCornerMap), GameConfig{});
  const PlayerOrders sneaky{{{2, Direction::North}, {99, Direction::East}, {1, Direction::East}, {1, Direction::South}},
                            false};
  const TurnResult result = state.apply_turn({sneaky, {}});
  CHECK(result.ignored_orders[0] == 3);
  CHECK(find_unit(state, 1)->pos == Vec2{1, 0});  // first valid order won
  CHECK(find_unit(state, 2)->pos == Vec2{7, 7});
}

TEST_CASE("the game ends after max_turns and the leader wins") {
  GameState state(make_map(kCornerMap), GameConfig{.max_turns = 2});
  state.apply_turn({move(1, Direction::East), {}});
  CHECK_FALSE(state.finished());
  state.apply_turn({move(1, Direction::East), {}});
  CHECK(state.finished());
  CHECK(state.leader() == 0);
}

TEST_CASE("identical inputs produce identical games") {
  auto play = [] {
    GameState state(make_map(kDuelMap), GameConfig{});
    for (int t = 0; t < 30; ++t) {
      const Direction d = t % 3 == 0 ? Direction::North : Direction::East;
      PlayerOrders a{{}, true};
      PlayerOrders b{{}, true};
      for (const Unit& u : state.units()) (u.owner == 0 ? a : b).moves.push_back({u.id, d});
      state.apply_turn({a, b});
    }
    return state;
  };
  const GameState first = play();
  const GameState second = play();
  REQUIRE(first.units().size() == second.units().size());
  for (std::size_t i = 0; i < first.units().size(); ++i) {
    CHECK(first.units()[i].id == second.units()[i].id);
    CHECK(first.units()[i].pos == second.units()[i].pos);
  }
  CHECK(first.scores() == second.scores());
  CHECK(first.energy() == second.energy());
}
