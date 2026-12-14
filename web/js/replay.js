// Replay model: wraps the engine's replay JSON (protocol/replay.schema.json) and
// precomputes what the viewer needs to jump to any turn instantly.

import { TEAMS } from "./dom.js";

export const REPLAY_FORMAT = 1;

export class Replay {
  /**
   * @param {object} data   parsed replay JSON
   * @param {string[]} names display names for player 0 and 1
   */
  constructor(data, names) {
    if (data.format !== REPLAY_FORMAT) {
      throw new Error(`This viewer reads replay format ${REPLAY_FORMAT}, but the file is format ${data.format}.`);
    }
    this.data = data;
    this.map = data.map;
    this.width = data.map.width;
    this.height = data.map.height;
    this.frames = data.frames;
    this.result = data.result;
    this.players = data.players;
    this.names = names;

    this.crystals = new Set();
    for (let y = 0; y < this.height; y++) {
      for (let x = 0; x < this.width; x++) {
        if (this.map.rows[y][x] === "*") this.crystals.add(y * this.width + x);
      }
    }

    // Frames only store claims that changed, so rebuild full ownership once per frame.
    this.owners = [];
    const owners = new Int8Array(this.width * this.height).fill(-1);
    for (const frame of this.frames) {
      for (const [x, y, owner] of frame.claims) owners[y * this.width + x] = owner;
      this.owners.push(owners.slice());
    }
    this.messages = this.frames.map((_, i) => this.#narrate(i));
  }

  get lastFrame() {
    return this.frames.length - 1;
  }

  avatar(player) {
    return this.players[player]?.meta?.avatar ?? "builtin/penguin";
  }

  /** Short play-by-play lines for what happened during the turn that produced frame `i`. */
  #narrate(i) {
    const team = (p) => `${this.names[p]} (${TEAMS[p].name})`;
    if (i === 0) {
      return [`${team(0)} and ${team(1)} take the field on ${this.map.name}!`];
    }

    const frame = this.frames[i];
    const before = this.owners[i - 1];
    const lines = [];

    const clashes = frame.events.filter((e) => e.type === "clash");
    if (clashes.length === 1) {
      const [c] = clashes;
      lines.push(
        `Clash at (${c.x}, ${c.y})! ${this.names[0]} lost ${c.losses[0]}, ${this.names[1]} lost ${c.losses[1]}.`,
      );
    } else if (clashes.length > 1) {
      const lost = clashes.reduce((sum, c) => [sum[0] + c.losses[0], sum[1] + c.losses[1]], [0, 0]);
      lines.push(`${clashes.length} clashes! ${this.names[0]} lost ${lost[0]}, ${this.names[1]} lost ${lost[1]}.`);
    }

    for (const [x, y, owner] of frame.claims) {
      if (!this.crystals.has(y * this.width + x)) continue;
      const verb = before[y * this.width + x] === -1 ? "claims" : "steals";
      lines.push(`${this.names[owner]} ${verb} the crystal at (${x}, ${y}).`);
    }

    for (const e of frame.events.filter((ev) => ev.type === "base_defense")) {
      lines.push(`A ${TEAMS[e.player].name} unit wandered into the enemy base and was turned to ice.`);
    }

    const [a, b] = frame.scores;
    const [pa, pb] = this.frames[i - 1].scores;
    const leader = a === b ? -1 : a > b ? 0 : 1;
    const previous = pa === pb ? -1 : pa > pb ? 0 : 1;
    if (leader !== -1 && leader !== previous && i > 5) {
      lines.push(`${this.names[leader]} takes the lead, ${Math.max(a, b)} to ${Math.min(a, b)}.`);
    }

    for (const fault of this.result.faults.filter((f) => f.turn === i - 1)) {
      lines.push(`${this.names[fault.player]} stumbles: ${fault.kind} (${fault.detail}).`);
    }

    if (i === this.lastFrame) lines.push(this.verdict());
    return lines;
  }

  verdict() {
    const { winner, reason, scores } = this.result;
    if (winner === null) {
      return reason === "forfeit" ? "Both bots forfeited. No winner today." : `A draw at ${scores[0]} tiles each!`;
    }
    const loser = 1 - winner;
    if (reason === "forfeit") return `${this.names[loser]} forfeits. ${this.names[winner]} wins!`;
    return `${this.names[winner]} wins, ${scores[winner]} tiles to ${scores[loser]}!`;
  }
}
