#pragma once

// Small value types shared by every part of the engine.

#include <cstdint>
#include <optional>
#include <string_view>

namespace frostline {

#ifdef FROSTLINE_VERSION
inline constexpr std::string_view kEngineVersion = FROSTLINE_VERSION;
#else
inline constexpr std::string_view kEngineVersion = "dev";
#endif

// Bump when a bot-facing message changes in a way old bots cannot handle.
inline constexpr int kProtocolVersion = 1;
// Bump when the replay layout changes; the web viewer checks this field.
inline constexpr int kReplayFormat = 1;

inline constexpr int kPlayerCount = 2;
inline constexpr int kNoPlayer = -1;

// Grid coordinates: x grows to the east (right), y grows to the south (down).
struct Vec2 {
  int x = 0;
  int y = 0;

  friend bool operator==(const Vec2&, const Vec2&) = default;
};

enum class Direction : std::uint8_t { Stay, North, East, South, West };

enum class Tile : std::uint8_t {
  Snow,     // '.' open ground
  Rock,     // '#' impassable
  Pine,     // 'T' impassable, decorative variant of rock
  Crystal,  // '*' open ground that pays income to its owner
  Base,     // 'A' / 'B' a player's spawn point
};

constexpr Vec2 step(Vec2 from, Direction dir) {
  switch (dir) {
    case Direction::North: return {from.x, from.y - 1};
    case Direction::East: return {from.x + 1, from.y};
    case Direction::South: return {from.x, from.y + 1};
    case Direction::West: return {from.x - 1, from.y};
    case Direction::Stay: break;
  }
  return from;
}

constexpr std::optional<Direction> parse_direction(std::string_view text) {
  if (text == "N") return Direction::North;
  if (text == "E") return Direction::East;
  if (text == "S") return Direction::South;
  if (text == "W") return Direction::West;
  if (text == "STAY") return Direction::Stay;
  return std::nullopt;
}

constexpr int opponent(int player) {
  return 1 - player;
}

}  // namespace frostline
