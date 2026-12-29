// DOM references and shared state
const $ = (id) => document.getElementById(id);
const grid = $("closet-grid");
const filters = $("filters");
const form = $("garment-form");
const editor = $("editor");
const outfitMode = $("outfit-mode");
const buildOutfitBtn = $("build-outfit");
const shuffleOutfitBtn = $("shuffle-outfit");
const saveOutfitFavBtn = $("save-outfit-fav");
const outfitStatus = $("outfit-status");
const outfitResult = $("outfit-result");
const todayMode = $("today-mode");
const loadTodayBtn = $("load-today");
const saveTodayFavBtn = $("save-today-fav");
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
const MAX_PHOTO_BYTES = 5 * 1024 * 1024;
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
  if (!garment.photo_url) return swatchNode(garment.color);
  const img = make("img", "", "swatch garment-photo");
  img.src = garment.photo_url;
  img.alt = garment.name;
  img.loading = "lazy";
  img.addEventListener("error", () => {
    img.replaceWith(swatchNode(garment.color));
  }, { once: true });
  return img;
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

  const row = make("div", "", "row");
  row.append(
    button("Edit", `Edit ${garment.name}`, () => openEditor(garment)),
    button("Delete", `Delete ${garment.name}`, () => remove(garment))
  );
  item.append(trigger, row);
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
    grid.replaceChildren(...garments.map(card));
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
      saveTodayFavBtn.hidden = true;
      todayResult.replaceChildren();
      setStatus(todayStatus, data.reason || "No outfit could be built for today.");
      return;
    }
    const slots = ["top", "bottom", "shoes", "jacket"].filter((slot) => data.outfit[slot]);
    todayResult.replaceChildren(...slots.map((slot) => outfitCard(slot, data.outfit[slot])));
    currentToday = { mode, outfit: data.outfit };
    saveTodayFavBtn.hidden = false;
    const jacketNote = data.outfit.jacket ? " Jacket included." : "";
    setStatus(todayStatus, `Here is today’s ${mode} outfit.${jacketNote}`);
  } catch (error) {
    if (request !== todayLatest) return;
    currentToday = null;
    saveTodayFavBtn.hidden = true;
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
    mediaNode(garment),
    make("p", slot, "slot-label"),
    make("h3", garment.name),
    make("p", `${garment.color}, ${garment.season}`)
  );
  return item;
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
async function loadFavorites() {
  setStatus(favoritesStatus, "Loading favorites…");
  favoritesList.setAttribute("aria-busy", "true");
  try {
    const { favorites } = await api("/api/favorites");
    favoritesList.replaceChildren(...favorites.map(favoriteCard));
    setStatus(
      favoritesStatus,
      favorites.length
        ? `${favorites.length} saved ${favorites.length === 1 ? "outfit" : "outfits"}`
        : "No favorite outfits saved yet. Build an outfit and click Save favorite."
    );
  } catch (error) {
    favoritesList.replaceChildren();
    setStatus(favoritesStatus, error.message, true);
  } finally {
    favoritesList.removeAttribute("aria-busy");
  }
}

