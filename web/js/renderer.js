// Draws the battlefield on a <canvas> in crisp pixel art.
//
// Sprites are 16x16. The canvas is sized to an integer multiple of that
// (`scale`), so every sprite pixel maps to whole screen pixels at any width.

import { avatarUrl } from "./dom.js";

const SPRITE = 16;
const TEAM_FILL = ["rgba(196, 131, 42, 0.30)", "rgba(63, 127, 147, 0.30)"];
const TEAM_LINE = ["#c4832a", "#3f7f93"];
const INK = "#2b2421";
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const imageCache = new Map();

/** Loads an image once and reuses it. Resolves to null if it fails, so drawing never throws. */
export function loadImage(url) {
  if (!imageCache.has(url)) {
    imageCache.set(
      url,
      new Promise((resolve) => {
        const img = new Image();
        img.onload = () => resolve(img);
        img.onerror = () => resolve(null);
        img.src = url;
      }),
    );
  }
  return imageCache.get(url);
}

const TILE_SPRITES = ["snow-1", "snow-2", "snow-3", "rock", "pine", "crystal", "base-amber", "base-tide"];
const EFFECT_SPRITES = ["clash-1", "clash-2", "clash-3", "spawn"];

// Stable pseudo-random snow variant per tile, so the ground doesn't shimmer.
const snowVariant = (x, y) => (((x * 73856093) ^ (y * 19349663)) >>> 0) % 3;

