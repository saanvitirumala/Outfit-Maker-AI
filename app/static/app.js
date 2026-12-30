// DOM references and shared state
const $ = (id) => document.getElementById(id);
const grid = $("closet-grid");
const filters = $("filters");
const form = $("garment-form");
const editor = $("editor");
const outfitMode = $("outfit-mode");
const outfitModePills = $("outfit-mode-pills");
const buildOutfitBtn = $("build-outfit");
const shuffleOutfitBtn = $("shuffle-outfit");
const saveOutfitFavBtn = $("save-outfit-fav");
const outfitStatus = $("outfit-status");
const outfitDisplay = $("outfit-display");
const outfitDisplayTitle = $("outfit-display-title");
const outfitResult = $("outfit-result");
const outfitDiagnosis = $("outfit-diagnosis");
const todayMode = $("today-mode");
const todayModePills = $("today-mode-pills");
const loadTodayBtn = $("load-today");
const saveTodayFavBtn = $("save-today-fav");
const todayDisplay = $("today-display");
const todayWeather = $("today-weather");
const todayStatus = $("today-status");
const todayResult = $("today-result");
const currentLocationLabel = $("current-location-label");
const useMyLocationBtn = $("use-my-location");
const toggleLocationSearchBtn = $("toggle-location-search");
const locationPanel = $("location-panel");
const citySearchForm = $("city-search-form");
const cityQueryInput = $("city-query");
const citySearchBtn = $("city-search-btn");
const resetLocationBtn = $("reset-location");
const locationStatus = $("location-status");
const cityResults = $("city-results");
const clearFiltersBtn = $("clear-filters");
const filterToggleBtn = $("toggle-filters");
const filterPanel = $("filter-panel");
const categoryTabs = $("category-tabs");
const showMoreBtn = $("show-more");
const favoritesStatus = $("favorites-status");
const favoritesList = $("favorites-list");
const scanPhotoBtn = $("scan-photo");
const scanInput = $("scan-input");
const scanNote = $("scan-note");
const garmentPhotoInput = $("garment-photo");
const photoPreviewRow = $("photo-preview-row");
const photoPreview = $("photo-preview");
const removePhotoBtn = $("remove-photo");
const previewDialog = $("preview");
const closePreviewBtn = $("close-preview");
const previewMedia = $("preview-media");
const previewEditBtn = $("preview-edit");
const previewDeleteBtn = $("preview-delete");
const toast = $("toast");
const colorWheel = $("color-wheel");
const colorBrightness = $("color-brightness");
const colorPreviewSwatch = $("color-preview-swatch");
const colorNamePreview = $("color-name-preview");
const MAX_PHOTO_BYTES = 5 * 1024 * 1024;
const CLOSET_PAGE_SIZE = 8;
const LOCATION_STORAGE_KEY = "outfit_maker_location_v1";
const DEFAULT_LOCATION = { label: "Albany, NY", lat: null, lon: null };
const CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]')?.content || "";
let locationStorageUnavailable = false;
let savedLocation = loadSavedLocation();
let modes = [];
let editingId = null;
let lastFocused = null;
let previewGarment = null;
let previewLastFocused = null;
let pendingPhotoFile = null;
let previewObjectUrl = null;
let editingHasSavedPhoto = false;
let removeSavedPhoto = false;
let currentOutfit = null;
let currentToday = null;
let currentFavorites = [];
const favoriteMutations = new Set();
let closetItems = [];
let visibleGarments = CLOSET_PAGE_SIZE;
let lockedOutfit = {};
let colorWheelState = { hue: 215, saturation: 0.6 };
let toastTimer;
let latest = 0;
let outfitLatest = 0;
let todayLatest = 0;

// Restore a coordinate-based location only when browser storage is available and valid.
function loadSavedLocation() {
  try {
    const raw = localStorage.getItem(LOCATION_STORAGE_KEY);
    if (!raw) return { ...DEFAULT_LOCATION };
    const parsed = JSON.parse(raw);
    if (
      parsed &&
      typeof parsed.label === "string" &&
      typeof parsed.lat === "number" &&
      typeof parsed.lon === "number"
    ) {
      return { label: parsed.label, lat: parsed.lat, lon: parsed.lon };
    }
  } catch {
    locationStorageUnavailable = true;
  }
  return { ...DEFAULT_LOCATION };
}

function saveLocation(loc) {
  savedLocation = { ...loc };
  currentLocationLabel.textContent = savedLocation.label;
  try {
    if (savedLocation.lat === null || savedLocation.lon === null) {
      localStorage.removeItem(LOCATION_STORAGE_KEY);
    } else {
      localStorage.setItem(LOCATION_STORAGE_KEY, JSON.stringify(savedLocation));
    }
    return true;
  } catch {
    locationStorageUnavailable = true;
    return false;
  }
}

