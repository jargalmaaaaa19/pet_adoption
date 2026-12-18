const menuToggle = document.querySelector(".menu-toggle");
if (menuToggle) {
  const header = menuToggle.closest(".header-inner");
  const mobileLayout = window.matchMedia("(max-width: 1100px)");
  const account = header.querySelector(".account");
  if (account) {
    const dismiss = event => {
      if (!account.contains(event.target)) account.open = false;
    };
    document.addEventListener("click", dismiss);
    document.addEventListener("focusin", dismiss);
  }
  function setMenu(open) {
    if (account) account.open = false;
    header.toggleAttribute("data-menu-open", open);
    menuToggle.setAttribute("aria-expanded", String(open));
  }
  menuToggle.addEventListener("click", () => setMenu(!header.hasAttribute("data-menu-open")));
  document.addEventListener("click", event => {
    if (header.hasAttribute("data-menu-open") && !header.contains(event.target)) setMenu(false);
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && account?.open) {
      account.open = false;
      account.querySelector("summary").focus();
      return;
    }
    if (event.key === "Escape" && header.hasAttribute("data-menu-open")) {
      event.preventDefault();
      setMenu(false);
      menuToggle.focus();
    }
  });
  mobileLayout.addEventListener("change", () => setMenu(false));
  header.dataset.menuReady = "";
  menuToggle.hidden = false;
}

const listingForm = document.querySelector("#listing-form");
if (listingForm) {
  const kind = document.querySelector("#kind");
  const photoInput = document.querySelector("#photo");
  const eventField = document.querySelector("#event-field");
  const contactField = document.querySelector("#contact-field");
  const imageError = document.querySelector("#photo-error");
  const embedded = listingForm.querySelector('input[type="hidden"][name="photo"]');
  const submit = listingForm.querySelector('button[type="submit"]');
  const preview = document.querySelector("#photo-preview");
  const photoLabel = document.querySelector("#photo-label");
  const photoRemove = document.querySelector("#photo-remove");
  const photoPicker = document.querySelector(".photo-picker");
  const removeExistingPhoto = listingForm.elements.namedItem("remove_photo");
  const editing = listingForm.dataset.editing === "true";
  const hasExistingPhoto = listingForm.dataset.hasPhoto === "true";
  function updateFields() {
    eventField.querySelector("label").firstChild.textContent = kind.value === "lost" ? "Алга болсон өдөр" : "Олдсон өдөр";
    photoLabel.textContent = preview.hidden
      ? (kind.value === "found" ? "Зураг сонгох (заавал биш)" : "Зураг сонгох")
      : "Зураг солих";
    eventField.hidden = kind.value === "adopt";
    contactField.hidden = kind.value === "adopt";
    eventField.querySelector("input").required = kind.value === "lost";
    photoInput.required = !editing && kind.value !== "found";
  }
  updateFields();
  kind.addEventListener("change", updateFields);
  function clearPhoto(clearFile = true, removeExisting = false) {
    if (clearFile) photoInput.value = "";
    embedded.value = "";
    removeExistingPhoto.value = removeExisting && hasExistingPhoto ? "1" : "";
    preview.hidden = true;
    preview.removeAttribute("src");
    photoRemove.hidden = true;
    imageError.textContent = "";
    updateFields();
  }
  function selectPhoto(image) {
    if (!image) return;
    const permitted = ["image/jpeg", "image/png", "image/webp"];
    if (image.size > 1500000 || !permitted.includes(image.type)) {
      photoInput.value = "";
      imageError.textContent = "1.5 MB-аас бага JPEG, PNG эсвэл WebP зураг сонгоно уу.";
      return;
    }
    imageError.textContent = "";
    const reader = new FileReader();
    submit.disabled = true;
    submit.setAttribute("aria-busy", "true");
    reader.onload = () => {
      if (photoInput.files[0] !== image) return;
      embedded.value = reader.result;
      removeExistingPhoto.value = "";
      preview.src = reader.result;
      preview.hidden = false;
      photoRemove.hidden = false;
      updateFields();
      submit.disabled = false;
      submit.removeAttribute("aria-busy");
    };
    reader.onerror = () => {
      if (photoInput.files[0] !== image) return;
      photoInput.value = "";
      imageError.textContent = "Зургийг уншиж чадсангүй.";
      submit.disabled = false;
      submit.removeAttribute("aria-busy");
    };
    reader.readAsDataURL(image);
  }
  photoInput.addEventListener("change", () => {
    const image = photoInput.files[0];
    if (image) selectPhoto(image);
  });
  photoRemove.addEventListener("click", () => clearPhoto(true, true));
  photoPicker.addEventListener("dragover", event => {
    event.preventDefault();
    photoPicker.classList.add("is-dragging");
  });
  photoPicker.addEventListener("dragleave", event => {
    if (!photoPicker.contains(event.relatedTarget)) photoPicker.classList.remove("is-dragging");
  });
  photoPicker.addEventListener("drop", event => {
    event.preventDefault();
    photoPicker.classList.remove("is-dragging");
    const image = event.dataTransfer.files[0];
    if (!image) return;
    const transfer = new DataTransfer();
    transfer.items.add(image);
    photoInput.files = transfer.files;
    selectPhoto(image);
  });
}

