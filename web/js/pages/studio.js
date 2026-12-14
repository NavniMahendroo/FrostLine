// Avatar studio: turn any picture into a pixel creature, then use it in battles.

import { api } from "../api.js";
import { h, mount, sprite } from "../dom.js";

const SIZES = [16, 24, 32];
const KINDS = [
  ["builtin", "Built in"],
  ["community", "From contributors"],
  ["uploads", "Made in this studio"],
];

export async function renderStudio(view) {
  const [health, avatars] = await Promise.all([api.health(), api.avatars()]);
  const state = { file: null, size: 24, previewUrl: null, originalUrl: null };

  const original = h("img", { class: "studio__original", alt: "Your original picture", hidden: true });
  const result = h("img", { class: "sprite studio__result", alt: "Pixel version", hidden: true });
  const status = h(
    "p",
    { class: "studio__status", role: "status" },
    "Pick a picture with a plain background for the cleanest cut-out.",
  );
  const nameInput = h("input", { class: "input", maxlength: 24, required: true, placeholder: "e.g. Moss Moth" });
  const saveButton = h(
    "button",
    { class: "btn btn--primary", type: "button", disabled: true, onclick: save },
    "Save avatar",
  );
  const fileInput = h("input", {
    type: "file",
    accept: "image/png,image/jpeg,image/webp",
    class: "visually-hidden",
    id: "avatar-file",
    onchange: (e) => choose(e.target.files[0]),
  });

  const drop = h(
    "label",
    {
      class: "dropzone",
      for: "avatar-file",
      ondragover: (e) => {
        e.preventDefault();
        drop.classList.add("dropzone--over");
      },
      ondragleave: () => drop.classList.remove("dropzone--over"),
      ondrop: (e) => {
        e.preventDefault();
        drop.classList.remove("dropzone--over");
        choose(e.dataTransfer.files[0]);
      },
    },
    h("span", { class: "dropzone__title" }, "Drop a picture here"),
    h("span", {}, "or click to choose one. PNG, JPEG or WebP, up to 2 MB."),
  );

  const sizeGroup = h(
    "div",
    { class: "segmented", role: "radiogroup", "aria-label": "Sprite size" },
    SIZES.map((size) =>
      h(
        "button",
        {
          type: "button",
          role: "radio",
          class: "segmented__option",
          "aria-checked": String(size === state.size),
          onclick: (e) => {
            state.size = size;
            sizeGroup
              .querySelectorAll("button")
              .forEach((b) => b.setAttribute("aria-checked", String(b === e.currentTarget)));
            preview();
          },
        },
        `${size} px`,
      ),
    ),
  );

  const gallery = h("div", { class: "gallery" });
  renderGallery(avatars);

  mount(
    view,
    h(
      "section",
      { class: "panel page" },
      h("h1", { class: "page__title" }, "Avatar studio"),
      h(
        "p",
        { class: "page__lead" },
        "Upload a picture and the arena redraws it as a pixel sprite in the game's palette. Saved avatars appear in the battle setup.",
      ),
      health.uploads_enabled ? null : h("p", { class: "notice" }, "Uploads are turned off on this server."),
      h(
        "div",
        { class: "studio" },
        h(
          "div",
          { class: "studio__controls" },
          fileInput,
          drop,
          h("p", { class: "field-label" }, "Size"),
          sizeGroup,
          h("label", { class: "field-label" }, "Name", nameInput),
          saveButton,
          status,
        ),
        h(
          "div",
          { class: "studio__preview" },
          h("figure", {}, original, h("figcaption", {}, "Original")),
          h("figure", {}, result, h("figcaption", {}, "Pixel avatar")),
        ),
      ),
    ),
    h("section", { class: "panel page" }, h("h2", { class: "page__title" }, "All avatars"), gallery),
  );

  function choose(file) {
    if (!file) return;
    state.file = file;
    if (state.originalUrl) URL.revokeObjectURL(state.originalUrl);
    state.originalUrl = URL.createObjectURL(file);
    original.src = state.originalUrl;
    original.hidden = false;
    if (!nameInput.value) nameInput.value = file.name.replace(/\.[^.]+$/, "").slice(0, 24);
    preview();
  }

  async function preview() {
    if (!state.file) return;
    status.textContent = "Pixelating…";
    const form = new FormData();
    form.append("file", state.file);
    form.append("size", state.size);
    try {
      const blob = await api.previewAvatar(form);
      if (state.previewUrl) URL.revokeObjectURL(state.previewUrl);
      state.previewUrl = URL.createObjectURL(blob);
      result.src = state.previewUrl;
      result.hidden = false;
      saveButton.disabled = !health.uploads_enabled;
      status.textContent = "Looks good? Name it and save it.";
    } catch (error) {
      status.textContent = `Couldn't convert that picture: ${error.message}`;
      saveButton.disabled = true;
    }
  }

  async function save() {
    if (!nameInput.value.trim()) {
      status.textContent = "Give the avatar a name first.";
      nameInput.focus();
      return;
    }
    const form = new FormData();
    form.append("file", state.file);
    form.append("size", state.size);
    form.append("name", nameInput.value.trim());
    saveButton.disabled = true;
    try {
      const saved = await api.uploadAvatar(form);
      status.textContent = `Saved as “${saved.name}”. Pick it on the Battle page.`;
      renderGallery(await api.avatars());
    } catch (error) {
      status.textContent = `Couldn't save: ${error.message}`;
    } finally {
      saveButton.disabled = false;
    }
  }

  function renderGallery(list) {
    gallery.replaceChildren(
      ...KINDS.map(([kind, title]) => {
        const items = list.filter((a) => a.kind === kind);
        return h(
          "div",
          { class: "gallery__group" },
          h("h3", { class: "gallery__title" }, title),
          items.length
            ? h(
                "ul",
                { class: "gallery__list" },
                items.map((a) => h("li", { class: "gallery__item" }, sprite(a.url, 64, ""), h("span", {}, a.name))),
              )
            : h("p", { class: "notice" }, "None yet."),
        );
      }),
    );
  }

  return () => {
    if (state.originalUrl) URL.revokeObjectURL(state.originalUrl);
    if (state.previewUrl) URL.revokeObjectURL(state.previewUrl);
  };
}