async function api(url, method = "GET", body) {
  // FormData is handled directly so photo uploads retain their multipart boundary.
  const isFormData = body instanceof FormData;
  const headers = {};
  if (body && !isFormData) headers["Content-Type"] = "application/json";
  if (method !== "GET" && CSRF_TOKEN) headers["X-CSRF-Token"] = CSRF_TOKEN;
  const response = await fetch(url, {
    method,
    headers,
    body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
  });
  if (response.status === 401) {
    window.location.href = "/login";
    throw new Error("Please sign in again.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || "Something went wrong. Try again.");
    error.status = response.status;
    throw error;
  }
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

function mediaNode(garment) {
  const photoUrl = photoUrlFor(garment);
  if (!photoUrl) return swatchNode(garment.color);
  const img = make("img", "", "swatch garment-photo");
  img.src = photoUrl;
  img.alt = garment.name;
  img.loading = "lazy";
  img.addEventListener("error", () => {
    img.replaceWith(swatchNode(garment.color));
  }, { once: true });
  return img;
}

function photoUrlFor(garment) {
  return typeof garment.photo_url === "string" &&
    /^\/uploads\/[A-Za-z0-9._-]+$/.test(garment.photo_url)
    ? garment.photo_url
    : "";
}

function card(garment) {
  const item = make("article", "", "card");
  const trigger = make("button", "", "card-trigger");
  trigger.type = "button";
  trigger.setAttribute("aria-label", `Preview ${garment.name}`);
  trigger.append(
    mediaNode(garment),
    make("h3", garment.name),
    make("p", `${garment.category}, ${garment.color}, ${garment.season}`),
    make("p", garment.modes.join(", ") || "No modes yet")
  );
  trigger.addEventListener("click", () => openPreview(garment));

  const menu = make("details", "", "card-menu");
  const summary = make("summary", "Actions");
  const actions = make("div", "", "card-menu-actions");
  actions.append(
    button("Edit", `Edit ${garment.name}`, () => openEditor(garment)),
    button("Delete", `Delete ${garment.name}`, () => remove(garment))
  );
  menu.append(summary, actions);
  item.append(trigger, menu);
  return item;
}

function openPreview(garment) {
  previewLastFocused = document.activeElement;
  previewGarment = garment;
  previewMedia.replaceChildren(mediaNode(garment));
  $("preview-title").textContent = garment.name;
  $("preview-category").textContent = garment.category;
  $("preview-color").textContent = garment.color;
  $("preview-season").textContent = garment.season;
  $("preview-modes").textContent = garment.modes.join(", ") || "No modes yet";
  previewDialog.showModal();
  closePreviewBtn.focus();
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

function renderCloset() {
  const page = closetItems.slice(0, visibleGarments);
  grid.replaceChildren(...page.map(card));
  showMoreBtn.hidden = page.length >= closetItems.length;
  const remaining = closetItems.length - page.length;
  showMoreBtn.textContent = `Show ${Math.min(CLOSET_PAGE_SIZE, remaining)} more`;
}

// Closet loading
async function load(modesError = "") {
  const request = ++latest;
  const query = new URLSearchParams();
  let hasFilters = false;
  filters.querySelectorAll("[name]").forEach((field) => {
    if (field.value.trim()) {
      query.set(field.name, field.value.trim());
      hasFilters = true;
    }
  });
  clearFiltersBtn.hidden = !hasFilters;
  grid.setAttribute("aria-busy", "true");
  if (!grid.children.length) showLoadingCards(grid, 3);
  setStatus($("status"), "Loading closet…");
  try {
    const { garments } = await api(`/api/garments?${query}`);
    if (request !== latest) return; // a newer search replaced this one
    closetItems = garments;
    visibleGarments = CLOSET_PAGE_SIZE;
    renderCloset();
    const countText = garments.length
      ? `${garments.length} ${garments.length === 1 ? "item" : "items"}`
      : hasFilters
        ? "No items match your filters. Try clearing them."
        : "Your closet is empty. Add your first item or scan a photo to get started.";
    setStatus(
      $("status"),
      modesError ? `${countText} (Could not load modes: ${modesError})` : countText,
      Boolean(modesError)
    );
  } catch (error) {
    if (request !== latest) return;
    closetItems = [];
    grid.replaceChildren();
    showMoreBtn.hidden = true;
    setStatus($("status"), error.message, true);
    notify(error.message, "error");
  } finally {
    if (request === latest) grid.removeAttribute("aria-busy");
  }
}

function renderModePills(select, container) {
  const activeMode = select.value;
  const options = [...select.options].filter((option) => option.value);
  container.replaceChildren(
    ...options.map((option) => {
      const pill = make("button", option.textContent, "mode-pill");
      pill.type = "button";
      pill.setAttribute("aria-pressed", String(option.value === activeMode));
      pill.addEventListener("click", () => {
        select.value = option.value;
        select.dispatchEvent(new Event("change", { bubbles: true }));
      });
      return pill;
    })
  );
}

async function loadModes() {
  try {
    modes = (await api("/api/modes")).modes;
  } catch (error) {
    outfitMode.replaceChildren(new Option("Unavailable", ""));
    buildOutfitBtn.disabled = true;
    setStatus(outfitStatus, error.message, true);
    todayMode.replaceChildren(new Option("Unavailable", ""));
    outfitModePills.replaceChildren();
    todayModePills.replaceChildren();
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
    renderModePills(outfitMode, outfitModePills);
    buildOutfitBtn.disabled = false;

    todayMode.replaceChildren(...modes.map((m) => new Option(m, m)));
    todayMode.value = modes.includes(chosenTodayMode) ? chosenTodayMode : modes[0];
    renderModePills(todayMode, todayModePills);
    loadTodayBtn.disabled = false;
  } else {
    outfitMode.replaceChildren(new Option("No modes available", ""));
    outfitModePills.replaceChildren();
    buildOutfitBtn.disabled = true;
    setStatus(outfitStatus, "No modes available. Add an item with a mode first.");

    todayMode.replaceChildren(new Option("No modes available", ""));
    todayModePills.replaceChildren();
    loadTodayBtn.disabled = true;
    setStatus(todayStatus, "No modes available. Add an item with a mode first.");
  }
  return "";
}

// Today's weather-aware outfit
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
    if (savedLocation.lat !== null && savedLocation.lon !== null) {
      query.set("lat", savedLocation.lat);
      query.set("lon", savedLocation.lon);
      query.set("location", savedLocation.label);
    }
    const data = await api(`/api/today?${query}`);
    if (request !== todayLatest) return;
    renderWeatherSummary(data);
    if (!data.outfit) {
      currentToday = null;
      todayDisplay.hidden = true;
      todayResult.replaceChildren();
      setStatus(todayStatus, data.reason || "No outfit could be built for today.");
      syncFavoriteButtons();
      return;
    }
    const slots = ["top", "bottom", "shoes", "jacket"].filter((slot) => data.outfit[slot]);
    todayResult.replaceChildren(...slots.map((slot) => outfitCard(slot, data.outfit[slot])));
    currentToday = { mode, outfit: data.outfit };
    todayDisplay.hidden = false;
    syncFavoriteButtons();
    const jacketNote = data.outfit.jacket ? " Jacket included." : "";
    setStatus(todayStatus, `Here is today’s ${mode} outfit.${jacketNote}`);
  } catch (error) {
    if (request !== todayLatest) return;
    currentToday = null;
    todayDisplay.hidden = true;
    syncFavoriteButtons();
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
  const item = make("article", "", "card outfit-piece");
  const details = make("div", "", "outfit-piece-details");
  item.append(
    mediaNode(garment),
    details
  );
  details.append(
    make("p", slot, "slot-label"),
    make("h3", garment.name),
    make("p", `${garment.color}, ${garment.season}`)
  );
  return item;
}

const SVG_NS = "http://www.w3.org/2000/svg";
const mannequinShapes = {
  jacket: [
    "M141 117 159 105 175 117 166 133 153 143 151 270 130 270 130 170 115 183 98 164 120 132Z",
    "M219 117 201 105 185 117 194 133 207 143 209 270 230 270 230 170 245 183 262 164 240 132Z",
  ],
  top: "M143 124 160 110 175 122H185L200 110 217 124 236 147 219 162 205 146 205 267H155V146L141 162 124 147Z",
  bottom: "M142 264H218L225 448 203 451 180 333 157 451 135 448Z",
  shoes: [
    "M137 444H162L160 474 130 482Q118 481 124 470L137 458Z",
    "M198 444H223L235 458 248 470Q254 481 242 482L212 474Z",
  ],
};

function svgElement(tag, attributes = {}) {
  const node = document.createElementNS(SVG_NS, tag);
  Object.entries(attributes).forEach(([name, value]) => node.setAttribute(name, String(value)));
  return node;
}

function garmentColor(garment) {
  if (garment.color === "off-white") return "#f3efe4";
  return CSS.supports("color", garment.color) ? garment.color : "#8e8e93";
}

function mannequinSvg(outfit) {
  const svg = svgElement("svg", {
    class: "mannequin-svg",
    viewBox: "0 0 360 510",
    "aria-hidden": "true",
    focusable: "false",
  });
  svg.append(
    svgElement("circle", { cx: 180, cy: 52, r: 23, class: "mannequin-skin" }),
    svgElement("path", {
      d: "M165 76H195L200 109 180 123 160 109Z",
      class: "mannequin-skin",
    }),
    svgElement("path", {
      d: "M142 111 164 101 180 114 196 101 218 111 240 143 222 160 208 143 213 270H147L152 143 138 160 120 143Z",
      class: "mannequin-body",
    }),
    svgElement("path", {
      d: "M147 264H213L224 448 202 451 180 333 158 451 136 448Z",
      class: "mannequin-body",
    })
  );

  // Draw the base top before the jacket so the outer layer stays in front.
  ["top", "jacket", "bottom", "shoes"].forEach((slot, index) => {
    const garment = outfit[slot];
    if (!garment || photoUrlFor(garment)) return;
    const group = svgElement("g", { class: "mannequin-garment is-animated" });
    group.style.setProperty("--piece-index", index);
    const shapes = Array.isArray(mannequinShapes[slot])
      ? mannequinShapes[slot]
      : [mannequinShapes[slot]];
    shapes.forEach((path) => {
      group.append(
        svgElement("path", {
          d: path,
          fill: garmentColor(garment),
          class: `mannequin-clothing mannequin-${slot}`,
        })
      );
    });
    if (slot === "jacket") {
      group.append(
        svgElement("path", {
          d: "M166 133 180 150 194 133M180 150V260",
          class: "mannequin-jacket-detail",
        })
      );
    }
    svg.append(group);
  });
  return svg;
}

function outfitLockButton(slot, garment) {
  const isLocked = Boolean(lockedOutfit[slot]);
  const lockButton = make("button", isLocked ? "Locked" : "Lock", "lock-toggle");
  lockButton.type = "button";
  lockButton.setAttribute("aria-pressed", String(isLocked));
  lockButton.setAttribute("aria-label", `${isLocked ? "Unlock" : "Lock"} ${slot}: ${garment.name}`);
  lockButton.addEventListener("click", () => {
    if (lockedOutfit[slot]) delete lockedOutfit[slot];
    else lockedOutfit[slot] = garment;
    renderManualOutfit(currentOutfit.outfit);
  });
  return lockButton;
}

function manualOutfitLabel(slot, garment, index, usePhotos) {
  const label = make("article", "", "outfit-label is-animated");
  label.style.setProperty("--piece-index", index);
  if (usePhotos) label.append(mediaNode(garment));
  const details = make("div", "", "outfit-label-details");
  details.append(
    make("p", slot, "slot-label"),
    make("h3", garment.name),
    make("p", garment.color)
  );
  label.append(details, outfitLockButton(slot, garment));
  return label;
}

function renderManualOutfit(outfit) {
  const slots = ["jacket", "top", "bottom", "shoes"].filter((slot) => outfit[slot]);
  const usePhotos = slots.some((slot) => photoUrlFor(outfit[slot]));
  const presentation = make(
    "div",
    "",
    `outfit-presentation${usePhotos ? " photo-stack" : ""}`
  );
  const labels = make("div", "", "outfit-labels");
  slots.forEach((slot, index) => {
    labels.append(manualOutfitLabel(slot, outfit[slot], index, usePhotos));
  });
  if (usePhotos) {
    presentation.append(labels);
  } else {
    presentation.append(mannequinSvg(outfit), labels);
  }
  outfitResult.replaceChildren(presentation);
}

function openAddForSlot(slot, mode) {
  openEditor();
  form.elements.category.value = slot;
  const modeBox = [...$("mode-boxes").querySelectorAll("input")].find((box) => box.value === mode);
  if (modeBox) modeBox.checked = true;
  else form.elements.custom.value = mode;
}

function openEditorWithMode(garment, mode) {
  openEditor(garment);
  const modeBox = [...$("mode-boxes").querySelectorAll("input")].find((box) => box.value === mode);
  if (modeBox) modeBox.checked = true;
}

async function showOutfitDiagnosis(mode, reason, request) {
  outfitDiagnosis.hidden = false;
  outfitDiagnosis.replaceChildren(make("p", "Checking saved garment categories and mode tags…"));
  try {
    const { garments } = await api("/api/garments");
    if (request !== outfitLatest) return;
    outfitDiagnosis.replaceChildren(
      make("h3", `Closet check for ${mode}`),
      make("p", reason || "The website could not build an outfit from the current closet.")
    );
    const missing = ["top", "bottom", "shoes"].flatMap((slot) => {
      const inCategory = garments.filter((garment) => garment.category === slot);
      const tagged = inCategory.filter((garment) => garment.modes.includes(mode));
      return tagged.length ? [] : [{ slot, inCategory }];
    });
    if (!missing.length) {
      outfitDiagnosis.append(
        make(
          "p",
          `The saved closet has a ${mode}-tagged top, bottom, and shoes. Review the outfit reason above and the colors on those pieces.`
        )
      );
      return;
    }
    const list = make("ul", "", "diagnosis-list");
    missing.forEach(({ slot, inCategory }) => {
      const row = make("li", "", "diagnosis-row");
      const noun = slot === "shoes" ? "shoes" : `${slot}s`;
      row.append(
        make(
          "span",
          inCategory.length
            ? `No ${noun} are tagged ${mode}.`
            : `There are no ${noun} in your closet.`
        )
      );
      if (inCategory.length) {
        const actions = make("div", "", "diagnosis-actions");
        inCategory.forEach((garment) => {
          actions.append(
            button(`Edit ${garment.name}`, `Edit ${garment.name} and add the ${mode} tag`, () => openEditorWithMode(garment, mode))
          );
        });
        row.append(actions);
      } else {
        row.append(
          button(`Add ${slot}`, `Add a ${slot} tagged ${mode}`, () => openAddForSlot(slot, mode))
        );
      }
      list.append(row);
    });
    outfitDiagnosis.append(list);
  } catch (error) {
    if (request !== outfitLatest) return;
    outfitDiagnosis.replaceChildren(
      make("p", `Could not check the saved closet: ${error.message}`, "is-error")
    );
  }
}

// Preserve deleted garments with a clear placeholder in saved favorites.
function missingFavoriteItemCard(slot) {
  const item = make("article", "", "card missing-item");
  item.append(
    make("span", "", "swatch missing-swatch"),
    make("p", slot, "slot-label"),
    make("h3", "Item removed"),
    make("p", "This garment was deleted from your closet.")
  );
  return item;
}

function favoriteCard(favorite) {
  const wrap = make("article", "", "card favorite-card");
  const header = make("div", "", "favorite-header");
  const titleWrap = make("div");
  titleWrap.append(
    make("h3", favorite.mode, "favorite-mode"),
    make("p", new Date(favorite.created_at).toLocaleDateString(), "favorite-date")
  );
  header.append(
    titleWrap,
    button("Remove", `Remove ${favorite.mode} favorite`, () => removeFavorite(favorite.id))
  );
  const gridEl = make("div", "", "grid outfit-grid favorite-items");
  gridEl.append(
    ...favorite.items.map((item) =>
      item.missing || !item.garment
        ? missingFavoriteItemCard(item.slot)
        : outfitCard(item.slot, item.garment)
    )
  );
  wrap.append(header, gridEl);
  return wrap;
}

// Favorites loading and mutations
function renderFavorites() {
  favoritesList.replaceChildren(...currentFavorites.map(favoriteCard));
  setStatus(
    favoritesStatus,
    currentFavorites.length
      ? `${currentFavorites.length} saved ${currentFavorites.length === 1 ? "outfit" : "outfits"}`
      : "No favorite outfits saved yet. Build an outfit and tap its heart to save it."
  );
  syncFavoriteButtons();
}

async function loadFavorites() {
  setStatus(favoritesStatus, "Loading favorites…");
  favoritesList.setAttribute("aria-busy", "true");
  try {
    const { favorites } = await api("/api/favorites");
    currentFavorites = favorites;
    renderFavorites();
  } catch (error) {
    currentFavorites = [];
    favoritesList.replaceChildren();
    setStatus(favoritesStatus, error.message, true);
  } finally {
    favoritesList.removeAttribute("aria-busy");
    syncFavoriteButtons();
  }
}

function favoriteForSnapshot(snapshot) {
  if (!snapshot || !snapshot.outfit) return null;
  const slots = Object.keys(snapshot.outfit).sort();
  return currentFavorites.find((favorite) => {
    if (favorite.mode !== snapshot.mode || favorite.items.length !== slots.length) return false;
    return favorite.items.every(
      (item) =>
        slots.includes(item.slot) &&
        item.garment_id === snapshot.outfit[item.slot]?.id
    );
  }) || null;
}

function syncFavoriteButton(snapshot, btn) {
  if (!btn) return;
  const favorite = favoriteForSnapshot(snapshot);
  btn.textContent = favorite ? "♥" : "♡";
  btn.setAttribute("aria-pressed", String(Boolean(favorite)));
  btn.setAttribute(
    "aria-label",
    favorite
      ? `Remove ${snapshot.mode} outfit from favorites`
      : `Save ${snapshot?.mode || "this"} outfit to favorites`
  );
  btn.title = favorite ? "Remove from favorites" : "Save to favorites";
  btn.classList.toggle("is-saved", Boolean(favorite));
}

function syncFavoriteButtons() {
  syncFavoriteButton(currentOutfit, saveOutfitFavBtn);
  syncFavoriteButton(currentToday, saveTodayFavBtn);
}

async function saveFavorite(snapshot, btn) {
  if (!snapshot || !snapshot.outfit) return;
  // Both panels can show the same outfit; prevent concurrent duplicate mutations.
  const mutationKey = JSON.stringify([
    snapshot.mode,
    ...Object.entries(snapshot.outfit)
      .map(([slot, garment]) => [slot, garment?.id])
      .sort(([first], [second]) => first.localeCompare(second)),
  ]);
  if (favoriteMutations.has(mutationKey)) return;
  favoriteMutations.add(mutationKey);
  const existing = favoriteForSnapshot(snapshot);
  const outfitIds = Object.fromEntries(
    Object.entries(snapshot.outfit)
      .filter(([, garment]) => garment && garment.id)
      .map(([slot, garment]) => [slot, garment.id])
  );
  btn.disabled = true;
  try {
    if (existing) {
      await api(`/api/favorites/${existing.id}`, "DELETE");
      currentFavorites = currentFavorites.filter((favorite) => favorite.id !== existing.id);
      notify("Removed from favorites.");
    } else {
      const { favorite } = await api("/api/favorites", "POST", {
        mode: snapshot.mode,
        outfit: outfitIds,
      });
      if (!favorite || !Array.isArray(favorite.items)) {
        throw new Error("The favorite was not returned. Please refresh and check your saved outfits.");
      }
      currentFavorites = [favorite, ...currentFavorites];
      notify("Saved to favorites.");
    }
    renderFavorites();
  } catch (error) {
    notify(error.message, "error");
  } finally {
    favoriteMutations.delete(mutationKey);
    btn.disabled = false;
    syncFavoriteButtons();
  }
}

async function removeFavorite(favoriteId) {
  if (!confirm("Remove this favorite outfit?")) return;
  try {
    await api(`/api/favorites/${favoriteId}`, "DELETE");
    currentFavorites = currentFavorites.filter((favorite) => favorite.id !== favoriteId);
    notify("Removed from favorites.");
    renderFavorites();
  } catch (error) {
    setStatus(favoritesStatus, error.message, true);
    notify(error.message, "error");
  }
}

const neutralOutfitColors = new Set([
  "black", "white", "gray", "grey", "beige", "navy", "tan", "off-white", "cream", "ivory",
]);

function outfitColorsClash(first, second) {
  const firstColor = first.color.toLowerCase();
  const secondColor = second.color.toLowerCase();
  return !neutralOutfitColors.has(firstColor) &&
    !neutralOutfitColors.has(secondColor) &&
    firstColor !== secondColor;
}

async function shuffleWithLocks(mode) {
  const query = new URLSearchParams({ mode });
  const { garments } = await api(`/api/garments?${query}`);
  const slots = ["top", "bottom", "shoes"];
  const choices = slots.map((slot) => {
    if (lockedOutfit[slot]) {
      const saved = garments.find((garment) => garment.id === lockedOutfit[slot].id);
      if (!saved) {
        throw new Error(`The locked ${slot} is no longer tagged ${mode}. Unlock it or edit its modes.`);
      }
      return [saved];
    }
    return garments.filter((garment) => garment.category === slot);
  });
  if (choices.some((items) => !items.length)) {
    throw new Error(`No ${mode} top, bottom, and shoes are available for this combination.`);
  }
  const valid = [];
  for (const top of choices[0]) {
    for (const bottom of choices[1]) {
      if (outfitColorsClash(top, bottom)) continue;
      for (const shoes of choices[2]) {
        if (!outfitColorsClash(top, shoes) && !outfitColorsClash(bottom, shoes)) {
          valid.push({ top, bottom, shoes });
        }
      }
    }
  }
  if (!valid.length) {
    throw new Error("No color-compatible outfit remains with those locks. Unlock a piece and shuffle again.");
  }
  return valid[Math.floor(Math.random() * valid.length)];
}

async function requestOutfit(isShuffle = false) {
  const mode = outfitMode.value;
  if (!mode) {
    setStatus(outfitStatus, "Pick a mode first.");
    return;
  }
  if (!isShuffle) lockedOutfit = {};
  const request = ++outfitLatest;
  const previousOutfit = currentOutfit;
  buildOutfitBtn.disabled = true;
  shuffleOutfitBtn.disabled = true;
  saveOutfitFavBtn.disabled = true;
  outfitResult.setAttribute("aria-busy", "true");
  showLoadingCards(outfitResult, 3);
  outfitDiagnosis.hidden = true;
  outfitDiagnosis.replaceChildren();
  setStatus(outfitStatus, isShuffle ? "Finding another outfit…" : "Building your outfit…");
  try {
    let data;
    if (isShuffle && Object.keys(lockedOutfit).length) {
      data = { outfit: await shuffleWithLocks(mode), reason: null };
    } else {
      const query = new URLSearchParams({ mode });
      data = await api(`/api/outfit?${query}`);
    }
    if (request !== outfitLatest) return;
    if (!data.outfit) {
      currentOutfit = null;
      lockedOutfit = {};
      outfitDisplay.hidden = true;
      outfitResult.replaceChildren();
      shuffleOutfitBtn.hidden = true;
      setStatus(outfitStatus, data.reason || "No outfit could be built for this mode.");
      syncFavoriteButtons();
      await showOutfitDiagnosis(mode, data.reason, request);
      return;
    }
    renderManualOutfit(data.outfit);
    currentOutfit = { mode, outfit: data.outfit };
    outfitDisplayTitle.textContent = `${mode} outfit`;
    outfitDisplay.hidden = false;
    shuffleOutfitBtn.hidden = false;
    setStatus(
      outfitStatus,
      isShuffle ? `Here is another ${mode} outfit.` : `Here is a ${mode} outfit.`
    );
    syncFavoriteButtons();
  } catch (error) {
    if (request !== outfitLatest) return;
    if (isShuffle && previousOutfit) {
      currentOutfit = previousOutfit;
      renderManualOutfit(previousOutfit.outfit);
    } else {
      currentOutfit = null;
      lockedOutfit = {};
      outfitDisplay.hidden = true;
      outfitResult.replaceChildren();
      shuffleOutfitBtn.hidden = true;
    }
    setStatus(outfitStatus, error.message, true);
    notify(error.message, "error");
    syncFavoriteButtons();
  } finally {
    if (request === outfitLatest) {
      outfitResult.removeAttribute("aria-busy");
      buildOutfitBtn.disabled = !outfitMode.value;
      shuffleOutfitBtn.disabled = false;
      saveOutfitFavBtn.disabled = false;
    }
  }
}

function clearPreviewUrl() {
  if (previewObjectUrl) {
    URL.revokeObjectURL(previewObjectUrl);
    previewObjectUrl = null;
  }
}

// Local photo preview state
function showPhotoPreview(src) {
  photoPreview.src = src;
  photoPreviewRow.hidden = false;
}

function hidePhotoPreview() {
  photoPreview.removeAttribute("src");
  photoPreviewRow.hidden = true;
}

// A new file is kept locally until the garment save successfully completes.
function setPendingPhoto(file) {
  clearPreviewUrl();
  pendingPhotoFile = file || null;
  if (pendingPhotoFile) {
    previewObjectUrl = URL.createObjectURL(pendingPhotoFile);
    showPhotoPreview(previewObjectUrl);
    removeSavedPhoto = false;
  }
}

// Garment editor also supports scanned suggestions and existing-photo removal.
function openEditor(garment, suggestion = null, initialPhotoFile = null, noteText = "", noteIsError = false) {
  lastFocused = document.activeElement;
  form.reset();
  clearPreviewUrl();
  pendingPhotoFile = null;
  removeSavedPhoto = false;
  editingId = garment ? garment.id : null;
  editingHasSavedPhoto = Boolean(garment && garment.photo_url);

  $("editor-title").textContent = garment
    ? "Edit item"
    : suggestion
      ? "Review scanned item"
      : "Add item";
  $("form-error").textContent = "";

  if (noteText) {
    scanNote.textContent = noteText;
    scanNote.classList.toggle("is-error", noteIsError);
    scanNote.hidden = false;
  } else {
    scanNote.textContent = "";
    scanNote.classList.remove("is-error");
    scanNote.hidden = true;
  }

  const source = garment || suggestion;
  const selectedModes = source && Array.isArray(source.modes) ? source.modes : [];
  if (source) {
    if (source.name) form.elements.name.value = source.name;
    if (source.category) form.elements.category.value = source.category;
    if (source.color) form.elements.color.value = source.color;
    if (source.season) form.elements.season.value = source.season;
  }
  updateColorPreview(form.elements.color.value);

  const allModes = garment ? [...new Set([...modes, ...selectedModes])] : modes;
  $("mode-boxes").replaceChildren(...allModes.map((mode) => {
    const label = make("label");
    const box = make("input");
    box.type = "checkbox";
    box.value = mode;
    box.checked = selectedModes.includes(mode);
    label.append(box, mode);
    return label;
  }));

  if (suggestion && selectedModes.length) {
    const unknownModes = selectedModes.filter((mode) => !allModes.includes(mode));
    if (unknownModes.length) form.elements.custom.value = unknownModes.join(", ");
  }

  if (initialPhotoFile) {
    setPendingPhoto(initialPhotoFile);
  } else if (editingHasSavedPhoto) {
    showPhotoPreview(garment.photo_url);
  } else {
    hidePhotoPreview();
  }

  editor.showModal();
  form.elements.name.focus();
}

async function refresh() {
  const modesError = await loadModes();
  await Promise.all([load(modesError), loadFavorites()]);
}

async function remove(garment) {
  if (!confirm(`Delete ${garment.name}?`)) return false;
  try {
    await api(`/api/garments/${garment.id}`, "DELETE");
    notify(`Deleted "${garment.name}".`);
    await refresh();
    return true;
  } catch (error) {
    setStatus($("status"), error.message, true);
    notify(error.message, "error");
    return false;
  }
}

function parseCustomModes(text) {
  const result = [];
  for (const piece of text.split(",")) {
    const cleaned = piece.trim().toLowerCase().replace(/\s+/g, " ");
    if (cleaned && !result.includes(cleaned)) result.push(cleaned);
  }
  return result;
}

const namedColorPalette = [
  ["black", "#000000"], ["white", "#ffffff"], ["gray", "#808080"],
  ["navy", "#000080"], ["blue", "#0000ff"], ["teal", "#008080"],
  ["green", "#008000"], ["yellow", "#ffff00"], ["orange", "#ffa500"],
  ["red", "#ff0000"], ["pink", "#ffc0cb"], ["purple", "#800080"],
  ["brown", "#a52a2a"], ["beige", "#f5f5dc"], ["cream", "#fffdd0"],
];

function hslToRgb(hue, saturation, lightness) {
  const chroma = (1 - Math.abs(2 * lightness - 1)) * saturation;
  const section = hue / 60;
  const secondary = chroma * (1 - Math.abs((section % 2) - 1));
  let rgb;
  if (section < 1) rgb = [chroma, secondary, 0];
  else if (section < 2) rgb = [secondary, chroma, 0];
  else if (section < 3) rgb = [0, chroma, secondary];
  else if (section < 4) rgb = [0, secondary, chroma];
  else if (section < 5) rgb = [secondary, 0, chroma];
  else rgb = [chroma, 0, secondary];
  const offset = lightness - chroma / 2;
  return rgb.map((value) => Math.round((value + offset) * 255));
}

function nearestColorName(hex) {
  const rgb = [1, 3, 5].map((index) => parseInt(hex.slice(index, index + 2), 16));
  let nearest = namedColorPalette[0][0];
  let distance = Infinity;
  namedColorPalette.forEach(([name, value]) => {
    const candidate = [1, 3, 5].map((index) => parseInt(value.slice(index, index + 2), 16));
    const score = rgb.reduce((sum, channel, index) => sum + (channel - candidate[index]) ** 2, 0);
    if (score < distance) {
      nearest = name;
      distance = score;
    }
  });
  return nearest;
}

function updateColorPreview(value, wheelColor = "") {
  const color = wheelColor || value.trim();
  if (!color) {
    colorPreviewSwatch.style.backgroundColor = "transparent";
    colorNamePreview.textContent = "Type a color name or choose from the wheel.";
    return;
  }
  if (CSS.supports("color", color)) colorPreviewSwatch.style.backgroundColor = color;
  else colorPreviewSwatch.style.backgroundColor = "transparent";
  colorNamePreview.textContent = wheelColor
    ? `Suggested: ${value} (${wheelColor})`
    : `Preview: ${value}`;
}

function setupColorPicker() {
  const context = colorWheel.getContext("2d");
  if (!context) return;
  const width = colorWheel.width;
  const height = colorWheel.height;
  const radius = Math.min(width, height) / 2 - 2;
  const centerX = width / 2;
  const centerY = height / 2;
  const wheelPixels = context.createImageData(width, height);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const dx = x - centerX;
      const dy = y - centerY;
      const distance = Math.sqrt(dx * dx + dy * dy);
      if (distance > radius) continue;
      const hue = (Math.atan2(dy, dx) * 180 / Math.PI + 360) % 360;
      const saturation = distance / radius;
      const [red, green, blue] = hslToRgb(hue, saturation, 0.5);
      const offset = (y * width + x) * 4;
      wheelPixels.data[offset] = red;
      wheelPixels.data[offset + 1] = green;
      wheelPixels.data[offset + 2] = blue;
      wheelPixels.data[offset + 3] = 255;
    }
  }

  function drawWheel() {
    context.putImageData(wheelPixels, 0, 0);
    const angle = colorWheelState.hue * Math.PI / 180;
    const markerRadius = radius * colorWheelState.saturation;
    const x = centerX + Math.cos(angle) * markerRadius;
    const y = centerY + Math.sin(angle) * markerRadius;
    context.beginPath();
    context.arc(x, y, 7, 0, Math.PI * 2);
    context.fillStyle = "#fff";
    context.fill();
    context.lineWidth = 2;
    context.strokeStyle = "#111";
    context.stroke();
  }

  function setWheelColor() {
    const brightness = Number(colorBrightness.value) / 100;
    const [red, green, blue] = hslToRgb(
      colorWheelState.hue,
      colorWheelState.saturation,
      brightness
    );
    const hex = `#${[red, green, blue].map((value) => value.toString(16).padStart(2, "0")).join("")}`;
    const name = nearestColorName(hex);
    form.elements.color.value = name;
    colorWheel.setAttribute("aria-valuenow", String(Math.round(colorWheelState.hue)));
    colorWheel.setAttribute(
      "aria-valuetext",
      `${name}, hue ${Math.round(colorWheelState.hue)} degrees, saturation ${Math.round(colorWheelState.saturation * 100)} percent`
    );
    updateColorPreview(name, hex);
    drawWheel();
  }

  function setFromPointer(event) {
    const rect = colorWheel.getBoundingClientRect();
    const scaleX = width / rect.width;
    const scaleY = height / rect.height;
    const dx = (event.clientX - rect.left) * scaleX - centerX;
    const dy = (event.clientY - rect.top) * scaleY - centerY;
    const distance = Math.min(radius, Math.sqrt(dx * dx + dy * dy));
    colorWheelState.hue = (Math.atan2(dy, dx) * 180 / Math.PI + 360) % 360;
    colorWheelState.saturation = distance / radius;
    setWheelColor();
  }

  let activePointer = null;
  colorWheel.addEventListener("pointerdown", (event) => {
    activePointer = event.pointerId;
    colorWheel.setPointerCapture(event.pointerId);
    setFromPointer(event);
    event.preventDefault();
  });
  colorWheel.addEventListener("pointermove", (event) => {
    if (event.pointerId === activePointer) setFromPointer(event);
  });
  colorWheel.addEventListener("pointerup", (event) => {
    if (event.pointerId === activePointer) activePointer = null;
  });
  colorWheel.addEventListener("pointercancel", () => {
    activePointer = null;
  });
  colorWheel.addEventListener("keydown", (event) => {
    const keys = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"];
    if (!keys.includes(event.key)) return;
    event.preventDefault();
    if (event.key === "ArrowLeft") colorWheelState.hue = (colorWheelState.hue + 355) % 360;
    if (event.key === "ArrowRight") colorWheelState.hue = (colorWheelState.hue + 5) % 360;
    if (event.key === "ArrowUp") colorWheelState.saturation = Math.min(1, colorWheelState.saturation + 0.05);
    if (event.key === "ArrowDown") colorWheelState.saturation = Math.max(0, colorWheelState.saturation - 0.05);
    if (event.key === "Home") colorWheelState.saturation = 0;
    if (event.key === "End") colorWheelState.saturation = 1;
    setWheelColor();
  });
  colorBrightness.addEventListener("input", setWheelColor);
  form.elements.color.addEventListener("input", () => updateColorPreview(form.elements.color.value));
  drawWheel();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const chosen = [...form.querySelectorAll("#mode-boxes input:checked")].map((box) => box.value);
  for (const custom of parseCustomModes(form.elements.custom.value)) {
    if (!chosen.includes(custom)) chosen.push(custom);
  }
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
  $("form-error").textContent = "";
  try {
    const url = isNew ? "/api/garments" : `/api/garments/${editingId}`;
    const saved = await api(url, isNew ? "POST" : "PUT", body);
    const savedId = isNew ? saved.id : editingId;

    let photoWarning = "";
    if (pendingPhotoFile) {
      const formData = new FormData();
      formData.append("photo", pendingPhotoFile);
      try {
        await api(`/api/garments/${savedId}/photo`, "POST", formData);
      } catch (photoError) {
        photoWarning = ` (Photo not saved: ${photoError.message})`;
      }
    } else if (!isNew && removeSavedPhoto && editingHasSavedPhoto) {
      try {
        await api(`/api/garments/${savedId}/photo`, "DELETE");
      } catch (photoError) {
        photoWarning = ` (Photo not removed: ${photoError.message})`;
      }
    }

    editor.close();
    const baseMsg = isNew ? `Added "${body.name}".` : `Saved "${body.name}".`;
    notify(baseMsg + photoWarning, photoWarning ? "error" : "success");
    await refresh();
  } catch (error) {
    $("form-error").textContent = error.message;
  } finally {
    save.disabled = false;
  }
});

