# Rules

The player who owns more tiles after the last turn wins. Everything below explains how tiles change hands. The engine
implements these rules in [engine/src/game.cpp](../engine/src/game.cpp); if this page and the code disagree, the code
is right and this page has a bug.

## The map

A rectangular grid between 8x8 and 64x64 tiles. Coordinates are `(x, y)` with `x` growing east and `y` growing south;
`(0, 0)` is the top-left corner.

| Symbol | Tile | Walkable |
| --- | --- | --- |
| `.` | Snow | yes |
| `#` | Rock | no |
| `T` | Pine | no |
| `*` | Crystal: pays income to its owner | yes |
| `A` | Player 0's base (Amber) | yes, for player 0 |
| `B` | Player 1's base (Tide) | yes, for player 1 |

Every map is symmetric, so neither side has an advantage.

## Default settings

| Setting | Value |
| --- | --- |
| Turns | 300 |
| Starting energy | 10 |
| Spawn cost | 10 energy |
| Base income | 1 energy per turn |
| Crystal income | 1 energy per owned crystal per turn |
| Unit cap | 50 per player |
| Time per turn | 300 ms (the engine default is 250 ms) |

Each player starts with one unit on its base and owns only its base tile.

## A turn

Both bots see the same state and answer at the same time. The engine then resolves the turn in this order:

1. **Orders.** Each unit may move `N`, `E`, `S`, `W` or `STAY`. Units without an order stay. Orders for units that
   don't exist, belong to the enemy, or were already ordered this turn are ignored and counted.
2. **Move.** All units move at once. A move into a wall or off the map becomes `STAY`. A unit that ends its move on
   the **enemy base is destroyed**.
3. **Spawn.** If a bot asked to spawn and has enough energy and is under the unit cap, it pays the cost and a new unit
   appears on its base. New units act from the next turn.
4. **Clash.** On every tile where both players have units, the bigger group wins and loses as many units as the smaller
   group had; the smaller group is wiped out. Equal groups destroy each other. Within a group, the newest units (highest
   ids) fall first.
5. **Claim.** Every tile with a surviving unit becomes its owner's. Tiles stay owned until an enemy unit claims them.
6. **Income.** Each player gains base income plus crystal income for every crystal it owns.

Units of the same player can share a tile. Units that swap places in one turn pass through each other; only units that
**end** on the same tile clash.

## End of the match

After the last turn, the player with more tiles wins. Equal tiles is a draw.

A match also ends early by **forfeit**:

- A bot that crashes, exits, or stops reading its input forfeits at once.
- A bot that times out or sends a reply that isn't valid JSON gets a strike; **3 strikes** forfeit.
- A bot that doesn't answer `init` with `ready` within 3 seconds forfeits.

If both players forfeit on the same turn, nobody wins.
