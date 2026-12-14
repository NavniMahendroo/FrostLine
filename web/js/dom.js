// Tiny DOM helpers so pages can build markup without a framework.

/**
 * Creates an element. Attributes starting with "on" become event listeners;
 * `class`, `text` and `html` are shortcuts. Children may be nodes, strings or arrays.
 */
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on") && typeof value === "function") {
      el.addEventListener(key.slice(2).toLowerCase(), value);
    } else if (key === "class") {
      el.className = value;
    } else if (key === "text") {
      el.textContent = value;
    } else if (value === true) {
      el.setAttribute(key, "");
    } else {
      el.setAttribute(key, value);
    }
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : String(child));
  }
  return el;
}

/** Replaces all children of `parent`. */
export function mount(parent, ...children) {
  parent.replaceChildren(...children.flat(Infinity).filter(Boolean));
}

/** A pixel sprite <img> that stays crisp when scaled. */
export function sprite(src, size, alt = "") {
  return h("img", { class: "sprite", src, width: size, height: size, alt, loading: "lazy" });
}

export const avatarUrl = (id) => `/assets/avatars/${id}.png`;

export const TEAMS = [
  { key: "amber", name: "Amber" },
  { key: "tide", name: "Tide" },
];