async function saveFavorite(snapshot, btn) {
  if (!snapshot || !snapshot.outfit) return;
  const outfitIds = {};
  for (const [slot, garment] of Object.entries(snapshot.outfit)) {
    if (garment && garment.id) outfitIds[slot] = garment.id;
  }
  btn.disabled = true;
  try {
    await api("/api/favorites", "POST", { mode: snapshot.mode, outfit: outfitIds });
    notify("Saved to favorites.");
    await loadFavorites();
  } catch (error) {
    notify(error.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function removeFavorite(favoriteId) {
  if (!confirm("Remove this favorite outfit?")) return;
  try {
    await api(`/api/favorites/${favoriteId}`, "DELETE");
    notify("Removed from favorites.");
    await loadFavorites();
  } catch (error) {
    setStatus(favoritesStatus, error.message, true);
    notify(error.message, "error");
  }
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
  saveOutfitFavBtn.disabled = true;
  outfitResult.setAttribute("aria-busy", "true");
  showLoadingCards(outfitResult, 3);
  setStatus(outfitStatus, isShuffle ? "Finding another outfit…" : "Building your outfit…");
  try {
    const query = new URLSearchParams({ mode });
    const data = await api(`/api/outfit?${query}`);
    if (request !== outfitLatest) return;
    if (!data.outfit) {
      currentOutfit = null;
      outfitResult.replaceChildren();
      shuffleOutfitBtn.hidden = true;
      saveOutfitFavBtn.hidden = true;
      setStatus(outfitStatus, data.reason || "No outfit could be built for this mode.");
      return;
    }
    const slots = ["top", "bottom", "shoes"].filter((slot) => data.outfit[slot]);
    outfitResult.replaceChildren(...slots.map((slot) => outfitCard(slot, data.outfit[slot])));
    currentOutfit = { mode, outfit: data.outfit };
    shuffleOutfitBtn.hidden = false;
    saveOutfitFavBtn.hidden = false;
    setStatus(
      outfitStatus,
      isShuffle ? `Here is another ${mode} outfit.` : `Here is a ${mode} outfit.`
    );
  } catch (error) {
    if (request !== outfitLatest) return;
    currentOutfit = null;
    outfitResult.replaceChildren();
    shuffleOutfitBtn.hidden = true;
    saveOutfitFavBtn.hidden = true;
    setStatus(outfitStatus, error.message, true);
    notify(error.message, "error");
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

// Scroll-driven artwork sequence; canvas placeholder remains when frames are unavailable.
function setupStorySequence() {
  const track = $("story");
  const canvas = $("story-canvas");
  const note = $("story-frame-note");
  if (!track || !canvas || !note) return;

  const context = canvas.getContext("2d");
  if (!context) return;

  const callouts = [...track.querySelectorAll("[data-story-callout]")];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const frameCount = 120;
  const frames = [];
  let sequenceReady = false;
  let targetProgress = 0;
  let currentProgress = 0;
  let frameRequest = 0;
  let lastFrameTime = 0;
  let observer = null;
  let destroyed = false;

  function clamp(value) {
    return Math.max(0, Math.min(1, value));
  }

  function frameUrl(index) {
    return `/static/sequence/frame_${String(index + 1).padStart(4, "0")}.webp`;
  }

  function drawPlaceholder(progress) {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    context.clearRect(0, 0, width, height);

    const scale = Math.min(width / 900, height / 560);
    const drift = (progress - 0.5) * 28;
    context.save();
    context.translate(width / 2, height / 2);
    context.scale(scale, scale);

    function garment(color, x, y, angle) {
      context.save();
      context.translate(x, y);
      context.rotate(angle);
      context.shadowColor = "rgba(26, 34, 45, .16)";
      context.shadowBlur = 28;
      context.shadowOffsetY = 16;
      context.fillStyle = color;
      context.beginPath();
      context.moveTo(-58, -150);
      context.lineTo(-132, -112);
      context.lineTo(-208, -42);
      context.lineTo(-166, 12);
      context.lineTo(-126, -20);
      context.lineTo(-126, 158);
      context.quadraticCurveTo(0, 177, 126, 158);
      context.lineTo(126, -20);
      context.lineTo(166, 12);
      context.lineTo(208, -42);
      context.lineTo(132, -112);
      context.lineTo(58, -150);
      context.quadraticCurveTo(0, -104, -58, -150);
      context.closePath();
      context.fill();
      context.restore();
    }

    garment("#c99b7d", -115 - drift, 10, -0.11);
    garment("#b9c8dc", 115 + drift, -2, 0.11);
    garment("#41597a", 0, -18, Math.sin(progress * Math.PI) * 0.025);
    context.restore();
  }

  function drawFrame(progress) {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    if (!sequenceReady) {
      drawPlaceholder(progress);
      return;
    }

    const image = frames[Math.round(progress * (frameCount - 1))];
    const scale = Math.min(width / image.naturalWidth, height / image.naturalHeight);
    const drawWidth = image.naturalWidth * scale;
    const drawHeight = image.naturalHeight * scale;
    context.clearRect(0, 0, width, height);
    context.drawImage(image, (width - drawWidth) / 2, (height - drawHeight) / 2, drawWidth, drawHeight);
  }

  function updateCallouts(progress) {
    for (const callout of callouts) {
      if (reducedMotion) {
        callout.classList.add("is-active");
        callout.setAttribute("aria-hidden", "false");
        continue;
      }
      const start = Number(callout.dataset.start);
      const end = Number(callout.dataset.end);
      const fade = Math.min(0.06, (end - start) / 3);
      const opacity = Math.min(
        clamp((progress - start) / fade),
        clamp((end - progress) / fade)
      );
      callout.style.opacity = opacity;
      callout.style.transform = `translateY(${(1 - opacity) * 14}px)`;
      callout.classList.toggle("is-active", opacity > 0.01);
      callout.setAttribute("aria-hidden", opacity > 0.01 ? "false" : "true");
    }
  }

  function getProgress() {
    if (reducedMotion) return 0;
    const distance = track.offsetHeight - window.innerHeight;
    if (distance <= 0) return 0;
    return clamp(-track.getBoundingClientRect().top / distance);
  }

  function render() {
    drawFrame(currentProgress);
    updateCallouts(currentProgress);
  }

  function tick(now) {
    const elapsed = lastFrameTime ? now - lastFrameTime : 16;
    lastFrameTime = now;
    const smoothing = 1 - Math.exp(-elapsed / 500);
    currentProgress += (targetProgress - currentProgress) * smoothing;
    render();
    if (Math.abs(targetProgress - currentProgress) > 0.001 && !destroyed) {
      frameRequest = requestAnimationFrame(tick);
    } else {
      currentProgress = targetProgress;
      render();
      frameRequest = 0;
      lastFrameTime = 0;
    }
  }

  function requestRender() {
    targetProgress = getProgress();
    if (!frameRequest) frameRequest = requestAnimationFrame(tick);
  }

  function resizeCanvas() {
    const bounds = canvas.getBoundingClientRect();
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.round(bounds.width * ratio));
    canvas.height = Math.max(1, Math.round(bounds.height * ratio));
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    render();
  }

  function preloadSequence() {
    const first = new Image();
    first.decoding = "async";
    first.onload = () => {
      const pending = Array.from({ length: frameCount - 1 }, (_, index) =>
        new Promise((resolve) => {
          const image = new Image();
          image.decoding = "async";
          image.onload = () => resolve(image);
          image.onerror = () => resolve(null);
          image.src = frameUrl(index + 1);
        })
      );
      Promise.all(pending).then((remaining) => {
        if (destroyed) return;
        if (remaining.some((image) => !image)) {
          note.hidden = false;
          return;
        }
        frames.push(first, ...remaining);
        sequenceReady = true;
        note.hidden = true;
        render();
      });
    };
    first.onerror = () => {
      if (!destroyed) note.hidden = false;
    };
    first.src = frameUrl(0);
  }

  function onPageHide() {
    destroyed = true;
    if (frameRequest) cancelAnimationFrame(frameRequest);
    if (observer) observer.disconnect();
    window.removeEventListener("scroll", requestRender);
    window.removeEventListener("resize", resizeCanvas);
    window.removeEventListener("pagehide", onPageHide);
  }

  resizeCanvas();
  targetProgress = getProgress();
  currentProgress = targetProgress;
  render();
  window.addEventListener("scroll", requestRender, { passive: true });
  window.addEventListener("resize", resizeCanvas);
  window.addEventListener("pagehide", onPageHide);

  if (reducedMotion) {
    updateCallouts(0);
  } else if ("IntersectionObserver" in window) {
    observer = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        observer.disconnect();
        preloadSequence();
      }
    }, { rootMargin: "200px 0px" });
    observer.observe(track);
  } else {
    preloadSequence();
  }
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
filters.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(load, 250);
});
clearFiltersBtn.addEventListener("click", () => {
  filters.querySelectorAll("[name]").forEach((field) => {
    field.value = "";
  });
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
  outfitResult.removeAttribute("aria-busy");
  outfitResult.replaceChildren();
  shuffleOutfitBtn.hidden = true;
  saveOutfitFavBtn.hidden = true;
  setStatus(outfitStatus, "");
  buildOutfitBtn.disabled = !outfitMode.value;
});
loadTodayBtn.addEventListener("click", () => requestToday());
saveTodayFavBtn.addEventListener("click", () => saveFavorite(currentToday, saveTodayFavBtn));
todayMode.addEventListener("change", () => {
  todayLatest++;
  currentToday = null;
  todayResult.removeAttribute("aria-busy");
  todayResult.replaceChildren();
  todayWeather.replaceChildren();
  todayWeather.hidden = true;
  saveTodayFavBtn.hidden = true;
  setStatus(todayStatus, "");
  loadTodayBtn.disabled = !todayMode.value;
});
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}
setupScrollReveal();
setupStorySequence();
refresh().then(() => {
  if (todayMode.value) requestToday();
});