document.addEventListener("submit", event => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement)) return;
  let prompt = "";
  if (form.matches("[data-confirm-delete]")) {
    prompt = "Энэ зар, түүнтэй холбоотой хүлээгдэж буй хүсэлт болон хадгалсан тэмдэглэгээг бүрмөсөн устгах уу?";
  } else if (form.matches("[data-confirm-close]")) {
    prompt = "Зарлалыг хааж, хүлээгдэж буй хүсэлтүүдийг цуцлах уу?";
  } else if (form.matches("[data-confirm-hide]")) {
    prompt = "Энэ зарлалыг буулгаж, хүлээгдэж буй хүсэлтүүдийг цуцлах уу?";
  } else if (form.matches("[data-confirm-request-delete]")) {
    prompt = "Энэ хүлээгдэж буй хүсэлтийг буцаах уу?";
  } else if (form.matches("[data-confirm-role]")) {
    const role = form.elements.namedItem("role").value;
    prompt = role === "admin" ? "Энэ хэрэглэгчид админы бүх эрхийг олгох уу?"
      : "Энэ хэрэглэгчийн админы эрхийг цуцалж, нэвтрэлтийн session-уудыг дуусгах уу?";
  }
  if (prompt && !window.confirm(prompt)) event.preventDefault();
}, true);

for (const passwordToggle of document.querySelectorAll(".reveal-password")) {
  const input = document.getElementById(passwordToggle.getAttribute("aria-controls"));
  passwordToggle.addEventListener("click", () => {
    const showing = input.type === "password";
    input.type = showing ? "text" : "password";
    passwordToggle.setAttribute("aria-pressed", String(showing));
    passwordToggle.textContent = showing ? "Нуух" : "Харах";
  });
}

const passwordStrengthInput = document.querySelector("#register-password");
const passwordStrengthLabel = document.querySelector("[data-password-strength]");
if (passwordStrengthInput && passwordStrengthLabel) {
  passwordStrengthInput.addEventListener("input", () => {
    const value = passwordStrengthInput.value;
    const variety = [/[a-z]/, /[A-Z]/, /[0-9]/, /[^A-Za-z0-9]/]
      .filter(pattern => pattern.test(value)).length;
    const strength = value.length < 10 ? "weak"
      : value.length >= 14 && variety >= 3 ? "strong" : "medium";
    passwordStrengthLabel.dataset.strength = strength;
    passwordStrengthLabel.textContent = value
      ? "Нууц үгийн түвшин: " + ({ weak: "Сул", medium: "Дунд", strong: "Сайн" })[strength]
      : "";
  });
}

const shareButton = document.querySelector("[data-share-listing]");
if (shareButton) {
  const shareStatus = document.querySelector("[data-share-status]");
  shareButton.addEventListener("click", async () => {
    shareStatus.textContent = "";
    if (navigator.share) {
      try {
        await navigator.share({ title: document.title, url: window.location.href });
        shareStatus.textContent = "Зарын холбоосыг хуваалцлаа.";
        return;
      } catch (error) {
        if (error.name === "AbortError") return;
      }
    }
    try {
      await navigator.clipboard.writeText(window.location.href);
      shareStatus.textContent = "Зарын холбоосыг хууллаа.";
    } catch {
      shareStatus.textContent = "Хуваалцах боломжгүй байна. Хаягийн мөрөөс холбоосоо хуулна уу.";
    }
  });
}

