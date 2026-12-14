// Playback: advances through replay frames over time and tells the page what changed.

const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export const SPEEDS = [2, 5, 10, 20, 40]; // turns per second

export class Player {
  /**
   * @param {import("./renderer.js").Renderer} renderer
   * @param {(index: number, playing: boolean) => void} onFrame  called when the whole-turn index changes
   */
  constructor(renderer, onFrame) {
    this.renderer = renderer;
    this.onFrame = onFrame;
    this.replay = null;
    this.index = 0;
    this.progress = 0; // 0..1 between this.index and the next frame
    this.speed = 10;
    this.playing = false;
    this.lastTime = 0;
    this.raf = 0;
  }

  load(replay) {
    this.pause();
    this.replay = replay;
    this.seek(0);
  }

  play() {
    if (!this.replay) return;
    if (this.index >= this.replay.lastFrame) this.seek(0);
    this.playing = true;
    this.lastTime = performance.now();
    this.raf = requestAnimationFrame((now) => this.#tick(now));
    this.onFrame(this.index, true);
  }

  pause() {
    this.playing = false;
    cancelAnimationFrame(this.raf);
    this.progress = 0;
    if (this.replay) {
      this.draw();
      this.onFrame(this.index, false);
    }
  }

  toggle() {
    this.playing ? this.pause() : this.play();
  }

  seek(index) {
    if (!this.replay) return;
    this.index = Math.max(0, Math.min(this.replay.lastFrame, index));
    this.progress = 0;
    this.draw();
    this.onFrame(this.index, this.playing);
  }

  step(delta) {
    this.pause();
    this.seek(this.index + delta);
  }

  draw(now = performance.now()) {
    this.renderer.drawFrame(this.replay, this.index, reducedMotion ? 0 : this.progress, now);
  }

  #tick(now) {
    if (!this.playing) return;
    const elapsed = Math.min(0.25, (now - this.lastTime) / 1000); // clamp after background tabs
    this.lastTime = now;
    this.progress += elapsed * this.speed;
    while (this.progress >= 1 && this.index < this.replay.lastFrame) {
      this.progress -= 1;
      this.index += 1;
      this.onFrame(this.index, true);
    }
    if (this.index >= this.replay.lastFrame) {
      this.playing = false;
      this.progress = 0;
      this.draw(now);
      this.onFrame(this.index, false);
      return;
    }
    this.draw(now);
    this.raf = requestAnimationFrame((t) => this.#tick(t));
  }
}

/**
 * The Game Boy-style text box. Lines type out, then stay up for HOLD_MS so they
 * can be read. Lines that arrive meanwhile wait; only the newest waiting line is
 * kept, so fast playback skips ahead instead of falling behind.
 */
const HOLD_MS = 1400;

export class Narrator {
  constructor(textEl, liveEl) {
    this.textEl = textEl;
    this.liveEl = liveEl; // screen readers get whole lines, not single characters
    this.pending = null;
    this.busyUntil = 0;
    this.typing = 0;
    this.holding = 0;
  }

  /**
   * @param {string} line
   * @param {{instant?: boolean, force?: boolean}} options
   *   instant: show at once (used when stepping through turns by hand)
   *   force: interrupt whatever is showing (used for the final verdict)
   */
  say(line, { instant = false, force = false } = {}) {
    if (instant || force || performance.now() >= this.busyUntil) {
      this.pending = null;
      this.#show(line, instant);
    } else {
      this.pending = line;
    }
  }

  #show(line, instant) {
    clearInterval(this.typing);
    clearTimeout(this.holding);
    this.liveEl.textContent = line;

    const finish = () => {
      this.textEl.textContent = line;
      this.busyUntil = performance.now() + HOLD_MS;
      this.holding = setTimeout(() => {
        if (this.pending === null) return;
        const next = this.pending;
        this.pending = null;
        this.#show(next, false);
      }, HOLD_MS);
    };
    if (instant || reducedMotion) {
      finish();
      return;
    }

    this.busyUntil = Infinity; // still typing
    let shown = 0;
    this.textEl.textContent = "";
    this.typing = setInterval(() => {
      shown += 2;
      this.textEl.textContent = line.slice(0, shown);
      if (shown >= line.length) {
        clearInterval(this.typing);
        finish();
      }
    }, 24);
  }
}
