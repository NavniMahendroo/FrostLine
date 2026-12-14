# Running and deploying

## Locally

`arena serve` runs the app on <http://127.0.0.1:8000> with SQLite in `data/arena.db`. Use `arena serve --reload` while
editing Python.

## Docker

```bash
docker compose up --build
```

The image compiles the engine and C++ bots in a build stage, then copies them into a slim Python image. Data
(database, replays, logs, uploaded avatars) lives in the `arena-data` volume mounted at `/data`.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `FROSTLINE_ROOT` | repository root | Where bots, maps, assets and web files are |
| `FROSTLINE_DATA_DIR` | `<root>/data` | Database, replays and logs |
| `FROSTLINE_DATABASE_URL` | SQLite in the data folder | Any SQLAlchemy URL, e.g. Postgres |
| `FROSTLINE_ENGINE` | `<root>/build/bin/frostline-engine` | Engine binary |
| `FROSTLINE_UPLOAD_DIR` | `<root>/assets/avatars/uploads` | Avatars from the studio |
| `FROSTLINE_ALLOW_UPLOADS` | `true` | Set `false` to turn off avatar uploads |
| `FROSTLINE_TURN_MS` | `300` | Time limit per turn |
| `FROSTLINE_MAX_CONCURRENT_MATCHES` | `2` | Extra requests get HTTP 429 |
| `FROSTLINE_CORS_ORIGINS` | none | Comma-separated origins allowed to call the API |
| `PORT` | `8000` | Port inside the container |

## Hosting

Any host that runs a Dockerfile works (Render, Railway, Fly.io, a VPS). Point it at the repository, keep the default
Dockerfile, and attach a persistent disk at `/data` if you want matches to survive restarts.

Only bots merged into the repository run on a hosted server; there is no code upload. Avatar uploads are images only,
are re-encoded as PNG, and can be turned off with `FROSTLINE_ALLOW_UPLOADS=false`.
