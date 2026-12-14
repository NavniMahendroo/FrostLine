#pragma once

// Maps are JSON files whose "rows" field draws the grid as text:
//   '.' snow   '#' rock   'T' pine   '*' crystal   'A' base of player 0   'B' base of player 1
// Loading checks both structure (legal characters, one base each) and
// fairness (mirror symmetry, everything reachable), so a map that loads is playable.

#include <array>
#include <filesystem>
#include <optional>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>

#include "frostline/types.hpp"

namespace frostline {

inline constexpr int kMinMapSide = 8;
inline constexpr int kMaxMapSide = 64;

struct Map {
  std::string name;
  std::string author;
  std::string description;
  int width = 0;
  int height = 0;
  std::vector<std::string> rows;  // as written in the file; copied into replays
  std::vector<Tile> tiles;        // row-major, width * height
  std::array<Vec2, kPlayerCount> bases{};
  std::vector<Vec2> crystals;  // in row-major order

  [[nodiscard]] bool in_bounds(Vec2 p) const { return p.x >= 0 && p.y >= 0 && p.x < width && p.y < height; }
  [[nodiscard]] std::size_t index(Vec2 p) const {
    return static_cast<std::size_t>(p.y) * static_cast<std::size_t>(width) + static_cast<std::size_t>(p.x);
  }
  [[nodiscard]] Tile at(Vec2 p) const { return tiles[index(p)]; }
  // True when a unit may stand on the tile (inside the grid and not rock/pine).
  [[nodiscard]] bool passable(Vec2 p) const {
    if (!in_bounds(p)) return false;
    const Tile t = at(p);
    return t != Tile::Rock && t != Tile::Pine;
  }
};

struct MapLoadResult {
  std::optional<Map> map;           // set only when errors is empty
  std::vector<std::string> errors;  // human-readable, one problem per entry
};

// Parses and fully validates a map document.
MapLoadResult parse_map(const nlohmann::json& doc);

// Reads a file, then calls parse_map. I/O and JSON syntax errors are reported in `errors`.
MapLoadResult load_map_file(const std::filesystem::path& path);

// Fairness checks on an already-parsed grid. Exposed separately for tests.
std::vector<std::string> check_fairness(const Map& map);

}  // namespace frostline