const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");
document.addEventListener("error", event => {
  const image = event.target;
  if (!(image instanceof HTMLImageElement) || !image.classList.contains("pet-photo") || image.dataset.failed) return;
  image.dataset.failed = "true";
  const fallback = document.createElement("div");
  fallback.className = "pet-placeholder";
  fallback.setAttribute("role", "img");
  fallback.setAttribute("aria-label", image.alt || "Амьтны зураг");
  fallback.textContent = "Зураг ачаалсангүй";
  image.replaceWith(fallback);
}, true);
if (!motionPreference.matches && "IntersectionObserver" in window) {
  const revealObserver = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        entry.target.classList.add("motion-reveal");
        revealObserver.unobserve(entry.target);
      }
    }
  }, { rootMargin: "0px 0px 24px 0px" });
  const reveals = document.querySelectorAll(
    ".pet-deck, .filters, .grid > .listing, .dash-grid > .panel, .login-history, .site-footer"
  );
  for (const section of reveals) revealObserver.observe(section);
}

const legacyFavoritesKey = "pet-adoption.saved-listings";
const userId = document.body.dataset.userId;
const favoritesKey = userId ? legacyFavoritesKey + ".user." + userId : legacyFavoritesKey;
const pendingFavoriteChangesKey = favoritesKey + ".pending";
let lastFavoriteRemoval = null;
const favoriteFeedback = document.querySelector("[data-favorite-feedback]");
function readPendingFavoriteChanges() {
  let entries;
  try {
    entries = JSON.parse(localStorage.getItem(pendingFavoriteChangesKey) || "[]");
  } catch (error) {
    if (error instanceof SyntaxError) throw new Error("Таалагдсан зарыг синхрончлох мэдээлэл буруу байна.");
    throw error;
  }
  if (!Array.isArray(entries)) throw new Error("Таалагдсан зарыг синхрончлох мэдээлэл буруу байна.");
  const changes = new Map();
  for (const entry of entries) {
    const id = String(entry?.id);
    if (!/^[1-9][0-9]{0,11}$/.test(id)) continue;
    if (entry.pet === null) {
      changes.set(id, { id, pet: null });
    } else if (entry.pet && typeof entry.pet.title === "string") {
      changes.set(id, { id, pet: { id, title: entry.pet.title } });
    }
  }
  return [...changes.values()];
}

function queueFavoriteChange(id, pet = null) {
  if (!userId) return;
  id = String(id);
  if (!/^[1-9][0-9]{0,11}$/.test(id)) return;
  try {
    const changes = readPendingFavoriteChanges().filter(change => change.id !== id);
    changes.push({ id, pet: pet ? { id, title: pet.title } : null });
    localStorage.setItem(pendingFavoriteChangesKey, JSON.stringify(changes));
  } catch (error) {
    console.error("Could not persist favorite change:", error);
    showFavoriteFeedback("Таалагдсан зарын өөрчлөлтийг синхрончлолд хадгалж чадсангүй.");
    return;
  }
  scheduleFavoriteSync();
}

function readFavorites(storageKey = favoritesKey) {
  try {
    const entries = JSON.parse(localStorage.getItem(storageKey) || "[]");
    if (!Array.isArray(entries)) return [];
    const pets = new Map();
    for (const pet of entries) {
      const id = String(pet?.id);
      if (/^[1-9][0-9]{0,11}$/.test(id) && typeof pet.title === "string" && !pets.has(id)) {
        pets.set(id, { id, title: pet.title });
      }
    }
    return [...pets.values()];
  } catch {
    return [];
  }
}

function updateFavoriteCounts(count) {
  for (const label of document.querySelectorAll("[data-favorite-count]")) {
    label.textContent = count;
    label.hidden = count === 0;
  }
}

function writeFavorites(pets) {
  try {
    localStorage.setItem(favoritesKey, JSON.stringify(pets));
  } catch {
    return false;
  }
  updateFavoriteCounts(pets.length);
  return true;
}

