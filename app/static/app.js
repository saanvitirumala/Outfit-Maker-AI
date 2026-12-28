const $ = (id) => document.getElementById(id);
const grid = $("closet-grid");
const filters = $("filters");
const form = $("garment-form");
const editor = $("editor");
let modes = [];
let editingId = null;
let latest = 0;

async function api(url, method = "GET", body) {
  const response = await fetch(url, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong. Try again.");
  return data;
}

function make(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function button(text, label, onClick) {
  const node = make("button", text, "link");
  node.type = "button";
  node.setAttribute("aria-label", label);
  node.addEventListener("click", onClick);
  return node;
}

function card(garment) {
  const item = make("article", "", "card");
  const swatch = make("span", "", "swatch");
  const color = garment.color === "off-white" ? "#f3efe4" : garment.color.replace(/\s/g, "");
  swatch.style.setProperty("--c", CSS.supports("color", color) ? color : "#8e8e93");
  const row = make("div", "", "row");
  row.append(
    button("Edit", `Edit ${garment.name}`, () => openEditor(garment)),
    button("Delete", `Delete ${garment.name}`, () => remove(garment))
  );
  item.append(
    swatch,
    make("h3", garment.name),
    make("p", `${garment.category}, ${garment.color}, ${garment.season}`),
    make("p", garment.modes.join(", ") || "No modes yet"),
    row
  );
  return item;
}

async function load() {
  const request = ++latest;
  const query = new URLSearchParams();
  filters.querySelectorAll("[name]").forEach((field) => {
    if (field.value.trim()) query.set(field.name, field.value.trim());
  });
  try {
    const { garments } = await api(`/api/garments?${query}`);
    if (request !== latest) return; // a newer search replaced this one
    grid.replaceChildren(...garments.map(card));
    $("status").textContent = garments.length
      ? `${garments.length} ${garments.length === 1 ? "item" : "items"}`
      : "No items found. Change the filters or add one.";
  } catch (error) {
    $("status").textContent = error.message;
  }
}

async function loadModes() {
  try {
    modes = (await api("/api/modes")).modes;
  } catch (error) {
    $("status").textContent = error.message;
    return;
  }
  const select = $("mode-filter");
  const chosen = select.value;
  select.replaceChildren(new Option("All modes", ""), ...modes.map((m) => new Option(m, m)));
  select.value = modes.includes(chosen) ? chosen : "";
}

function openEditor(garment) {
  form.reset();
  editingId = garment ? garment.id : null;
  $("editor-title").textContent = garment ? "Edit item" : "Add item";
  $("form-error").textContent = "";
  if (garment) {
    for (const key of ["name", "category", "color", "season"]) {
      form.elements[key].value = garment[key];
    }
  }
  $("mode-boxes").replaceChildren(...modes.map((mode) => {
    const label = make("label");
    const box = make("input");
    box.type = "checkbox";
    box.value = mode;
    box.checked = Boolean(garment && garment.modes.includes(mode));
    label.append(box, mode);
    return label;
  }));
  editor.showModal();
}

async function refresh() {
  await loadModes();
  await load();
}

async function remove(garment) {
  if (!confirm(`Delete ${garment.name}?`)) return;
  try {
    await api(`/api/garments/${garment.id}`, "DELETE");
    await refresh();
  } catch (error) {
    $("status").textContent = error.message;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const chosen = [...form.querySelectorAll("#mode-boxes input:checked")].map((box) => box.value);
  const custom = form.elements.custom.value.trim().toLowerCase();
  if (custom && !chosen.includes(custom)) chosen.push(custom);
  const body = {
    name: form.elements.name.value.trim(),
    category: form.elements.category.value,
    color: form.elements.color.value.trim().toLowerCase(),
    season: form.elements.season.value.trim().toLowerCase(),
    modes: chosen,
  };
  const save = event.submitter;
  save.disabled = true; // stops double saves
  try {
    const url = editingId === null ? "/api/garments" : `/api/garments/${editingId}`;
    await api(url, editingId === null ? "POST" : "PUT", body);
    editor.close();
    await refresh();
  } catch (error) {
    $("form-error").textContent = error.message;
  } finally {
    save.disabled = false;
  }
});

let timer;
filters.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(load, 250);
});
$("add").addEventListener("click", () => openEditor());
$("cancel").addEventListener("click", () => editor.close());
refresh();
