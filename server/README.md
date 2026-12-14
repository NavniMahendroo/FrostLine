# frostline-arena (server)

The Python side of Frostline Arena: the `arena` command-line tool, the FastAPI web app, Elo ratings and the avatar
pixelator. It drives the C++ engine in `../engine` as a subprocess.

```bash
pip install -e "server[dev]"   # from the repository root
arena --help
cd server && pytest            # tests; integration tests need `arena build` first
mypy                           # strict type checking
```

See [../docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) for how the modules fit together.