export class Renderer {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.sprites = {};
    this.avatars = [null, null];
    this.map = null;
    this.scale = 2;
  }

  async init() {
    const names = [...TILE_SPRITES, ...EFFECT_SPRITES];
    const urls = names.map((n) => `/assets/${EFFECT_SPRITES.includes(n) ? "effects" : "tiles"}/${n}.png`);
    const images = await Promise.all(urls.map(loadImage));
    names.forEach((name, i) => (this.sprites[name] = images[i]));
  }

  async setAvatars(ids) {
    this.avatars = await Promise.all(ids.map((id) => loadImage(avatarUrl(id))));
  }

  /** Sets the map and sizes the canvas for a display width in CSS pixels. */
  setMap(map, displayWidth) {
    this.map = map;
    const ratio = window.devicePixelRatio || 1;
    const target = (displayWidth * ratio) / (map.width * SPRITE);
    this.scale = Math.max(1, Math.min(8, Math.round(target)));
    this.canvas.width = map.width * SPRITE * this.scale;
    this.canvas.height = map.height * SPRITE * this.scale;
    this.#buildGround();
  }

  /** Pre-renders snow and walls once; every frame starts by copying this layer. */
  #buildGround() {
    const { map } = this;
    this.ground = document.createElement("canvas");
    this.ground.width = this.canvas.width;
    this.ground.height = this.canvas.height;
    const g = this.ground.getContext("2d");
    g.imageSmoothingEnabled = false;
    for (let y = 0; y < map.height; y++) {
      for (let x = 0; x < map.width; x++) {
        const c = map.rows[y][x];
        const name = c === "#" ? "rock" : c === "T" ? "pine" : `snow-${snowVariant(x, y) + 1}`;
        this.#blit(g, this.sprites[name], x, y);
      }
    }
  }

  #blit(ctx, img, x, y, sizeTiles = 1, offsetPx = 0, alpha = 1) {
    if (!img) return;
    const s = SPRITE * this.scale;
    ctx.globalAlpha = alpha;
    ctx.drawImage(img, x * s, y * s + offsetPx * this.scale, s * sizeTiles, s * sizeTiles);
    ctx.globalAlpha = 1;
  }

  /** Map preview before a battle: bases with each side's avatar standing on them. */
  drawPreview() {
    const bases = this.#bases();
    const owners = new Int8Array(this.map.width * this.map.height).fill(-1);
    bases.forEach(([x, y], p) => (owners[y * this.map.width + x] = p));
    const units = bases.map(([x, y], p) => ({ id: p + 1, owner: p, x, y, alpha: 1 }));
    this.#drawScene(owners, units, [], 0, performance.now());
  }

  /**
   * Draws frame `index`, blended `t` (0..1) of the way toward the next frame.
   * Units glide between tiles; spawns fade in; clash effects play at their tile.
   */
  drawFrame(replay, index, t, now) {
    const frame = replay.frames[index];
    const next = replay.frames[Math.min(index + 1, replay.lastFrame)];
    const blending = index < replay.lastFrame && t > 0;
    const nextById = new Map(next.units.map((u) => [u[0], u]));
    const currentIds = new Set(frame.units.map((u) => u[0]));

    const units = [];
    for (const [id, owner, x, y] of frame.units) {
      const later = blending ? nextById.get(id) : null;
      if (later) {
        units.push({ id, owner, x: x + (later[2] - x) * t, y: y + (later[3] - y) * t, alpha: 1 });
      } else {
        units.push({ id, owner, x, y, alpha: blending ? 1 - t : 1 }); // falls this turn
      }
    }
    if (blending) {
      for (const [id, owner, x, y] of next.units) {
        if (!currentIds.has(id)) units.push({ id, owner, x, y, alpha: t }); // spawning
      }
    }

    const effects = blending ? next.events.filter((e) => e.type !== "base_defense") : [];
    const owners = replay.owners[t > 0.5 && blending ? index + 1 : index];
    this.#drawScene(owners, units, effects, t, now);
  }

  #drawScene(owners, units, effects, t, now) {
    const { ctx, map } = this;
    const s = SPRITE * this.scale;
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(this.ground, 0, 0);

    // Territory: a team tint on every owned tile, with a solid edge where ownership changes.
    for (let y = 0; y < map.height; y++) {
      for (let x = 0; x < map.width; x++) {
        const owner = owners[y * map.width + x];
        if (owner < 0) continue;
        ctx.fillStyle = TEAM_FILL[owner];
        ctx.fillRect(x * s, y * s, s, s);
        ctx.fillStyle = TEAM_LINE[owner];
        const edge = this.scale;
        const differs = (dx, dy) => {
          const nx = x + dx;
          const ny = y + dy;
          return nx < 0 || ny < 0 || nx >= map.width || ny >= map.height || owners[ny * map.width + nx] !== owner;
        };
        if (differs(0, -1)) ctx.fillRect(x * s, y * s, s, edge);
        if (differs(0, 1)) ctx.fillRect(x * s, (y + 1) * s - edge, s, edge);
        if (differs(-1, 0)) ctx.fillRect(x * s, y * s, edge, s);
        if (differs(1, 0)) ctx.fillRect((x + 1) * s - edge, y * s, edge, s);
      }
    }

    // Crystals and bases on top of the tint so they stay crisp.
    for (let y = 0; y < map.height; y++) {
      for (let x = 0; x < map.width; x++) {
        const c = map.rows[y][x];
        if (c === "*") this.#blit(ctx, this.sprites.crystal, x, y);
        else if (c === "A") this.#blit(ctx, this.sprites["base-amber"], x, y);
        else if (c === "B") this.#blit(ctx, this.sprites["base-tide"], x, y);
      }
    }

    // Units sharing a tile are drawn once with a count badge.
    const stacks = new Map();
    for (const unit of units) {
      const key = `${unit.x.toFixed(2)},${unit.y.toFixed(2)},${unit.owner}`;
      const stack = stacks.get(key);
      if (stack) {
        stack.count += 1;
        stack.alpha = Math.max(stack.alpha, unit.alpha);
      } else {
        stacks.set(key, { ...unit, count: 1 });
      }
    }
    const ordered = [...stacks.values()].sort((a, b) => a.y - b.y);
    for (const unit of ordered) this.#drawUnit(unit, now);

    for (const e of effects) {
      const name = e.type === "spawn" ? "spawn" : `clash-${Math.min(3, Math.floor(t * 3) + 1)}`;
      if (e.type === "spawn" && t > 0.6) continue;
      this.#blit(ctx, this.sprites[name], e.x, e.y);
    }
  }

  #drawUnit(unit, now) {
    const { ctx, scale } = this;
    const s = SPRITE * scale;
    const px = Math.round(unit.x * s);
    const py = Math.round(unit.y * s);
    const bob = reducedMotion ? 0 : Math.round(Math.sin(now / 260 + unit.id * 1.7));
    ctx.globalAlpha = unit.alpha;

    // A small team-coloured disc under the creature, drawn in pixel steps.
    const cx = px + s / 2;
    const base = py + s - 4 * scale;
    ctx.fillStyle = INK;
    ctx.fillRect(cx - 6 * scale, base - scale, 12 * scale, 4 * scale);
    ctx.fillStyle = TEAM_LINE[unit.owner];
    ctx.fillRect(cx - 5 * scale, base, 10 * scale, 2 * scale);

    const avatar = this.avatars[unit.owner];
    if (avatar) ctx.drawImage(avatar, px + scale, py - 2 * scale + bob * scale, s - 2 * scale, s - 2 * scale);

    if (unit.count > 1) {
      const label = String(unit.count);
      const w = (label.length * 4 + 4) * scale;
      const bx = px + s - w;
      const by = py - 2 * scale;
      ctx.fillStyle = INK;
      ctx.fillRect(bx, by, w, 8 * scale);
      ctx.fillStyle = TEAM_LINE[unit.owner];
      ctx.fillRect(bx + scale, by + scale, w - 2 * scale, 6 * scale);
      ctx.fillStyle = "#fcfdfc";
      ctx.font = `${7 * scale}px "Pixelify Sans", monospace`;
      ctx.textBaseline = "middle";
      ctx.textAlign = "center";
      ctx.fillText(label, bx + w / 2, by + 4.5 * scale);
    }
    ctx.globalAlpha = 1;
  }

  #bases() {
    const bases = [];
    this.map.rows.forEach((row, y) => {
      for (let x = 0; x < row.length; x++) {
        if (row[x] === "A") bases[0] = [x, y];
        if (row[x] === "B") bases[1] = [x, y];
      }
    });
    return bases;
  }
}

/** Small static thumbnail of a map for pickers: one coloured pixel block per tile. */
export function drawMapThumb(canvas, map, px = 4) {
  const colours = { ".": "#edf2ef", "#": "#9ea4a1", T: "#4f6b45", "*": "#7fa6bd", A: TEAM_LINE[0], B: TEAM_LINE[1] };
  canvas.width = map.width * px;
  canvas.height = map.height * px;
  const ctx = canvas.getContext("2d");
  map.rows.forEach((row, y) => {
    for (let x = 0; x < row.length; x++) {
      ctx.fillStyle = colours[row[x]] ?? colours["."];
      ctx.fillRect(x * px, y * px, px, px);
    }
  });
}
