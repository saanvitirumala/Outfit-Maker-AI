const $ = (id) => document.getElementById(id);
const grid = $("closet-grid");
const filters = $("filters");
const form = $("garment-form");
const editor = $("editor");
const outfitMode = $("outfit-mode");
const buildOutfitBtn = $("build-outfit");
const shuffleOutfitBtn = $("shuffle-outfit");
const outfitStatus = $("outfit-status");
const outfitResult = $("outfit-result");
const todayMode = $("today-mode");
const loadTodayBtn = $("load-today");
const todayWeather = $("today-weather");
const todayStatus = $("today-status");
const todayResult = $("today-result");
const toast = $("toast");
let modes = [];
let editingId = null;
let lastFocused = null;
let toastTimer;
let latest = 0;
let outfitLatest = 0;
let todayLatest = 0;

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

function swatchNode(colorName) {
  const swatch = make("span", "", "swatch");
  const color = colorName === "off-white" ? "#f3efe4" : colorName.replace(/\s/g, "");
  swatch.style.setProperty("--c", CSS.supports("color", color) ? color : "#8e8e93");
  return swatch;
}

function card(garment) {
  const item = make("article", "", "card");
  const swatch = swatchNode(garment.color);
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

function notify(message, kind = "success") {
  clearTimeout(toastTimer);
  toast.textContent = message;
  toast.dataset.kind = kind;
  toast.setAttribute("role", kind === "error" ? "alert" : "status");
  toast.hidden = false;
  toast.classList.add("is-visible");
  toastTimer = setTimeout(() => {
    toast.classList.remove("is-visible");
    setTimeout(() => {
      if (!toast.classList.contains("is-visible")) toast.hidden = true;
    }, 300);
  }, 3500);
}

function showLoadingCards(container, count = 3) {
  const placeholders = Array.from({ length: count }, () => {
    const item = make("div", "", "card skeleton");
    item.setAttribute("aria-hidden", "true");
    item.append(
      make("span", "", "skeleton-block skeleton-swatch"),
      make("span", "", "skeleton-block skeleton-title"),
      make("span", "", "skeleton-block skeleton-line"),
      make("span", "", "skeleton-block skeleton-line short")
    );
    return item;
  });
  container.replaceChildren(...placeholders);
}

function setStatus(node, text, isError = false) {
  node.textContent = text;
  node.classList.toggle("is-error", isError);
}

async function load(modesError = "") {
  const request = ++latest;
  const query = new URLSearchParams();
  filters.querySelectorAll("[name]").forEach((field) => {
    if (field.value.trim()) query.set(field.name, field.value.trim());
  });
  grid.setAttribute("aria-busy", "true");
  if (!grid.children.length) showLoadingCards(grid, 3);
  setStatus($("status"), "Loading closet…");
  try {
    const { garments } = await api(`/api/garments?${query}`);
    if (request !== latest) return; // a newer search replaced this one
    grid.replaceChildren(...garments.map(card));
    const countText = garments.length
      ? `${garments.length} ${garments.length === 1 ? "item" : "items"}`
      : "No items found. Change the filters or add one.";
    setStatus(
      $("status"),
      modesError ? `${countText} (Could not load modes: ${modesError})` : countText,
      Boolean(modesError)
    );
  } catch (error) {
    if (request !== latest) return;
    grid.replaceChildren();
    setStatus($("status"), error.message, true);
    notify(error.message, "error");
  } finally {
    if (request === latest) grid.removeAttribute("aria-busy");
  }
}

async function loadModes() {
  try {
    modes = (await api("/api/modes")).modes;
  } catch (error) {
    outfitMode.replaceChildren(new Option("Unavailable", ""));
    buildOutfitBtn.disabled = true;
    setStatus(outfitStatus, error.message, true);
    todayMode.replaceChildren(new Option("Unavailable", ""));
    loadTodayBtn.disabled = true;
    setStatus(todayStatus, error.message, true);
    return error.message;
  }
  const select = $("mode-filter");
  const chosen = select.value;
  select.replaceChildren(new Option("All modes", ""), ...modes.map((m) => new Option(m, m)));
  select.value = modes.includes(chosen) ? chosen : "";

  const chosenOutfitMode = outfitMode.value;
  const chosenTodayMode = todayMode.value;
  if (modes.length) {
    outfitMode.replaceChildren(...modes.map((m) => new Option(m, m)));
    outfitMode.value = modes.includes(chosenOutfitMode) ? chosenOutfitMode : modes[0];
    buildOutfitBtn.disabled = false;

    todayMode.replaceChildren(...modes.map((m) => new Option(m, m)));
    todayMode.value = modes.includes(chosenTodayMode) ? chosenTodayMode : modes[0];
    loadTodayBtn.disabled = false;
  } else {
    outfitMode.replaceChildren(new Option("No modes available", ""));
    buildOutfitBtn.disabled = true;
    setStatus(outfitStatus, "No modes available. Add an item with a mode first.");

    todayMode.replaceChildren(new Option("No modes available", ""));
    loadTodayBtn.disabled = true;
    setStatus(todayStatus, "No modes available. Add an item with a mode first.");
  }
  return "";
}

function renderWeatherSummary(data) {
  const parts = [];
  if (data.weather) {
    const temp = make("p", `${Math.round(data.weather.temp_f)}°F`, "weather-temp");
    const rainText = data.weather.raining ? "Rain expected" : "No rain";
    const meta = make("p", `${data.weather.location} · ${rainText}`, "weather-meta");
    parts.push(temp, meta);
    if (data.seasons && data.seasons.length) {
      parts.push(make("p", `Season match: ${data.seasons.join(" / ")}`, "weather-meta"));
    }
  }
  if (data.weather_error) {
    parts.push(
      make(
        "p",
        `Weather unavailable (${data.weather_error}). Choosing without weather.`,
        "weather-warning is-error"
      )
    );
  }
  if (parts.length) {
    todayWeather.replaceChildren(...parts);
    todayWeather.hidden = false;
  } else {
    todayWeather.replaceChildren();
    todayWeather.hidden = true;
  }
}

async function requestToday() {
  const mode = todayMode.value;
  if (!mode) {
    setStatus(todayStatus, "Pick a mode first.");
    return;
  }
  const request = ++todayLatest;
  loadTodayBtn.disabled = true;
  todayResult.setAttribute("aria-busy", "true");
  showLoadingCards(todayResult, 3);
  setStatus(todayStatus, "Checking weather and building today’s outfit…");
  try {
    const query = new URLSearchParams({ mode });
    const data = await api(`/api/today?${query}`);
    if (request !== todayLatest) return;
    renderWeatherSummary(data);
    if (!data.outfit) {
      todayResult.replaceChildren();
      setStatus(todayStatus, data.reason || "No outfit could be built for today.");
      return;
    }
    const slots = ["top", "bottom", "shoes", "jacket"].filter((slot) => data.outfit[slot]);
    todayResult.replaceChildren(...slots.map((slot) => outfitCard(slot, data.outfit[slot])));
    const jacketNote = data.outfit.jacket ? " Jacket included." : "";
    setStatus(todayStatus, `Here is today’s ${mode} outfit.${jacketNote}`);
  } catch (error) {
    if (request !== todayLatest) return;
    todayWeather.replaceChildren();
    todayWeather.hidden = true;
    todayResult.replaceChildren();
    setStatus(todayStatus, error.message, true);
    notify(error.message, "error");
  } finally {
    if (request === todayLatest) {
      todayResult.removeAttribute("aria-busy");
      loadTodayBtn.disabled = !todayMode.value;
    }
  }
}

function outfitCard(slot, garment) {
  const item = make("article", "", "card");
  item.append(
    swatchNode(garment.color),
    make("p", slot, "slot-label"),
    make("h3", garment.name),
    make("p", `${garment.color}, ${garment.season}`)
  );
  return item;
}

async function requestOutfit(isShuffle = false) {
  const mode = outfitMode.value;
  if (!mode) {
    setStatus(outfitStatus, "Pick a mode first.");
    return;
  }
  const request = ++outfitLatest;
  buildOutfitBtn.disabled = true;
  shuffleOutfitBtn.disabled = true;
  outfitResult.setAttribute("aria-busy", "true");
  showLoadingCards(outfitResult, 3);
  setStatus(outfitStatus, isShuffle ? "Finding another outfit…" : "Building your outfit…");
  try {
    const query = new URLSearchParams({ mode });
    const data = await api(`/api/outfit?${query}`);
    if (request !== outfitLatest) return;
    if (!data.outfit) {
      outfitResult.replaceChildren();
      shuffleOutfitBtn.hidden = true;
      setStatus(outfitStatus, data.reason || "No outfit could be built for this mode.");
      return;
    }
    const slots = ["top", "bottom", "shoes"].filter((slot) => data.outfit[slot]);
    outfitResult.replaceChildren(...slots.map((slot) => outfitCard(slot, data.outfit[slot])));
    shuffleOutfitBtn.hidden = false;
    setStatus(
      outfitStatus,
      isShuffle ? `Here is another ${mode} outfit.` : `Here is a ${mode} outfit.`
    );
  } catch (error) {
    if (request !== outfitLatest) return;
    outfitResult.replaceChildren();
    shuffleOutfitBtn.hidden = true;
    setStatus(outfitStatus, error.message, true);
    notify(error.message, "error");
  } finally {
    if (request === outfitLatest) {
      outfitResult.removeAttribute("aria-busy");
      buildOutfitBtn.disabled = !outfitMode.value;
      shuffleOutfitBtn.disabled = false;
    }
  }
}

function openEditor(garment) {
  lastFocused = document.activeElement;
  form.reset();
  editingId = garment ? garment.id : null;
  $("editor-title").textContent = garment ? "Edit item" : "Add item";
  $("form-error").textContent = "";
  if (garment) {
    for (const key of ["name", "category", "color", "season"]) {
      form.elements[key].value = garment[key];
    }
  }
  const allModes = garment ? [...new Set([...modes, ...garment.modes])] : modes;
  $("mode-boxes").replaceChildren(...allModes.map((mode) => {
    const label = make("label");
    const box = make("input");
    box.type = "checkbox";
    box.value = mode;
    box.checked = Boolean(garment && garment.modes.includes(mode));
    label.append(box, mode);
    return label;
  }));
  editor.showModal();
  form.elements.name.focus();
}

async function refresh() {
  const modesError = await loadModes();
  await load(modesError);
}

async function remove(garment) {
  if (!confirm(`Delete ${garment.name}?`)) return;
  try {
    await api(`/api/garments/${garment.id}`, "DELETE");
    notify(`Deleted "${garment.name}".`);
    await refresh();
  } catch (error) {
    setStatus($("status"), error.message, true);
    notify(error.message, "error");
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const chosen = [...form.querySelectorAll("#mode-boxes input:checked")].map((box) => box.value);
  const custom = form.elements.custom.value.trim().toLowerCase().replace(/\s+/g, " ");
  if (custom && !chosen.includes(custom)) chosen.push(custom);
  const body = {
    name: form.elements.name.value.trim(),
    category: form.elements.category.value,
    color: form.elements.color.value.trim().toLowerCase(),
    season: form.elements.season.value.trim().toLowerCase(),
    modes: chosen,
  };
  const isNew = editingId === null;
  const save = event.submitter;
  save.disabled = true; // stops double saves
  try {
    const url = isNew ? "/api/garments" : `/api/garments/${editingId}`;
    await api(url, isNew ? "POST" : "PUT", body);
    editor.close();
    notify(isNew ? `Added "${body.name}".` : `Saved "${body.name}".`);
    await refresh();
  } catch (error) {
    $("form-error").textContent = error.message;
  } finally {
    save.disabled = false;
  }
});

function setupScrollReveal() {
  const supportsViewTimeline = CSS.supports && CSS.supports("animation-timeline: view()");
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (supportsViewTimeline || prefersReduced || !("IntersectionObserver" in window)) return;
  const sections = document.querySelectorAll(".reveal");
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("reveal-visible");
        observer.unobserve(entry.target);
      });
    },
    { threshold: 0.08 }
  );
  sections.forEach((section) => {
    section.classList.add("reveal-pending");
    observer.observe(section);
  });
}

