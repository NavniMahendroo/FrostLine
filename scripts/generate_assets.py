"""Draws the built-in pixel art from text grids and writes PNGs into assets/.

Each sprite is 16x16 characters; every character is a palette key below.
To add a creature: copy one of the grids, edit it, add it to AVATARS, run

    python scripts/generate_assets.py

and commit the PNG it writes. Hand-drawn PNGs are welcome too; see
docs/MAPS_AND_ASSETS.md for the size and palette rules.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

# Natural palette shared by every sprite (and by the avatar pixelator).
PALETTE: dict[str, tuple[int, int, int]] = {
    "k": (43, 36, 33),  # ink outline
    "w": (237, 242, 239),  # snow
    "h": (252, 253, 252),  # highlight
    "l": (204, 214, 211),  # snow shadow / light stone
    "g": (158, 164, 161),  # stone
    "d": (106, 113, 112),  # dark stone
    "o": (217, 140, 95),  # fox orange
    "O": (181, 96, 60),  # deep orange
    "r": (142, 59, 46),  # red brown
    "b": (143, 107, 79),  # bark
    "B": (110, 84, 67),  # dark bark
    "t": (209, 176, 138),  # tan
    "y": (230, 207, 134),  # straw
    "Y": (201, 162, 74),  # gold
    "p": (229, 179, 168),  # blush
    "n": (52, 80, 107),  # deep water
    "s": (79, 122, 148),  # steel blue
    "i": (127, 166, 189),  # ice
    "I": (182, 208, 221),  # pale ice
    "G": (61, 74, 62),  # pine shadow
    "m": (79, 107, 69),  # pine
    "M": (111, 143, 85),  # moss
    "T": (63, 127, 147),  # team Tide (player 1)
    "A": (196, 131, 42),  # team Amber (player 0)
}

AVATARS: dict[str, list[str]] = {
    "frost-fox": [
        "................",
        "..kk........kk..",
        ".kOok......koOk.",
        ".kOpok....kopOk.",
        ".kOoookkkkoooOk.",
        "..kooooooooook..",
        ".kooooooooooook.",
        ".kowkkwoowkkwok.",
        ".kowkhwoowkhwok.",
        ".koowwwkkwwwook.",
        "..kowwwwwwwwok..",
        "...kowwppwwok...",
        "....kowwwwok....",
        ".....kkwwkk.....",
        ".......kk.......",
        "................",
    ],
    "snow-owl": [
        "................",
        "...kk......kk...",
        "..kwlk....klwk..",
        "..kwwwkkkkwwwk..",
        ".kwwwwwwwwwwwwk.",
        ".kwkkkwwwwkkkwk.",
        ".kkYYYkwwkYYYkk.",
        ".kkYkhkwwkYkhkk.",
        ".kwkkkwYYwkkkwk.",
        ".kwwwwwkkwwwwwk.",
        ".kwlwlwwwwlwlwk.",
        "..kwwlwlwlwwwk..",
        "..kwlwwwwwwlwk..",
        "...kwwlwwlwwk...",
        "....kkYkkYkk....",
        "................",
    ],
    "penguin": [
        "................",
        ".....kkkkkk.....",
        "....kGGGGGGk....",
        "...kGGGGGGGGk...",
        "..kGGwwGGwwGGk..",
        "..kGwkhwwkhwGk..",
        "..kGwkkwwkkwGk..",
        "..kGwwwYYwwwGk..",
        ".kGGwwYYYYwwGGk.",
        ".kGwwwwYYwwwwGk.",
        ".kGwwwwwwwwwwGk.",
        "..kGwwwwwwwwGk..",
        "..kGwwwwwwwwGk..",
        "...kGwwwwwwGk...",
        "...kYYkkkkYYk...",
        "................",
    ],
    "pika": [
        "................",
        "................",
        ".....kkkkkk.....",
        "...kklllllllkk..",
        "..klllllllllllk.",
        ".kllkklllllkkllk",
        ".kllkhllllkhkllk",
        ".klllkllllllklk.",
        ".kllpllkkllpllk.",
        ".klllllkklllllk.",
        ".kllgklkklkgllk.",
        "..kllllggllllk..",
        "..kglllllllllk..",
        "...kgglllllgk...",
        "....kkkkkkkk....",
        "................",
    ],
    "snow-hare": [
        "....kk....kk....",
        "...kwwk..kwwk...",
        "...kwpk..kpwk...",
        "...kwpk..kpwk...",
        "...kwwk..kwwk...",
        "..kkwwwkkwwwkk..",
        ".kwwwwwwwwwwwwk.",
        ".kwwkkwwwwkkwwk.",
        ".kwwkhwwwwkhwwk.",
        ".kwwwwwppwwwwwk.",
        ".kwpwwwkkwwwpwk.",
        "..kwwwwwwwwwwk..",
        "..klwwwwwwwwlk..",
        "...kllwwwwllk...",
        "....kkkkkkkk....",
        "................",
    ],
    "yak": [
        "................",
        ".kk..........kk.",
        "kllk........kllk",
        "klk.kkkkkkkk.klk",
        ".kkkBBBBBBBBkkk.",
        "..kBBbbBBbbBBk..",
        "..kBbbbbbbbbBk..",
        ".kBbkkbbbbkkbBk.",
        ".kBbkhbbbbkhbBk.",
        ".kBbbbbttbbbbBk.",
        ".kBBbbttttbbBBk.",
        "..kBbttkkttbBk..",
        "..kBBttttttBBk..",
        "...kBBBttBBBk...",
        "....kkBkkBkk....",
        "................",
    ],
    "red-panda": [
        "................",
        ".kkk........kkk.",
        ".kwrk......krwk.",
        ".krrrkkkkkkrrrk.",
        "..krrrrrrrrrrk..",
        ".krwwrrrrrrwwrk.",
        ".kwwkkwrrwkkwwk.",
        ".kwwkhwrrwkhwwk.",
        ".krwwwwkkwwwwrk.",
        ".krrwwwkkwwwrrk.",
        "..krrwwwwwwrrk..",
        "..kBrrrwwrrrBk..",
        "...kBBrrrrBBk...",
        "....kkBBBBkk....",
        "......kkkk......",
        "................",
    ],
    "wolf": [
        "................",
        ".kk..........kk.",
        ".kgk........kgk.",
        ".kgpk......kpgk.",
        ".kggkkkkkkkkggk.",
        "..kggggggggggk..",
        ".kggggggggggggk.",
        ".kgwkkggggkkwgk.",
        ".kgwkhggggkhwgk.",
        ".kgwwwgkkgwwwgk.",
        "..kgwwwwwwwwgk..",
        "...kgwwkkwwgk...",
        "....kgwwwwgk....",
        ".....kkwwkk.....",
        ".......kk.......",
        "................",
    ],
}

TILES: dict[str, list[str]] = {
    "snow-1": [
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwlwwwwwwwwwww",
        "wwwwwwwwwwwwwIww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwlwwwwww",
        "wwIwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwlw",
        "wwwwwwwwwwwwwwww",
        "wwwwwwlwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwIwwww",
        "wwlwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
    ],
    "snow-2": [
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwlwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwIwwwwwwwwwwwww",
        "wwwwwwwwwwwwlwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwllwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwIw",
        "wwwlwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwIwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwlwwwwwwwlww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
    ],
    "snow-3": [
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwlwwww",
        "wwwwwwwwwwwwwwww",
        "wwwlwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwIIwwwww",
        "wwwwwwwwwwwwwwww",
        "wlwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwlww",
        "wwwwIwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwlwwwwwww",
        "wwwwwwwwwwwwwwww",
    ],
    "rock": [
        "wwwwwwwwwwwwwwww",
        "wwwwwwkkkkkwwwww",
        "wwwwkklllglkkwww",
        "wwwklllllgggdkww",
        "wwkllhllggggdkww",
        "wwklllllgggggdkw",
        "wkglllggggggddkw",
        "wkgllggggkggddkw",
        "wkggggggkdgddddk",
        "wkdgggggggdddddk",
        "wkddgggggdddddkw",
        "wwkdddgggdddddkw",
        "wwwkkddddddkkkww",
        "wwwwlkkkkkkllwww",
        "wwwwwllllllwwwww",
        "wwwwwwwwwwwwwwww",
    ],
    "pine": [
        "wwwwwwwkkwwwwwww",
        "wwwwwwkwhkwwwwww",
        "wwwwwkMwwmkwwwww",
        "wwwwkMmmmmGkwwww",
        "wwwwkkwwhwkkwwww",
        "wwwkMwwmmwwGkwww",
        "wwkMmmmmmmmGGkww",
        "wwwkkwwmhwwkkwww",
        "wwkMwwmmmmwwGkww",
        "wkMmmmmmmmmmGGkw",
        "kMmmmmmmmmmmGGGk",
        "wkkkkkkkkkkkkkkw",
        "wwwwwlkbBklllwww",
        "wwwwllkbBkllllww",
        "wwwwwwlkklllwwww",
        "wwwwwwwwwwwwwwww",
    ],
    "crystal": [
        "wwwwwwwwwwwwwwww",
        "wwwwwwwkkwwwwwww",
        "wwwwwwkhIkwwwwww",
        "wwwwwwkhIkwwwwww",
        "wwwkkwkhIikwwwww",
        "wwkhIkkhIiskkwww",
        "wwkhIikhIiskIkww",
        "wwkhIiskIisshIkw",
        "wwkhIiskIisskIkw",
        "wwwkIisskisskikw",
        "wwwkiissksskiskw",
        "wwwlkksssssskkww",
        "wwwllkkkkkkkllww",
        "wwwwllllllllwwww",
        "wwwwwwwwwwwwwwww",
        "wwwwwwwwwwwwwwww",
    ],
}

# Bases: an igloo with a team pennant. "F" is replaced by the team colour.
BASE = [
    "wwwwwwwwwkwwwwww",
    "wwwwwwwwwkFFwwww",
    "wwwwwwwwwkFFFwww",
    "wwwwwwwwwkFwwwww",
    "wwwwwkkkkkkkwwww",
    "wwwkkhwwwwwlkkww",
    "wwkhwwlwwlwwllkw",
    "wkhwwwlwwlwwwllk",
    "wklllllllllllllk",
    "kwwlwwwlkkkwlwwk",
    "kwwlwwwkBBBklwlk",
    "kllllllkBBBklllk",
    "kwlwwlwkBBBkwlwk",
    "wkkkkkkkkkkkkkkw",
    "wwllllllllllllww",
    "wwwwwwwwwwwwwwww",
]

EFFECTS: dict[str, list[str]] = {
    "clash-1": [
        "................",
        "................",
        "................",
        "................",
        "................",
        "......kkk.......",
        ".....khwlk......",
        ".....kwwlk......",
        "......kkk.......",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "clash-2": [
        "................",
        "................",
        "................",
        "....kkk..kkk....",
        "...khwlkkhwlk...",
        "...kwwwwwwwlk...",
        "....kwwhwwlk....",
        "...kkwwwwwwkk...",
        "..khwlwwwwlwlk..",
        "..kwwlkkkkkllk..",
        "...kkk....kkk...",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "clash-3": [
        "................",
        "..kk........kk..",
        ".khlk......khlk.",
        ".klk...kk...klk.",
        "..k...khlk...k..",
        ".......kk.......",
        "................",
        "kk............kk",
        "hlk..........klh",
        "kk............kk",
        "................",
        ".......kk.......",
        "..k...khlk...k..",
        ".klk...kk...klk.",
        ".khlk......khlk.",
        "..kk........kk..",
    ],
    "spawn": [
        "................",
        ".......Y........",
        ".......Y........",
        "......YyY.......",
        "...Y..YyY..Y....",
        "....YYyhyYY.....",
        "..YYyyhhhyyYY...",
        "....YYyhyYY.....",
        "...Y..YyY..Y....",
        "......YyY.......",
        ".......Y........",
        ".......Y........",
        "................",
        "................",
        "................",
        "................",
    ],
}


def render(grid: list[str], colours: dict[str, tuple[int, int, int]]) -> Image.Image:
    assert len(grid) == 16, f"sprite needs 16 rows, got {len(grid)}"
    image = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = image.load()
    for y, row in enumerate(grid):
        assert len(row) == 16, f"row {y} has {len(row)} pixels: {row!r}"
        for x, key in enumerate(row):
            if key != ".":
                px[x, y] = (*colours[key], 255)
    return image


def main() -> None:
    written = []
    for name, grid in AVATARS.items():
        path = ASSETS / "avatars" / "builtin" / f"{name}.png"
        render(grid, PALETTE).save(path)
        written.append(path)
    for name, grid in TILES.items():
        path = ASSETS / "tiles" / f"{name}.png"
        render(grid, PALETTE).save(path)
        written.append(path)
    for team, key in (("amber", "A"), ("tide", "T")):
        path = ASSETS / "tiles" / f"base-{team}.png"
        render(BASE, {**PALETTE, "F": PALETTE[key]}).save(path)
        written.append(path)
    for name, grid in EFFECTS.items():
        path = ASSETS / "effects" / f"{name}.png"
        render(grid, PALETTE).save(path)
        written.append(path)

    palette = {key: "#{:02x}{:02x}{:02x}".format(*rgb) for key, rgb in PALETTE.items()}
    (ASSETS / "palette.json").write_text(json.dumps(palette, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(written)} sprites and assets/palette.json")


if __name__ == "__main__":
    main()