function updateFavoriteButtons(pets = readFavorites()) {
  const saved = new Set(pets.map(pet => String(pet.id)));
  for (const button of document.querySelectorAll("[data-favorite-toggle]")) {
    const active = saved.has(button.dataset.listingId);
    const title = button.dataset.listingTitle || "Амьтан";
    button.setAttribute("aria-pressed", String(active));
    button.setAttribute("aria-label", title + (active ? " зарыг хадгалснаас хасах" : " зарыг дуртайд хадгалах"));
  }
}

function showFavoriteFeedback(text, removedPet = null) {
  if (!favoriteFeedback) return;
  favoriteFeedback.querySelector("[data-favorite-message]").textContent = text;
  const undo = favoriteFeedback.querySelector("[data-favorite-undo]");
  undo.hidden = !removedPet;
  favoriteFeedback.hidden = false;
  lastFavoriteRemoval = removedPet;
}

if (userId) {
  try {
    if (localStorage.getItem(legacyFavoritesKey) !== null) {
      const merged = new Map();
      for (const pet of [...readFavorites(), ...readFavorites(legacyFavoritesKey)]) {
        if (!merged.has(pet.id)) merged.set(pet.id, pet);
      }
      if (writeFavorites([...merged.values()])) {
        localStorage.removeItem(legacyFavoritesKey);
      } else {
        showFavoriteFeedback("Өмнө хадгалсан заруудыг энэ данстай холбож чадсангүй.");
      }
    }
  } catch {
    showFavoriteFeedback("Өмнө хадгалсан заруудыг энэ данстай холбож чадсангүй.");
  }
}

document.addEventListener("click", event => {
  const undo = event.target.closest("[data-favorite-undo]");
  if (!undo || !lastFavoriteRemoval) return;
  const restoredPet = lastFavoriteRemoval;
  const favorites = readFavorites();
  if (favorites.some(pet => pet.id === restoredPet.id)) {
    showFavoriteFeedback("Энэ зар аль хэдийн хадгалагдсан байна.");
    return;
  }
  const restored = [restoredPet, ...favorites];
  if (!writeFavorites(restored)) {
    showFavoriteFeedback("Зарыг сэргээж чадсангүй. Хөтчийн хадгалах тохиргоог шалгана уу.");
    return;
  }
  lastFavoriteRemoval = null;
  updateFavoriteButtons(restored);
  queueFavoriteChange(restoredPet.id, restoredPet);
  showFavoriteFeedback("Хадгалсан амьтныг сэргээлээ.");
});

document.addEventListener("click", event => {
  const button = event.target.closest("[data-favorite-toggle]");
  if (!button) return;
  const id = button.dataset.listingId;
  const title = button.dataset.listingTitle || "Амьтан";
  const favorites = readFavorites();
  const removedPet = favorites.find(pet => pet.id === id) || null;
  const existing = Boolean(removedPet);
  const updated = existing
    ? favorites.filter(pet => pet.id !== id)
    : [{ id, title }, ...favorites];
  if (!writeFavorites(updated)) {
    showFavoriteFeedback("Хадгалж чадсангүй. Хөтчийн хадгалах тохиргоог шалгана уу.");
    return;
  }
  updateFavoriteButtons(updated);
  queueFavoriteChange(id, existing ? null : { id, title });
  showFavoriteFeedback(existing ? "Хадгалсан зараас хаслаа." : "Таалагдсан амьтдад нэмлээ.", removedPet);
});

document.addEventListener("click", event => {
  const link = event.target.closest("a[data-listing-link]");
  if (!link) return;
  try {
    sessionStorage.setItem("pet-adoption.catalog-return", JSON.stringify({
      url: link.dataset.returnTarget || window.location.pathname + window.location.search,
      scrollY: window.scrollY,
      focusHref: link.href,
    }));
  } catch {
    // Keep detail navigation available if session storage is disabled.
  }
});

window.addEventListener("pageshow", () => {
  try {
    const saved = JSON.parse(sessionStorage.getItem("pet-adoption.catalog-return") || "null");
    const current = window.location.pathname + window.location.search;
    if (saved && saved.url === current && Number.isFinite(saved.scrollY)) {
      requestAnimationFrame(() => {
        window.scrollTo(0, saved.scrollY);
        const returnLink = Array.from(document.querySelectorAll("a[data-listing-link]"))
          .find(link => link.href === saved.focusHref);
        returnLink?.focus({ preventScroll: true });
      });
      sessionStorage.removeItem("pet-adoption.catalog-return");
    }
  } catch {
    // Browser storage may be disabled.
  }
});

