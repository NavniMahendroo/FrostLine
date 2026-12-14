// Ironclad: the C++ starter bot.
//
// Strategy: every unit walks to the nearest tile we do not own yet, and units
// reserve their targets so they fan out instead of chasing the same tile.
// Crystals within a few steps are preferred because they pay income.
//
// Protocol in one breath: read one JSON line from stdin, write one JSON line to
// stdout, flush. Log to stderr only. See docs/PROTOCOL.md.

#include <array>
#include <deque>
#include <iostream>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include <nlohmann/json.hpp>

using nlohmann::json;

namespace {

constexpr int kCrystalDetour = 6;  // go for a crystal if it is at most this many steps away

struct Point {
  int x = 0;
  int y = 0;
  auto operator<=>(const Point&) const = default;
};

constexpr std::array<std::pair<const char*, Point>, 4> kSteps{
    {{"N", {0, -1}}, {"E", {1, 0}}, {"S", {0, 1}}, {"W", {-1, 0}}}};

struct World {
  int me = 0;
  int width = 0;
  int height = 0;
  int spawn_cost = 10;
  std::vector<std::string> rows;    // static map
  std::vector<std::string> owners;  // '.', '0' or '1' per tile, refreshed each turn
  Point enemy_base;

  [[nodiscard]] char tile(Point p) const { return rows[static_cast<std::size_t>(p.y)][static_cast<std::size_t>(p.x)]; }
  [[nodiscard]] char owner(Point p) const {
    return owners[static_cast<std::size_t>(p.y)][static_cast<std::size_t>(p.x)];
  }

  // Walkable and safe: inside the map, not a wall, not the enemy base (which destroys units).
  [[nodiscard]] bool safe(Point p) const {
    if (p.x < 0 || p.y < 0 || p.x >= width || p.y >= height) return false;
    const char t = tile(p);
    return t != '#' && t != 'T' && p != enemy_base;
  }
};

struct Route {
  std::string first_step;
  Point goal;
  int distance = 0;
};

// Breadth-first search from `start` to the closest tile accepted by `is_goal`.
template <typename Goal>
std::optional<Route> nearest(const World& world, Point start, Goal is_goal) {
  std::vector<std::vector<int>> seen(static_cast<std::size_t>(world.height),
                                     std::vector<int>(static_cast<std::size_t>(world.width), -1));
  std::deque<std::pair<Point, Route>> queue;
  seen[static_cast<std::size_t>(start.y)][static_cast<std::size_t>(start.x)] = 0;
  queue.push_back({start, Route{"STAY", start, 0}});
  while (!queue.empty()) {
    auto [here, route] = queue.front();
    queue.pop_front();
    if (route.distance > 0 && is_goal(here)) return route;
    for (const auto& [name, delta] : kSteps) {
      const Point next{here.x + delta.x, here.y + delta.y};
      if (!world.safe(next) || seen[static_cast<std::size_t>(next.y)][static_cast<std::size_t>(next.x)] >= 0) continue;
      seen[static_cast<std::size_t>(next.y)][static_cast<std::size_t>(next.x)] = route.distance + 1;
      queue.push_back({next, Route{route.distance == 0 ? name : route.first_step, next, route.distance + 1}});
    }
  }
  return std::nullopt;
}

json decide(World& world, const json& turn) {
  world.owners = turn["owners"].get<std::vector<std::string>>();
  const char mine = static_cast<char>('0' + world.me);

  std::set<Point> reserved;
  json orders = json::array();
  for (const json& unit : turn["units"]) {
    if (unit["owner"] != world.me) continue;
    const Point at{unit["x"].get<int>(), unit["y"].get<int>()};
    auto unclaimed = [&](Point p) { return world.owner(p) != mine && !reserved.contains(p); };
    auto unclaimed_crystal = [&](Point p) { return world.tile(p) == '*' && unclaimed(p); };

    std::optional<Route> route = nearest(world, at, unclaimed_crystal);
    if (!route || route->distance > kCrystalDetour) route = nearest(world, at, unclaimed);
    if (!route) continue;  // nothing left to claim: stay put
    reserved.insert(route->goal);
    orders.push_back({{"unit", unit["id"]}, {"move", route->first_step}});
  }

  const int energy = turn["energy"][static_cast<std::size_t>(world.me)].get<int>();
  return {{"turn", turn["turn"]}, {"orders", orders}, {"spawn", energy >= world.spawn_cost}};
}

}  // namespace

int main() {
  std::ios::sync_with_stdio(false);
  World world;
  std::string line;
  while (std::getline(std::cin, line)) {
    const json msg = json::parse(line, nullptr, /*allow_exceptions=*/false);
    if (!msg.is_object()) continue;
    const std::string type = msg.value("type", "");

    if (type == "init") {
      world.me = msg["you"].get<int>();
      world.width = msg["width"].get<int>();
      world.height = msg["height"].get<int>();
      world.spawn_cost = msg["spawn_cost"].get<int>();
      world.rows = msg["rows"].get<std::vector<std::string>>();
      const json& base = msg["bases"][static_cast<std::size_t>(1 - world.me)];
      world.enemy_base = {base[0].get<int>(), base[1].get<int>()};
      std::cout << json{{"type", "ready"}, {"name", "ironclad"}}.dump() << std::endl;  // endl flushes
    } else if (type == "turn") {
      std::cout << decide(world, msg).dump() << std::endl;
    } else if (type == "end") {
      std::cerr << "ironclad: match over, scores " << msg["scores"].dump() << '\n';
      break;
    }
  }
  return 0;
}