async function handleScanFile(file) {
  if (!file) return;
  if (file.size > MAX_PHOTO_BYTES) {
    notify("Photo must be 5 MB or smaller.", "error");
    return;
  }
  scanPhotoBtn.disabled = true;
  const originalText = scanPhotoBtn.textContent;
  scanPhotoBtn.textContent = "Scanning…";
  setStatus($("status"), "Scanning photo for garment details…");
  try {
    const formData = new FormData();
    formData.append("photo", file);
    const { suggestion } = await api("/api/scan", "POST", formData);
    openEditor(
      null,
      suggestion,
      file,
      "Review and edit these AI suggestions before saving.",
      false
    );
  } catch (error) {
    notify(error.message, "error");
    const keepPhoto = error.status !== 400 && error.status !== 413;
    openEditor(
      null,
      null,
      keepPhoto ? file : null,
      `${error.message} You can enter the details manually below.`,
      true
    );
  } finally {
    scanPhotoBtn.disabled = false;
    scanPhotoBtn.textContent = originalText;
    scanInput.value = "";
  }
}

// Progressive reveal fallback for browsers without CSS view timelines.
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

// Scroll and pointer input share one frame-scheduled rack renderer.
function setupStoryCarousel() {
  const track = $("story");
  const stage = $("rack-stage");
  if (!track || !stage) return;

  const items = [...stage.querySelectorAll("[data-rack-item]")];
  const shirts = items.map((item) => item.querySelector(".rack-shirt"));
  const callouts = [...track.querySelectorAll("[data-story-callout]")];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let dragOffset = 0;
  let dragVelocity = 0;
  let inertiaVelocity = 0;
  let hangerSwing = 0;
  let lastRotation = null;
  let lastFrameTime = 0;
  let frameRequest = 0;
  let activePointer = null;
  let pointerStartX = 0;
  let pointerStartY = 0;
  let pointerLastX = 0;
  let pointerLastTime = 0;
  let horizontalDrag = false;
  let verticalGesture = false;
  let destroyed = false;

  function clamp(value) {
    return Math.max(0, Math.min(1, value));
  }

  function getProgress() {
    const distance = track.offsetHeight - window.innerHeight;
    if (distance <= 0) return 0;
    return clamp(-track.getBoundingClientRect().top / distance);
  }

  function updateCallouts(progress) {
    if (reducedMotion) return;
    const firstBlend = clamp((progress - 0.32) / 0.18);
    const lastBlend = clamp((progress - 0.82) / 0.18);
    const opacityByIndex = [1 - firstBlend, firstBlend * (1 - lastBlend), lastBlend];
    const activeIndex = progress < 0.5 ? 1 : 2;
    const travel = window.innerWidth < 620 ? 108 : 82;
    callouts.forEach((callout) => {
      const index = Number(callout.dataset.storyIndex);
      const opacity = opacityByIndex[index] || 0;
      const direction = index < activeIndex ? -1 : 1;
      callout.style.opacity = opacity;
      callout.style.transform = `translateY(${direction * (1 - opacity) * travel}px)`;
    });
  }

  function renderFrame(now) {
    frameRequest = 0;
    if (destroyed) return;

    const elapsed = lastFrameTime ? Math.min(32, now - lastFrameTime) : 16;
    lastFrameTime = now;
    if (!reducedMotion && !activePointer && Math.abs(inertiaVelocity) > 0.005) {
      dragOffset += inertiaVelocity * elapsed;
      inertiaVelocity *= Math.exp(-elapsed / 360);
    } else if (activePointer) {
      inertiaVelocity = 0;
    }

    const progress = reducedMotion ? 0 : getProgress();
    const rotation = reducedMotion ? 0 : -progress * 120 + dragOffset;
    const movement = lastRotation === null ? 0 : rotation - lastRotation;
    const targetSwing = reducedMotion
      ? 0
      : Math.max(-8, Math.min(8, movement * (16 / elapsed) * 0.3));
    hangerSwing += (targetSwing - hangerSwing) * Math.min(1, elapsed / 90);
    lastRotation = rotation;

    // Keep each hanger on the circular rail and scale its depth around the shared center.
    items.forEach((item, index) => {
      const slot = Number(item.dataset.slotAngle);
      const angle = slot + rotation;
      const radians = angle * Math.PI / 180;
      const facing = Math.max(0, Math.cos(radians));
      const scale = 0.74 + facing * 0.26;
      item.style.transform =
        `translate(-50%, -13%) rotateY(${angle}deg) translateZ(var(--rack-radius)) scale(${scale})`;
      item.style.opacity = 0.24 + facing * 0.76;
      shirts[index].style.transform = `rotate(${hangerSwing * Math.cos(radians)}deg)`;
    });
    updateCallouts(progress);

    if (
      !reducedMotion &&
      (Math.abs(inertiaVelocity) > 0.005 || Math.abs(hangerSwing) > 0.08)
    ) {
      frameRequest = requestAnimationFrame(renderFrame);
    } else {
      lastFrameTime = 0;
    }
  }

  function requestRender() {
    if (!frameRequest && !destroyed) frameRequest = requestAnimationFrame(renderFrame);
  }

  function onPointerDown(event) {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    activePointer = event.pointerId;
    pointerStartX = pointerLastX = event.clientX;
    pointerStartY = event.clientY;
    pointerLastTime = performance.now();
    dragVelocity = 0;
    horizontalDrag = false;
    verticalGesture = false;
    inertiaVelocity = 0;
    stage.classList.add("is-dragging");
    stage.setPointerCapture(event.pointerId);
  }

  function onPointerMove(event) {
    if (event.pointerId !== activePointer || verticalGesture) return;
    const totalX = event.clientX - pointerStartX;
    const totalY = event.clientY - pointerStartY;
    if (!horizontalDrag) {
      if (Math.max(Math.abs(totalX), Math.abs(totalY)) < 5) return;
      if (Math.abs(totalY) > Math.abs(totalX)) {
        verticalGesture = true;
        stage.classList.remove("is-dragging");
        return;
      }
      horizontalDrag = true;
    }

    const now = performance.now();
    const elapsed = Math.max(1, now - pointerLastTime);
    const delta = event.clientX - pointerLastX;
    const rotationDelta = delta * 0.7;
    dragOffset += rotationDelta;
    dragVelocity = Math.max(-0.9, Math.min(0.9, rotationDelta / elapsed));
    pointerLastX = event.clientX;
    pointerLastTime = now;
    requestRender();
  }

  function onPointerEnd(event, cancelled = false) {
    if (event.pointerId !== activePointer) return;
    activePointer = null;
    stage.classList.remove("is-dragging");
    inertiaVelocity = horizontalDrag && !cancelled ? dragVelocity : 0;
    horizontalDrag = false;
    verticalGesture = false;
    requestRender();
  }

  function onPageHide() {
    destroyed = true;
    if (frameRequest) cancelAnimationFrame(frameRequest);
    window.removeEventListener("scroll", requestRender);
    window.removeEventListener("resize", requestRender);
    window.removeEventListener("pagehide", onPageHide);
    stage.removeEventListener("pointerdown", onPointerDown);
    stage.removeEventListener("pointermove", onPointerMove);
    stage.removeEventListener("pointerup", onPointerEnd);
    stage.removeEventListener("pointercancel", onPointerCancel);
  }

  function onPointerCancel(event) {
    onPointerEnd(event, true);
  }

  window.addEventListener("pagehide", onPageHide);
  if (!reducedMotion) {
    window.addEventListener("scroll", requestRender, { passive: true });
    window.addEventListener("resize", requestRender);
    stage.addEventListener("pointerdown", onPointerDown);
    stage.addEventListener("pointermove", onPointerMove);
    stage.addEventListener("pointerup", onPointerEnd);
    stage.addEventListener("pointercancel", onPointerCancel);
  }
  requestRender();
}

