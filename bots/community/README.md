# Community bots

Bots written by contributors live here, one folder each. To add yours:

```bash
arena new-bot your-bot            # or: arena new-bot your-bot --lang cpp
arena play your-bot drifter
arena check your-bot
```

Then open a pull request titled `bot: add your-bot`. The full walkthrough is in
[docs/WRITING_A_BOT.md](../../docs/WRITING_A_BOT.md).

Each folder needs a `bot.toml` with at least `name`, `language` and `description`. C++ bots also need a
`CMakeLists.txt`; any `bots/community/*/CMakeLists.txt` is built automatically by `arena build`.