updateFavoriteButtons();
window.addEventListener("storage", event => {
  if (event.key === favoritesKey || event.key === null) updateFavoriteButtons();
});

const favoritesPage = document.querySelector("[data-favorites]");
if (favoritesPage) {
  const message = favoritesPage.querySelector("[data-favorites-message]");
  const grid = favoritesPage.querySelector("[data-favorite-cards]");
  const emptyState = favoritesPage.querySelector("[data-favorites-empty]");
  let loadVersion = 0;

  function setMessage(value) {
    message.textContent = value;
    message.hidden = !value;
  }

  function unavailableCard(pet) {
    const card = document.createElement("article");
    card.className = "listing favorite-unavailable";
    card.dataset.favoriteId = pet.id;
    const title = document.createElement("h3");
    title.textContent = pet.title;
    const description = document.createElement("p");
    description.textContent = "Энэ зар одоогоор идэвхгүй байна.";
    const remove = document.createElement("button");
    remove.className = "btn ghost";
    remove.type = "button";
    remove.dataset.removeFavorite = "";
    remove.textContent = "Хасах";
    remove.setAttribute("aria-label", pet.title + " зарыг хадгалснаас хасах");
    card.append(title, description, remove);
    return card;
  }

  async function showFavorites(pets) {
    const version = ++loadVersion;
    grid.replaceChildren();
    emptyState.hidden = pets.length > 0;
    if (!pets.length) {
      setMessage("");
      return;
    }
    setMessage("Хадгалсан амьтдыг ачаалж байна…");
    try {
      const batches = [];
      for (let offset = 0; offset < pets.length; offset += 50) {
        const ids = pets.slice(offset, offset + 50).map(pet => pet.id);
        batches.push(fetch("/favorites/cards?ids=" + ids.join(",")).then(response => {
          if (!response.ok) throw new Error("Loading favorite cards failed");
          return response.text();
        }));
      }
      const fragments = await Promise.all(batches);
      if (version !== loadVersion) return;
      const cards = new Map();
      for (const html of fragments) {
        const template = document.createElement("template");
        template.innerHTML = html;
        for (const card of template.content.querySelectorAll("[data-favorite-id]")) {
          cards.set(card.dataset.favoriteId, card);
        }
      }
      grid.replaceChildren(...pets.map(pet => cards.get(pet.id) || unavailableCard(pet)));
      setMessage("");
    } catch {
      if (version === loadVersion) {
        emptyState.hidden = true;
        setMessage("Заруудыг ачаалж чадсангүй. Хуудсаа шинэчлээд дахин оролдоно уу.");
      }
    }
  }

  grid.addEventListener("click", event => {
    const remove = event.target.closest("[data-remove-favorite]");
    if (!remove) return;
    const card = remove.closest("[data-favorite-id]");
    const currentFavorites = readFavorites();
    const removedPet = currentFavorites.find(pet => pet.id === card.dataset.favoriteId)
      || { id: card.dataset.favoriteId, title: card.querySelector("h3")?.textContent || "Амьтан" };
    const pets = currentFavorites.filter(pet => pet.id !== card.dataset.favoriteId);
    if (!writeFavorites(pets)) {
      setMessage("Хадгалсан зараас хасаж чадсангүй. Хөтчийн хадгалах тохиргоог шалгана уу.");
      return;
    }
    updateFavoriteButtons(pets);
    queueFavoriteChange(card.dataset.favoriteId);
    showFavoriteFeedback("Хадгалсан зараас хаслаа.", removedPet);
    const neighbor = card.nextElementSibling || card.previousElementSibling;
    card.remove();
    if (pets.length) setMessage("Хадгалсан зараас хаслаа.");
    else showFavorites(pets);
    (neighbor?.querySelector("[data-remove-favorite]") || document.querySelector("#favorites-title")).focus();
  });

  showFavorites(readFavorites());
  window.addEventListener("pageshow", event => { if (event.persisted) showFavorites(readFavorites()); });
  window.addEventListener("storage", event => {
    if (event.key === favoritesKey || event.key === null) showFavorites(readFavorites());
  });
  window.addEventListener("favorite-sync-updated", () => showFavorites(readFavorites()));
}