// Location controls
function openLocationPanel() {
  locationPanel.hidden = false;
  toggleLocationSearchBtn.setAttribute("aria-expanded", "true");
  cityQueryInput.focus();
}

function closeLocationPanel() {
  locationPanel.hidden = true;
  toggleLocationSearchBtn.setAttribute("aria-expanded", "false");
  cityResults.replaceChildren();
  setStatus(locationStatus, "");
}

function handleUseMyLocation() {
  if (!("geolocation" in navigator)) {
    openLocationPanel();
    setStatus(locationStatus, "Your browser cannot share location. Search for a city instead.", true);
    return;
  }
  useMyLocationBtn.disabled = true;
  const originalText = useMyLocationBtn.textContent;
  useMyLocationBtn.textContent = "Locating…";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      useMyLocationBtn.disabled = false;
      useMyLocationBtn.textContent = originalText;
      const persisted = saveLocation({
        label: "Your location",
        lat: Number(pos.coords.latitude.toFixed(4)),
        lon: Number(pos.coords.longitude.toFixed(4)),
      });
      closeLocationPanel();
      notify(
        persisted
          ? "Updated weather to your location."
          : "Location updated, but this browser couldn't remember it.",
        persisted ? "success" : "error"
      );
      if (todayMode.value) requestToday();
    },
    (err) => {
      useMyLocationBtn.disabled = false;
      useMyLocationBtn.textContent = originalText;
      openLocationPanel();
      const message =
        err.code === 1
          ? "Location permission was denied. Search for a city below instead."
          : "Could not get your location right now. Search for a city below instead.";
      setStatus(locationStatus, message, true);
    },
    { timeout: 10000 }
  );
}

