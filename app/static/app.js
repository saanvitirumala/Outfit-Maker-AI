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

async function api(url, method = "GET", body) {
  const isFormData = body instanceof FormData;
  const response = await fetch(url, {
    method,
    headers: body && !isFormData ? { "Content-Type": "application/json" } : {},
    body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
  });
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

function showPhotoPreview(src) {
  photoPreview.src = src;
  photoPreviewRow.hidden = false;
}

function hidePhotoPreview() {
  photoPreview.removeAttribute("src");
  photoPreviewRow.hidden = true;
}

function setPendingPhoto(file) {
  clearPreviewUrl();
  pendingPhotoFile = file || null;
  if (pendingPhotoFile) {
    previewObjectUrl = URL.createObjectURL(pendingPhotoFile);
    showPhotoPreview(previewObjectUrl);
    removeSavedPhoto = false;
  }
}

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
refresh().then(() => {
  if (todayMode.value) requestToday();
});