let favoriteSyncQueue = Promise.resolve();
function scheduleFavoriteSync() {
  if (!document.body.dataset.userId) return;
  const synchronize = async () => {
    try {
      const response = await fetch("/favorites/data", { cache: "no-store" });
      if (!response.ok) throw new Error("Сервер хадгалсан заруудыг уншиж чадсангүй.");
      let payload;
      try {
        payload = await response.json();
      } catch (error) {
        if (error instanceof SyntaxError) throw new Error("Серверээс буруу мэдээлэл ирлээ.");
        throw error;
      }
      if (!Array.isArray(payload.favorites)) throw new Error("Хадгалсан зарын мэдээлэл буруу байна.");
      const merged = new Map();
      for (const pet of [...payload.favorites, ...readFavorites()]) {
        const id = String(pet?.id);
        if (/^[1-9][0-9]{0,11}$/.test(id) && typeof pet.title === "string" && !merged.has(id)) {
          merged.set(id, { id, title: pet.title });
        }
      }
      const pendingChanges = readPendingFavoriteChanges();
      const pendingSnapshot = JSON.stringify(pendingChanges);
      for (const change of pendingChanges) {
        if (change.pet) merged.set(change.id, change.pet);
        else merged.delete(change.id);
      }
      const pets = [...merged.values()];
      if (JSON.stringify(pets) !== JSON.stringify(readFavorites())) {
        if (!writeFavorites(pets)) throw new Error("Таалагдсан заруудыг хөтөчид хадгалж чадсангүй.");
        updateFavoriteButtons(pets);
        window.dispatchEvent(new Event("favorite-sync-updated"));
      }
      const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";
      const body = new URLSearchParams({
        _csrf: csrf,
        favorites: JSON.stringify(pets.map(pet => pet.id)),
      });
      const saved = await fetch("/favorites/sync", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body,
      });
      if (!saved.ok) throw new Error("Таалагдсан заруудыг данстай синхрончлоход алдаа гарлаа.");
      const latestChanges = readPendingFavoriteChanges();
      if (pendingChanges.every((change, index) =>
        JSON.stringify(change) === JSON.stringify(latestChanges[index]))) {
        const remaining = latestChanges.slice(pendingChanges.length);
        if (remaining.length) localStorage.setItem(pendingFavoriteChangesKey, JSON.stringify(remaining));
        else localStorage.removeItem(pendingFavoriteChangesKey);
      }
      const notice = document.querySelector("[data-favorite-sync-status]");
      if (notice) notice.hidden = true;
    } catch (error) {
      const notice = document.querySelector("[data-favorite-sync-status]");
      if (notice) {
        notice.textContent = error instanceof TypeError
          ? "Сервертэй холбогдож чадсангүй. Таалагдсан зарууд энэ төхөөрөмжид хадгалагдсан."
          : error.message;
        notice.hidden = false;
      }
      console.error("Favorite synchronization failed:", error);
    }
  };
  favoriteSyncQueue = favoriteSyncQueue.then(synchronize, synchronize);
}

updateFavoriteCounts(readFavorites().length);
window.addEventListener("pageshow", () => updateFavoriteCounts(readFavorites().length));
window.addEventListener("storage", event => {
  if (event.key === favoritesKey || event.key === null) updateFavoriteCounts(readFavorites().length);
});
window.addEventListener("storage", event => {
  if (event.key === favoritesKey) {
    scheduleFavoriteSync();
  } else if (event.key === null) {
    scheduleFavoriteSync();
  }
});
scheduleFavoriteSync();