async function handleCitySearch(event) {
  event.preventDefault();
  const q = cityQueryInput.value.trim();
  if (!q) {
    setStatus(locationStatus, "Type a city name first.", true);
    cityQueryInput.focus();
    return;
  }
  citySearchBtn.disabled = true;
  setStatus(locationStatus, "Searching cities…");
  cityResults.replaceChildren();
  try {
    const { results } = await api(`/api/geocode?${new URLSearchParams({ q })}`);
    if (!results.length) {
      setStatus(locationStatus, `No cities found for "${q}". Try another spelling.`);
      return;
    }
    setStatus(locationStatus, "Choose your city:");
    cityResults.replaceChildren(
      ...results.map((city) => {
        const li = make("li");
        const pick = make("button", city.label, "city-choice");
        pick.type = "button";
        pick.addEventListener("click", () => {
          const persisted = saveLocation({ label: city.label, lat: city.lat, lon: city.lon });
          closeLocationPanel();
          notify(
            persisted
              ? `Location set to ${city.label}.`
              : `Location set to ${city.label}, but this browser couldn't remember it.`,
            persisted ? "success" : "error"
          );
          if (todayMode.value) requestToday();
        });
        li.append(pick);
        return li;
      })
    );
  } catch (error) {
    setStatus(locationStatus, error.message, true);
  } finally {
    citySearchBtn.disabled = false;
  }
}

