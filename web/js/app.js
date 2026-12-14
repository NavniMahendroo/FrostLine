// Hash router. Each page renders into #view and may return a cleanup function.

import { h, mount } from "./dom.js";
import { renderBattle } from "./pages/battle.js";
import { renderBots } from "./pages/bots.js";
import { renderLeaderboard } from "./pages/leaderboard.js";
import { renderMatches } from "./pages/matches.js";
import { renderStudio } from "./pages/studio.js";

const ROUTES = {
  battle: renderBattle,
  watch: renderBattle,
  leaderboard: renderLeaderboard,
  bots: renderBots,
  matches: renderMatches,
  studio: renderStudio,
};

const view = document.getElementById("view");
let cleanup = null;

async function route() {
  if (location.hash && !location.hash.startsWith("#/")) return; // in-page anchors such as the skip link
  const [requested = "battle", arg] = location.hash.replace(/^#\/?/, "").split("/");
  const name = ROUTES[requested] ? requested : "battle";
  const navName = name === "watch" ? "battle" : name;

  document.querySelectorAll(".site-nav a").forEach((link) => {
    if (link.dataset.route === navName) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });

  cleanup?.();
  cleanup = null;
  mount(view, h("p", { class: "loading" }, "Loading…"));
  try {
    cleanup = await ROUTES[name](view, name, arg ? decodeURIComponent(arg) : undefined);
  } catch (error) {
    mount(
      view,
      h(
        "section",
        { class: "panel notice" },
        h("h1", {}, "The arena didn't answer"),
        h("p", {}, error.message),
        h("p", {}, "Is the server running? Start it with `arena serve`."),
      ),
    );
  }
}

window.addEventListener("hashchange", route);
route();