let timer;
filters.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(load, 250);
});
$("add").addEventListener("click", () => openEditor());
$("cancel").addEventListener("click", () => editor.close());
editor.addEventListener("click", (event) => {
  if (event.target === editor) editor.close();
});
editor.addEventListener("close", () => {
  if (lastFocused && lastFocused.isConnected) lastFocused.focus();
  else $("add").focus();
});
buildOutfitBtn.addEventListener("click", () => requestOutfit(false));
shuffleOutfitBtn.addEventListener("click", () => requestOutfit(true));
outfitMode.addEventListener("change", () => {
  outfitLatest++;
  outfitResult.removeAttribute("aria-busy");
  outfitResult.replaceChildren();
  shuffleOutfitBtn.hidden = true;
  setStatus(outfitStatus, "");
  buildOutfitBtn.disabled = !outfitMode.value;
});
loadTodayBtn.addEventListener("click", () => requestToday());
todayMode.addEventListener("change", () => {
  todayLatest++;
  todayResult.removeAttribute("aria-busy");
  todayResult.replaceChildren();
  todayWeather.replaceChildren();
  todayWeather.hidden = true;
  setStatus(todayStatus, "");
  loadTodayBtn.disabled = !todayMode.value;
});
setupScrollReveal();
refresh().then(() => {
  if (todayMode.value) requestToday();
});
