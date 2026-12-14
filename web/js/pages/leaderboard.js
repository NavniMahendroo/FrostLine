// Leaderboard: every bot ordered by Elo rating.

import { api } from "../api.js";
import { h, mount, sprite } from "../dom.js";

export async function renderLeaderboard(view) {
  const rows = await api.leaderboard();
  const played = rows.some((r) => r.games > 0);

  mount(
    view,
    h(
      "section",
      { class: "panel page" },
      h("h1", { class: "page__title" }, "Leaderboard"),
      h(
        "p",
        { class: "page__lead" },
        "Ratings use Elo: everyone starts at 1000, beating a stronger bot gains more than beating a weaker one.",
      ),
      played
        ? null
        : h(
            "p",
            { class: "notice" },
            "No rated matches yet. Run `arena tournament` from the terminal, or tick “Count it on the leaderboard” before a battle.",
          ),
      h(
        "table",
        { class: "table" },
        h(
          "thead",
          {},
          h(
            "tr",
            {},
            h("th", { scope: "col" }, "Rank"),
            h("th", { scope: "col" }, "Bot"),
            h("th", { scope: "col", class: "num" }, "Rating"),
            h("th", { scope: "col", class: "num" }, "Won"),
            h("th", { scope: "col", class: "num" }, "Lost"),
            h("th", { scope: "col", class: "num" }, "Drawn"),
            h("th", { scope: "col" }, "Language"),
          ),
        ),
        h(
          "tbody",
          {},
          rows.map((bot, i) =>
            h(
              "tr",
              { class: i === 0 && played ? "table__leader" : "" },
              h("td", { class: "num" }, i + 1),
              h(
                "td",
                {},
                h(
                  "a",
                  { class: "bot-cell", href: `#/battle/${bot.name}` },
                  sprite(bot.avatar_url, 32, ""),
                  h("span", {}, bot.display_name),
                ),
              ),
              h("td", { class: "num" }, bot.rating.toFixed(0)),
              h("td", { class: "num" }, bot.wins),
              h("td", { class: "num" }, bot.losses),
              h("td", { class: "num" }, bot.draws),
              h("td", {}, bot.language),
            ),
          ),
        ),
      ),
    ),
  );
  return null;
}