// UI event wiring
let timer;
function scheduleClosetLoad() {
  clearTimeout(timer);
  visibleGarments = CLOSET_PAGE_SIZE;
  timer = setTimeout(load, 220);
}
function syncCategoryTabs() {
  const selectedCategory = filters.querySelector('[name="category"]').value;
  categoryTabs.querySelectorAll("[data-category]").forEach((tab) => {
    const active = tab.dataset.category === selectedCategory;
    tab.classList.toggle("is-active", active);
    tab.setAttribute("aria-pressed", String(active));
  });
}
filters.addEventListener("input", scheduleClosetLoad);
filters.addEventListener("change", (event) => {
  if (event.target.name === "category") syncCategoryTabs();
  scheduleClosetLoad();
});
filterToggleBtn.addEventListener("click", () => {
  filterPanel.hidden = !filterPanel.hidden;
  filterToggleBtn.setAttribute("aria-expanded", String(!filterPanel.hidden));
});
categoryTabs.addEventListener("click", (event) => {
  const tab = event.target.closest("[data-category]");
  if (!tab) return;
  filters.querySelector('[name="category"]').value = tab.dataset.category;
  categoryTabs.querySelectorAll("[data-category]").forEach((buttonEl) => {
    const active = buttonEl === tab;
    buttonEl.classList.toggle("is-active", active);
    buttonEl.setAttribute("aria-pressed", String(active));
  });
  scheduleClosetLoad();
});
showMoreBtn.addEventListener("click", () => {
  visibleGarments += CLOSET_PAGE_SIZE;
  renderCloset();
});
clearFiltersBtn.addEventListener("click", () => {
  filters.querySelectorAll("[name]").forEach((field) => {
    field.value = "";
  });
  syncCategoryTabs();
  load();
});
useMyLocationBtn.addEventListener("click", handleUseMyLocation);
toggleLocationSearchBtn.addEventListener("click", () => {
  if (locationPanel.hidden) openLocationPanel();
  else closeLocationPanel();
});
citySearchForm.addEventListener("submit", handleCitySearch);
resetLocationBtn.addEventListener("click", () => {
  const persisted = saveLocation(DEFAULT_LOCATION);
  closeLocationPanel();
  notify(
    persisted
      ? "Reset weather location to Albany, NY."
      : "Albany selected for now, but this browser couldn't remember the change.",
    persisted ? "success" : "error"
  );
  if (todayMode.value) requestToday();
});
currentLocationLabel.textContent = savedLocation.label;
if (locationStorageUnavailable) {
  notify("Couldn't read the saved location in this browser. Using Albany for now.", "error");
}
$("add").addEventListener("click", () => openEditor());
scanPhotoBtn.addEventListener("click", () => scanInput.click());
scanInput.addEventListener("change", () => handleScanFile(scanInput.files[0]));
garmentPhotoInput.addEventListener("change", () => {
  const file = garmentPhotoInput.files[0];
  if (!file) return;
  if (file.size > MAX_PHOTO_BYTES) {
    $("form-error").textContent = "Photo must be 5 MB or smaller.";
    garmentPhotoInput.value = "";
    return;
  }
  $("form-error").textContent = "";
  setPendingPhoto(file);
});
removePhotoBtn.addEventListener("click", () => {
  garmentPhotoInput.value = "";
  setPendingPhoto(null);
  removeSavedPhoto = editingHasSavedPhoto;
  hidePhotoPreview();
});
$("cancel").addEventListener("click", () => editor.close());
closePreviewBtn.addEventListener("click", () => previewDialog.close());
previewDialog.addEventListener("click", (event) => {
  if (event.target === previewDialog) previewDialog.close();
});
previewDialog.addEventListener("close", () => {
  previewGarment = null;
  if (previewLastFocused && previewLastFocused.isConnected) previewLastFocused.focus();
});
previewEditBtn.addEventListener("click", () => {
  const garment = previewGarment;
  if (!garment) return;
  previewDialog.close();
  openEditor(garment);
});
previewDeleteBtn.addEventListener("click", async () => {
  const garment = previewGarment;
  if (!garment) return;
  if (await remove(garment)) previewDialog.close();
});
editor.addEventListener("click", (event) => {
  if (event.target === editor) editor.close();
});
editor.addEventListener("close", () => {
  clearPreviewUrl();
  pendingPhotoFile = null;
  if (lastFocused && lastFocused.isConnected) lastFocused.focus();
  else $("add").focus();
});
buildOutfitBtn.addEventListener("click", () => requestOutfit(false));
shuffleOutfitBtn.addEventListener("click", () => requestOutfit(true));
saveOutfitFavBtn.addEventListener("click", () => saveFavorite(currentOutfit, saveOutfitFavBtn));
outfitMode.addEventListener("change", () => {
  outfitLatest++;
  currentOutfit = null;
  lockedOutfit = {};
  outfitDisplay.hidden = true;
  outfitResult.removeAttribute("aria-busy");
  outfitResult.replaceChildren();
  outfitDiagnosis.hidden = true;
  outfitDiagnosis.replaceChildren();
  shuffleOutfitBtn.hidden = true;
  setStatus(outfitStatus, "");
  buildOutfitBtn.disabled = !outfitMode.value;
  renderModePills(outfitMode, outfitModePills);
  syncFavoriteButtons();
});
loadTodayBtn.addEventListener("click", () => requestToday());
saveTodayFavBtn.addEventListener("click", () => saveFavorite(currentToday, saveTodayFavBtn));
todayMode.addEventListener("change", () => {
  todayLatest++;
  currentToday = null;
  todayDisplay.hidden = true;
  todayResult.removeAttribute("aria-busy");
  todayResult.replaceChildren();
  todayWeather.replaceChildren();
  todayWeather.hidden = true;
  setStatus(todayStatus, "");
  loadTodayBtn.disabled = !todayMode.value;
  renderModePills(todayMode, todayModePills);
  syncFavoriteButtons();
});
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}
setupColorPicker();
setupScrollReveal();
setupStoryCarousel();
refresh().then(() => {
  if (todayMode.value) requestToday();
});
