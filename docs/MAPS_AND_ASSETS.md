# Maps and assets

## Maps

Maps are JSON files in `maps/`. The grid is drawn as text, one string per row:

```json
{
  "name": "First Snow",
  "author": "your-github-handle",
  "description": "One or two sentences about what makes this map play differently.",
  "rows": [
    "................",
    ".A.......#......",
    "..."
  ]
}
```

| Symbol | Tile |
| --- | --- |
| `.` | Snow |
| `#` | Rock (wall) |
| `T` | Pine (wall, looks different) |
| `*` | Crystal |
| `A` / `B` | Bases for player 0 / 1 |

A map must:

- be between 8x8 and 64x64, with every row the same length;
- have exactly one `A`, one `B` and at least one `*`;
- look the same after a 180-degree rotation, a left-right mirror or a top-bottom mirror, with `A` and `B` swapping
  (rock and pine count as the same wall);
- let base A reach base B and every crystal.

`arena check --maps-only` runs these checks. Tip: draw half the map and mirror it in a small script, the way
`scripts/` builds the art.

## Avatars

Avatars are pixel creatures that stand on the battlefield. They live in `assets/avatars/`:

| Folder | Contents |
| --- | --- |
| `builtin/` | Drawn by the project in `scripts/generate_assets.py` |
| `community/` | Contributed through pull requests |
| `uploads/` | Made in the avatar studio on a running server; not committed |

Rules for contributed avatars:

- 16x16 PNG with a transparent background (24x24 and 32x32 also work).
- A 1px dark outline (`#2b2421`) and colours from [assets/palette.json](../assets/palette.json).
- A head-and-shoulders view facing the viewer, so every creature reads clearly on a tile.
- File name in lowercase with dashes: `arctic-hare.png`.
- Your own work (or CC0 / CC BY with credit in [assets/CREDITS.md](../assets/CREDITS.md)).

## Tiles and effects

Tiles (`assets/tiles/`) and effects (`assets/effects/`) are also 16x16 and drawn in `scripts/generate_assets.py`.
Changing one changes how every match looks, so open an issue with a screenshot before sending a pull request.

To regenerate everything after editing the script:

```bash
python scripts/generate_assets.py
```