const petDeck = document.querySelector(".pet-deck");
if (petDeck) {
  const cards = Array.from(petDeck.querySelectorAll("[data-pet-id]"));
  const controls = petDeck.querySelector(".pet-deck-controls");
  const progress = petDeck.querySelector(".pet-deck-progress");
  const status = petDeck.querySelector("[data-deck-status]");
  const motionToggle = petDeck.querySelector("[data-deck-motion]");
  const undoButton = controls.querySelector("[data-deck-undo]");
  const skipButton = controls.querySelector("[data-deck-next]");
  const saveButton = controls.querySelector("[data-deck-save]");
  const restartButton = controls.querySelector("[data-deck-restart]");
  const finishedMessage = petDeck.querySelector("[data-deck-finished]");
  const motionKey = "pet-adoption.deck-motion";
  let index = 0;
  let moving = false;
  let finished = false;
  let gesture;
  let lastAction = null;
  let motionOverride = null;

  try {
    motionOverride = localStorage.getItem(motionKey);
  } catch {
    // Fall back to the device preference.
  }
  function updateMotionToggle() {
    motionToggle.checked = motionOverride === null ? !motionPreference.matches : motionOverride === "on";
  }
  motionToggle.addEventListener("change", () => {
    motionOverride = motionToggle.checked ? "on" : "off";
    try {
      localStorage.setItem(motionKey, motionOverride);
    } catch {
      // Keep the selected setting for the current visit.
    }
  });
  motionPreference.addEventListener("change", updateMotionToggle);
  updateMotionToggle();

  function showCards() {
    const nextIndex = index + 1;
    cards.forEach((card, position) => {
      const current = !finished && position === index;
      const next = !finished && !current && position === nextIndex;
      card.hidden = !current && !next;
      card.classList.toggle("is-current", current);
      card.classList.toggle("is-next", next);
      card.inert = !current;
      if (current) card.removeAttribute("aria-hidden");
      else card.setAttribute("aria-hidden", "true");
    });
    finishedMessage.hidden = !finished;
    restartButton.hidden = !finished;
    skipButton.disabled = finished;
    saveButton.disabled = finished;
  }

  async function advance(direction) {
    if (moving || gesture || finished) return;
    moving = true;
    const previousIndex = index;
    const card = cards[index];
    let message = "";
    let addedFavorite = false;
    if (direction === "right") {
      const pet = { id: card.dataset.petId, title: card.querySelector("h3").textContent };
      const saved = readFavorites();
      if (!saved.some(entry => entry.id === pet.id)) {
        const persisted = writeFavorites([pet, ...saved]);
        if (persisted) {
          addedFavorite = true;
          queueFavoriteChange(pet.id, pet);
        }
        message = persisted ? "Таалагдсан амьтдад нэмлээ. " : "Хөтөч энэ зарыг хадгалж чадсангүй. ";
      } else {
        message = "Зар аль хэдийн хадгалагдсан байна. ";
      }
    }
    const sign = direction === "right" ? 1 : -1;
    const nextIndex = index + 1;
    const next = cards[nextIndex];
    if (motionToggle.checked && next) {
      card.dataset.direction = direction;
      const exit = card.animate([
        { transform: card.style.transform || "none", opacity: 1 },
        { transform: "translate(" + sign * 127 + "%, 16px) rotate(" + sign * 19 + "deg)", opacity: 0 },
      ], { duration: 350, easing: "cubic-bezier(.25,.65,.35,1)", fill: "forwards" });
      const rise = next.animate([
        { transform: getComputedStyle(next).transform },
        { transform: "none" },
      ], { duration: 350, easing: "cubic-bezier(.2,.8,.2,1)", fill: "forwards" });
      await Promise.allSettled([exit.finished, rise.finished]);
      index = nextIndex;
      showCards();
      exit.cancel();
      rise.cancel();
    } else if (motionToggle.checked) {
      const exit = card.animate([
        { transform: card.style.transform || "none", opacity: 1 },
        { transform: "translate(" + sign * 127 + "%, 16px) rotate(" + sign * 19 + "deg)", opacity: 0 },
      ], { duration: 350, easing: "cubic-bezier(.25,.65,.35,1)", fill: "forwards" });
      await Promise.allSettled([exit.finished]);
      finished = true;
      showCards();
      exit.cancel();
    } else {
      index = nextIndex;
      finished = !next;
      showCards();
    }
    card.style.transform = "";
    delete card.dataset.direction;
    lastAction = { index: previousIndex, addedFavorite };
    undoButton.disabled = false;
    progress.textContent = (index + 1) + " / " + cards.length;
    progress.textContent = (finished ? cards.length : index + 1) + " / " + cards.length;
    status.textContent = finished
      ? "Бүх амьтантай танилцлаа. " + cards.length + " зар үзлээ."
      : message + next.querySelector("h3").textContent + ". " + progress.textContent;
    moving = false;
  }

  async function undo() {
    if (moving || gesture || !lastAction) return;
    moving = true;
    const action = lastAction;
    lastAction = null;
    const card = cards[action.index];
    if (action.addedFavorite) {
      const pets = readFavorites().filter(pet => pet.id !== card.dataset.petId);
      if (writeFavorites(pets)) queueFavoriteChange(card.dataset.petId);
    }
    finished = false;
    index = action.index;
    showCards();
    if (motionToggle.checked) {
      const incoming = card.animate([
        { transform: "translateX(-34px) rotate(-6deg)", opacity: .7 },
        { transform: "none", opacity: 1 },
      ], { duration: 320, easing: "cubic-bezier(.2,.8,.2,1)" });
      await Promise.allSettled([incoming.finished]);
    }
    undoButton.disabled = true;
    progress.textContent = (index + 1) + " / " + cards.length;
    status.textContent = "Сүүлд хийсэн үйлдлийг буцаалаа. " + card.querySelector("h3").textContent;
    moving = false;
  }

  function restart() {
    if (moving || gesture) return;
    finished = false;
    index = 0;
    lastAction = null;
    undoButton.disabled = true;
    progress.textContent = "1 / " + cards.length;
    status.textContent = "Танилцах хэсгийг дахин эхлүүллээ.";
    showCards();
  }

  for (const card of cards) {
    card.addEventListener("dragstart", event => event.preventDefault());
    card.addEventListener("pointerdown", event => {
      if (moving || gesture || !event.isPrimary || event.button !== 0
          || event.target.closest("a, button")) return;
      for (const animation of card.getAnimations()) animation.cancel();
      const width = card.clientWidth;
      gesture = {
        id: event.pointerId, x: event.clientX, y: event.clientY, start: event.timeStamp,
        width, threshold: Math.max(38, Math.min(78, width * 0.19)),
      };
      card.setPointerCapture(event.pointerId);
    });
    card.addEventListener("pointermove", event => {
      if (event.pointerId !== gesture?.id) return;
      const dx = event.clientX - gesture.x;
      const dy = event.clientY - gesture.y;
      if (Math.abs(dx) > 6 && Math.abs(dx) > Math.abs(dy)) card.dataset.dragging = "";
      if (motionToggle.checked && "dragging" in card.dataset) {
        const shift = Math.max(-gesture.width, Math.min(gesture.width, dx));
        const rotation = Math.max(-18, Math.min(18, shift / 12));
        card.style.transform = "translateX(" + shift + "px) rotate(" + rotation + "deg)";
      }
      if (Math.abs(dx) >= gesture.threshold && Math.abs(dx) > Math.abs(dy)) {
        card.dataset.direction = dx > 0 ? "right" : "left";
      } else {
        delete card.dataset.direction;
      }
    });
    const finishGesture = event => {
      if (event.pointerId !== gesture?.id) return;
      const dx = event.clientX - gesture.x;
      const dy = event.clientY - gesture.y;
      const fastSwipe = event.timeStamp - gesture.start < 200 && Math.abs(dx) >= 28;
      const threshold = gesture.threshold;
      gesture = undefined;
      delete card.dataset.dragging;
      if (event.type === "pointerup" && Math.abs(dx) > Math.abs(dy)
          && (Math.abs(dx) >= threshold || fastSwipe)) {
        advance(dx > 0 ? "right" : "left");
      } else {
        const displaced = card.style.transform;
        card.style.transform = "";
        delete card.dataset.direction;
        if (displaced && motionToggle.checked) {
          card.animate([{ transform: displaced }, { transform: "none" }], {
            duration: 180, easing: "ease-out",
          });
        }
      }
    };
    card.addEventListener("pointerup", finishGesture);
    card.addEventListener("pointercancel", finishGesture);
    card.addEventListener("lostpointercapture", finishGesture);
  }

  undoButton.addEventListener("click", undo);
  skipButton.addEventListener("click", () => advance("left"));
  saveButton.addEventListener("click", () => advance("right"));
  restartButton.addEventListener("click", restart);
  petDeck.addEventListener("keydown", event => {
    if (event.target.closest("a, button, input")) return;
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      advance("left");
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      advance("right");
    } else if (event.key.toLowerCase() === "z") {
      event.preventDefault();
      undo();
    }
  });
  showCards();
  controls.hidden = false;
  motionToggle.closest("label").hidden = false;
  petDeck.querySelector(".pet-deck-instructions").hidden = false;
  petDeck.dataset.ready = "";
}
