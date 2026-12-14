# Asset credits and licences

## Pixel art

All sprites in `assets/avatars/builtin/`, `assets/tiles/` and `assets/effects/` were drawn for Frostline Arena in
[scripts/generate_assets.py](../scripts/generate_assets.py) and are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (credit: "Frostline Arena contributors").

Contributed avatars in `assets/avatars/community/` are listed below with their author and licence.

| File | Author | Licence |
| --- | --- | --- |
| *(none yet)* | | |

## Fonts

| Font | Use | Licence |
| --- | --- | --- |
| [Pixelify Sans](https://fonts.google.com/specimen/Pixelify+Sans) | Headings, buttons, narration | SIL OFL 1.1 (`web/fonts/OFL-PixelifySans.txt`) |
| [Atkinson Hyperlegible](https://brailleinstitute.org/freefont) | Body text | SIL OFL 1.1 (`web/fonts/OFL-AtkinsonHyperlegible.txt`) |

## Third-party code

| Library | Use | Licence |
| --- | --- | --- |
| [nlohmann/json](https://github.com/nlohmann/json) 3.12.0 | JSON in the engine (vendored) | MIT |
| [doctest](https://github.com/doctest/doctest) 2.4.12 | Engine unit tests (vendored, one-line patch for libstdc++ 15 in doctest.h) | MIT |
| [reproc](https://github.com/DaanDeMeyer/reproc) 14.2.7 | Child processes (fetched by CMake) | MIT |
