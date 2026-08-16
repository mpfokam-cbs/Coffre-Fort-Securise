/**
 * Application front-end du Coffre-Fort Numérique Sécurisé — version avancée
 * (catégories, favoris, corbeille, générateur de mots de passe, rappels).
 * Vanilla JS, aucune dépendance de build.
 */
(() => {
  "use strict";

  // ------------------------------------------------------------------
  // State
  // ------------------------------------------------------------------
  const state = {
    user: null,
    view: "vault", // vault | favorites | shared | trash | logs
    secrets: [],
    shared: [],
    trash: [],
    logs: [],
    categories: [],
    stats: { total: 0, favorites: 0, weak: 0, expiring_soon: 0, trashed: 0 },
    activeCategoryId: null,
    activeType: "",
    activeStatFilter: "all", // all | favorite | weak | expiring
    search: "",
  };

  const CATEGORY_COLORS = ["#028090", "#00A896", "#02C39A", "#C9A227", "#D64545", "#6C5CE7", "#0B84A5", "#B96B1E"];
  const CATEGORY_ICONS = ["🗂", "📡", "🖥", "🔐", "💼", "🏠", "🎓", "💳", "☁️", "🛠", "📚", "❤️"];
  const TYPE_ICONS = { password: "🔑", note: "📝", api_key: "🔐", card: "💳", other: "📦" };

  // ------------------------------------------------------------------
  // DOM helpers
  // ------------------------------------------------------------------
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const el = (tag, attrs = {}, children = []) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") node.className = v;
      else if (k === "html") node.innerHTML = v;
      else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v);
    }
    for (const child of [].concat(children)) {
      if (child) node.append(child instanceof Node ? child : document.createTextNode(child));
    }
    return node;
  };

  function formatDate(iso) {
    try {
      const d = new Date(iso);
      return d.toLocaleString("fr-FR", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
    } catch { return iso; }
  }
  function formatDateShort(iso) {
    try {
      return new Date(iso).toLocaleDateString("fr-FR", { day: "2-digit", month: "short", year: "numeric" });
    } catch { return iso; }
  }
  function initials(email) { return (email || "?").trim().charAt(0).toUpperCase(); }
  function isExpiring(secret) {
    return !!secret.expires_at && new Date(secret.expires_at).getTime() <= Date.now();
  }
  function categoryById(id) { return state.categories.find((c) => c.id === id) || null; }

  // ------------------------------------------------------------------
  // Toasts
  // ------------------------------------------------------------------
  function toast(message, type = "info") {
    const host = $("#toastHost");
    const node = el("div", { class: `toast ${type}` }, message);
    host.appendChild(node);
    setTimeout(() => {
      node.style.opacity = "0"; node.style.transform = "translateX(20px)"; node.style.transition = "all .2s ease";
      setTimeout(() => node.remove(), 200);
    }, 3200);
  }
  function friendlyError(err) {
    if (err.status === 429) return "Trop de tentatives — patientez un instant avant de réessayer.";
    if (err.status === 401 && state.user) return "Session expirée — veuillez vous reconnecter.";
    return err.message || "Une erreur est survenue.";
  }

  // ------------------------------------------------------------------
  // Modals
  // ------------------------------------------------------------------
  function openModal(id) { $(`#${id}`).classList.remove("hidden"); }
  function closeModal(id) {
    $(`#${id}`).classList.add("hidden");
    const form = $(`#${id} form`);
    if (form) { form.reset(); setError(form.id, ""); }
  }
  $$("[data-close]").forEach((btn) => btn.addEventListener("click", () => closeModal(btn.dataset.close)));
  $$(".modal-overlay").forEach((overlay) =>
    overlay.addEventListener("click", (e) => { if (e.target === overlay) closeModal(overlay.id); })
  );
  function setError(formId, message) {
    const p = $(`[data-error-for="${formId}"]`);
    if (p) p.textContent = message || "";
  }

  // ------------------------------------------------------------------
  // Auth screen
  // ------------------------------------------------------------------
  $("#apiBaseLabel").textContent = API_BASE_URL;

  $$(".auth-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      $$(".auth-tab").forEach((t) => t.classList.remove("is-active"));
      $$(".auth-form").forEach((f) => f.classList.remove("is-active"));
      tab.classList.add("is-active");
      $(`#${tab.dataset.tab}Form`).classList.add("is-active");
    });
  });

  $$(".pw-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      const field = btn.closest(".pw-wrap").querySelector("input");
      if (field.type === "password") { field.type = "text"; btn.textContent = "🙈"; }
      else { field.type = "password"; btn.textContent = "👁"; }
    });
  });

  $("#loginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    setError("loginForm", "");
    const fd = new FormData(e.target);
    const submitBtn = e.target.querySelector("button[type=submit]");
    submitBtn.disabled = true;
    try {
      const user = await Api.login(fd.get("email"), fd.get("password"));
      await onAuthenticated(user);
    } catch (err) {
      setError("loginForm", friendlyError(err));
    } finally { submitBtn.disabled = false; }
  });

  $("#registerForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    setError("registerForm", "");
    const fd = new FormData(e.target);
    const fullName = fd.get("full_name").trim();
    const password = fd.get("password");
    const confirmPassword = fd.get("confirm_password");

    if (!fullName) { setError("registerForm", "Le nom et prénom sont requis."); return; }
    if (password !== confirmPassword) { setError("registerForm", "Les mots de passe ne correspondent pas."); return; }

    const submitBtn = e.target.querySelector("button[type=submit]");
    submitBtn.disabled = true;
    try {
      await Api.register(fd.get("email"), password, fullName, confirmPassword);
      const user = await Api.login(fd.get("email"), password);
      toast("Compte créé avec succès.", "success");
      await onAuthenticated(user);
    } catch (err) {
      setError("registerForm", friendlyError(err));
    } finally { submitBtn.disabled = false; }
  });

  async function onAuthenticated(user) {
    state.user = user;
    $("#authView").classList.add("hidden");
    $("#appView").classList.remove("hidden");
    $("#userEmail").textContent = user.full_name || user.email;
    $("#userAvatar").textContent = initials(user.full_name || user.email);
    await loadCategories();
    await switchView("vault");
  }

  // ------------------------------------------------------------------
  // User menu / logout / change password
  // ------------------------------------------------------------------
  $("#userMenuBtn").addEventListener("click", (e) => { e.stopPropagation(); $("#userMenu").classList.toggle("hidden"); });
  document.addEventListener("click", () => $("#userMenu").classList.add("hidden"));

  $("#logoutBtn").addEventListener("click", async () => {
    try { await Api.logout(); } catch { /* déconnexion côté client de toute façon */ }
    Object.assign(state, {
      user: null, secrets: [], shared: [], trash: [], logs: [], categories: [],
      activeCategoryId: null, activeType: "", activeStatFilter: "all",
    });
    $("#appView").classList.add("hidden");
    $("#authView").classList.remove("hidden");
    toast("Déconnecté.", "info");
  });

  $("#changePwBtn").addEventListener("click", () => { $("#userMenu").classList.add("hidden"); openModal("pwModal"); });

  $("#pwForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    setError("pwForm", "");
    const fd = new FormData(e.target);
    try {
      await Api.changePassword(fd.get("old_password"), fd.get("new_password"));
      toast("Mot de passe mis à jour.", "success");
      closeModal("pwModal");
    } catch (err) { setError("pwForm", friendlyError(err)); }
  });

  // ------------------------------------------------------------------
  // Navigation (vues principales)
  // ------------------------------------------------------------------
  const viewMeta = {
    vault: { title: "Mon coffre-fort", subtitle: "Vos secrets, chiffrés au repos.", emptyTitle: "Aucun secret pour l'instant", emptyText: "Créez votre premier secret — il sera chiffré avant même de toucher la base de données." },
    favorites: { title: "Favoris", subtitle: "Vos secrets marqués comme importants.", emptyTitle: "Aucun favori", emptyText: "Cliquez sur l'étoile d'un secret pour le retrouver ici rapidement." },
    shared: { title: "Partagés avec moi", subtitle: "Secrets que d'autres utilisateurs vous ont confiés.", emptyTitle: "Rien de partagé pour l'instant", emptyText: "Les secrets que quelqu'un partage avec vous apparaîtront ici." },
    trash: { title: "Corbeille", subtitle: "Secrets supprimés — récupérables ou à purger définitivement.", emptyTitle: "La corbeille est vide", emptyText: "Les secrets supprimés apparaissent ici avant leur suppression définitive." },
    logs: { title: "Journal d'activité", subtitle: "Historique de vos actions — visible par vous seul.", emptyTitle: "Aucune activité enregistrée", emptyText: "Chaque connexion et chaque accès à un secret sera journalisé ici." },
  };

  $$(".nav-item").forEach((btn) => btn.addEventListener("click", () => {
    state.activeCategoryId = null;
    state.activeType = "";
    state.activeStatFilter = "all";
    switchView(btn.dataset.view);
  }));

  async function switchView(view) {
    state.view = view;
    $$(".nav-item").forEach((b) => b.classList.toggle("is-active", b.dataset.view === view));
    $("#viewTitle").textContent = viewMeta[view].title;
    $("#viewSubtitle").textContent = viewMeta[view].subtitle;

    $("#vaultView").classList.toggle("hidden", view !== "vault" && view !== "favorites");
    $("#sharedView").classList.toggle("hidden", view !== "shared");
    $("#trashView").classList.toggle("hidden", view !== "trash");
    $("#logsView").classList.toggle("hidden", view !== "logs");
    $("#newSecretBtn").classList.toggle("hidden", view === "trash" || view === "logs" || view === "shared");
    $("#statsBar").classList.toggle("hidden", view === "logs" || view === "trash");
    $("#typeFilterBar").classList.toggle("hidden", view === "logs" || view === "trash");
    $("#searchInput").value = "";
    state.search = "";
    renderCategorySidebar();
    renderTypeChips();

    await loadCurrentView();
  }

  async function loadCurrentView() {
    setLoading(true);
    try {
      if (state.view === "vault" || state.view === "favorites") {
        await refreshStats();
        state.secrets = await Api.listSecrets({
          categoryId: state.activeCategoryId,
          type: state.activeType,
          favorite: state.view === "favorites",
        });
        renderCards($("#vaultView"), applyStatFilter(state.secrets), { shared: false });
      } else if (state.view === "shared") {
        state.shared = await Api.sharedWithMe();
        renderCards($("#sharedView"), state.shared, { shared: true });
      } else if (state.view === "trash") {
        state.trash = await Api.listTrash();
        renderTrash(state.trash);
      } else if (state.view === "logs") {
        state.logs = await Api.getLogs(150);
        renderLogs(state.logs);
      }
    } catch (err) {
      toast(friendlyError(err), "error");
    } finally { setLoading(false); }
  }

  function applyStatFilter(list) {
    if (state.view !== "vault") return list;
    if (state.activeStatFilter === "weak") return list.filter((s) => s.is_weak);
    if (state.activeStatFilter === "expiring") return list.filter((s) => isExpiring(s));
    return list;
  }

  function setLoading(isLoading) {
    $("#loadingState").classList.toggle("hidden", !isLoading);
    if (isLoading) $("#emptyState").classList.add("hidden");
  }

  async function refreshStats() {
    try {
      state.stats = await Api.getStats();
      $("#statTotal").textContent = state.stats.total;
      $("#statFavorites").textContent = state.stats.favorites;
      $("#statWeak").textContent = state.stats.weak;
      $("#statExpiring").textContent = state.stats.expiring_soon;
      $$(".stat-pill").forEach((p) => p.classList.toggle("is-active", p.dataset.filter === state.activeStatFilter && state.view === "vault"));
    } catch { /* non bloquant */ }
  }

  $$(".stat-pill").forEach((pill) => pill.addEventListener("click", () => {
    const filter = pill.dataset.filter;
    state.activeCategoryId = null;
    state.activeType = "";
    if (filter === "favorite") {
      state.activeStatFilter = "all";
      switchView("favorites");
      return;
    }
    state.activeStatFilter = filter;
    if (state.view !== "vault") { switchView("vault"); return; }
    renderCategorySidebar();
    loadCurrentView();
  }));

  // ------------------------------------------------------------------
  // Filtre par type (chips)
  // ------------------------------------------------------------------
  function renderTypeChips() {
    $$(".type-chip").forEach((chip) => chip.classList.toggle("is-active", chip.dataset.type === state.activeType));
  }
  $$(".type-chip").forEach((chip) => chip.addEventListener("click", () => {
    state.activeType = chip.dataset.type;
    renderTypeChips();
    loadCurrentView();
  }));

  // ------------------------------------------------------------------
  // Catégories (sidebar)
  // ------------------------------------------------------------------
  async function loadCategories() {
    try {
      state.categories = await Api.listCategories();
      renderCategorySidebar();
      renderCategorySelect();
    } catch { /* non bloquant */ }
  }

  function renderCategorySidebar() {
    const container = $("#categoryList");
    container.innerHTML = "";
    if (state.categories.length === 0) {
      container.appendChild(el("div", { class: "category-empty" }, "Aucune catégorie"));
      return;
    }
    state.categories.forEach((cat) => {
      const isActive = state.view === "vault" && state.activeCategoryId === cat.id;
      const item = el("button", { class: `category-item${isActive ? " is-active" : ""}` }, [
        el("span", { class: "category-dot", style: `background:${cat.color}` }),
        el("span", {}, cat.icon),
        el("span", { class: "category-item-name" }, cat.name),
        el("span", {
          class: "category-item-del", title: "Supprimer la catégorie",
          onclick: (e) => { e.stopPropagation(); deleteCategory(cat); },
        }, "✕"),
      ]);
      item.addEventListener("click", () => {
        state.activeCategoryId = cat.id;
        state.activeStatFilter = "all";
        if (state.view !== "vault") { switchView("vault"); return; }
        renderCategorySidebar();
        loadCurrentView();
      });
      container.appendChild(item);
    });
  }

  function renderCategorySelect() {
    const select = $("#categorySelect");
    const current = select.value;
    select.innerHTML = '<option value="">Aucune</option>';
    state.categories.forEach((cat) => {
      select.appendChild(el("option", { value: cat.id }, `${cat.icon} ${cat.name}`));
    });
    select.value = current;
  }

  async function deleteCategory(cat) {
    if (!confirm(`Supprimer la catégorie « ${cat.name} » ? Les secrets qu'elle contient ne seront pas supprimés.`)) return;
    try {
      await Api.deleteCategory(cat.id);
      if (state.activeCategoryId === cat.id) state.activeCategoryId = null;
      await loadCategories();
      toast("Catégorie supprimée.", "success");
      if (state.view === "vault") loadCurrentView();
    } catch (err) { toast(friendlyError(err), "error"); }
  }

  $("#addCategoryBtn").addEventListener("click", () => openCategoryModal());

  function openCategoryModal() {
    const form = $("#categoryForm");
    form.reset();
    setError("categoryForm", "");
    buildPicker($("#iconPicker"), CATEGORY_ICONS, "🗂", (val) => { form.elements.icon.value = val; });
    buildColorPicker($("#colorPicker"), CATEGORY_COLORS, "#028090", (val) => { form.elements.color.value = val; });
    form.elements.icon.value = "🗂";
    form.elements.color.value = "#028090";
    openModal("categoryModal");
    form.elements.name.focus();
  }

  function buildPicker(container, options, defaultVal, onPick) {
    container.innerHTML = "";
    options.forEach((opt) => {
      const btn = el("button", { type: "button", class: `icon-swatch${opt === defaultVal ? " is-active" : ""}` }, opt);
      btn.addEventListener("click", () => {
        $$(".icon-swatch", container).forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        onPick(opt);
      });
      container.appendChild(btn);
    });
  }
  function buildColorPicker(container, options, defaultVal, onPick) {
    container.innerHTML = "";
    options.forEach((opt) => {
      const btn = el("button", { type: "button", class: `color-swatch${opt === defaultVal ? " is-active" : ""}`, style: `background:${opt}` });
      btn.addEventListener("click", () => {
        $$(".color-swatch", container).forEach((b) => b.classList.remove("is-active"));
        btn.classList.add("is-active");
        onPick(opt);
      });
      container.appendChild(btn);
    });
  }

  $("#categoryForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    setError("categoryForm", "");
    const fd = new FormData(e.target);
    const submitBtn = e.target.querySelector("button[type=submit]");
    submitBtn.disabled = true;
    try {
      await Api.createCategory(fd.get("name").trim(), fd.get("color"), fd.get("icon"));
      toast("Catégorie créée.", "success");
      closeModal("categoryModal");
      await loadCategories();
    } catch (err) {
      setError("categoryForm", friendlyError(err));
    } finally { submitBtn.disabled = false; }
  });

  // ------------------------------------------------------------------
  // Search (client-side filter)
  // ------------------------------------------------------------------
  let searchDebounce;
  $("#searchInput").addEventListener("input", (e) => {
    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(() => {
      state.search = e.target.value.trim().toLowerCase();
      if (state.view === "vault" || state.view === "favorites") renderCards($("#vaultView"), applyStatFilter(state.secrets), { shared: false });
      if (state.view === "shared") renderCards($("#sharedView"), state.shared, { shared: true });
    }, 120);
  });

  // ------------------------------------------------------------------
  // Rendering: secret cards
  // ------------------------------------------------------------------
  function renderCards(container, list, { shared }) {
    let filtered = state.search ? list.filter((s) => s.title.toLowerCase().includes(state.search)) : list;
    if (shared && state.activeType) filtered = filtered.filter((s) => s.secret_type === state.activeType);

    container.innerHTML = "";
    const showEmpty = filtered.length === 0;
    $("#emptyState").classList.toggle("hidden", !showEmpty);
    if (showEmpty) {
      $("#emptyTitle").textContent = viewMeta[state.view].emptyTitle;
      $("#emptyText").textContent = state.search ? "Aucun résultat pour cette recherche." : viewMeta[state.view].emptyText;
      return;
    }
    filtered.forEach((secret) => container.appendChild(buildSecretCard(secret, { shared })));
  }

  function buildSecretCard(secret, { shared }) {
    const card = el("div", { class: `secret-card${shared ? " is-shared" : ""}` });

    const head = el("div", { class: "secret-card-head" });
    const titleRow = el("div", { class: "secret-card-title-row" }, [
      el("span", { class: `type-badge type-${secret.secret_type || "other"}` }, TYPE_ICONS[secret.secret_type] || "📦"),
      el("div", {}, [
        el("div", { class: "secret-card-title" }, secret.title),
        el("div", { class: "secret-card-meta" }, `Mis à jour ${formatDate(secret.updated_at)}`),
      ]),
    ]);
    if (shared) {
      const metaWrap = titleRow.querySelector("div:last-child");
      metaWrap.appendChild(el("div", { class: "secret-card-owner" }, `partagé par ${secret.owner_full_name || secret.owner_email || "utilisateur #" + secret.owner_id.slice(0, 8)}`));
    }
    head.appendChild(titleRow);

    if (!shared) {
      const rightWrap = el("div", { style: "display:flex; align-items:center; gap:2px;" }, [
        el("button", {
          class: `fav-btn${secret.is_favorite ? " is-fav" : ""}`, title: "Favori",
          onclick: async () => { try { await Api.toggleFavorite(secret.id); await loadCurrentView(); await refreshStats(); } catch (err) { toast(friendlyError(err), "error"); } },
        }, secret.is_favorite ? "★" : "☆"),
        buildCardMenu(secret),
      ]);
      head.appendChild(rightWrap);
    }
    card.appendChild(head);

    // Badges (catégorie / faible / à renouveler)
    const badges = [];
    if (!shared && secret.category_id) {
      const cat = categoryById(secret.category_id);
      if (cat) badges.push(el("span", { class: "badge badge-category" }, [
        el("span", { class: "category-dot", style: `background:${cat.color}` }), " " + cat.icon + " " + cat.name,
      ]));
    }
    if (secret.is_weak) badges.push(el("span", { class: "badge badge-weak" }, "⚠ Mot de passe faible"));
    if (isExpiring(secret)) badges.push(el("span", { class: "badge badge-expiring" }, "⏰ À renouveler"));
    if (badges.length) card.appendChild(el("div", { class: "badge-row" }, badges));

    card.appendChild(buildRevealZone(secret));
    return card;
  }

  function buildCardMenu(secret) {
    const wrap = el("div", { class: "card-menu-wrap" });
    const btn = el("button", { class: "icon-btn", "aria-label": "Options" }, "⋮");
    const menu = el("div", { class: "card-menu hidden" });

    menu.appendChild(el("button", { onclick: () => { menu.classList.add("hidden"); openShareModal(secret); } }, "🔗  Partager"));
    menu.appendChild(el("button", { onclick: () => { menu.classList.add("hidden"); openEditModal(secret); } }, "✏️  Modifier"));
    menu.appendChild(el("button", { class: "danger", onclick: () => { menu.classList.add("hidden"); openTrashConfirm(secret); } }, "🗑  Supprimer"));

    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      $$(".card-menu").forEach((m) => { if (m !== menu) m.classList.add("hidden"); });
      menu.classList.toggle("hidden");
    });
    document.addEventListener("click", () => menu.classList.add("hidden"));

    wrap.append(btn, menu);
    return wrap;
  }

  function buildRevealZone(secret) {
    const zone = el("div", { class: "reveal-zone" });
    const renderMasked = () => {
      zone.innerHTML = "";
      zone.appendChild(el("div", { class: "reveal-masked" }, [
        el("span", { class: "mask-dots" }, "••••••••••••"),
        el("button", { class: "reveal-btn", onclick: () => revealSecret(secret, zone) }, [el("span", {}, "Déchiffrer")]),
      ]));
    };
    renderMasked();
    zone._renderMasked = renderMasked;
    return zone;
  }

  async function revealSecret(secret, zone) {
    zone.innerHTML = `<div class="reveal-masked"><span class="mask-dots">Déchiffrement…</span></div>`;
    try {
      const full = await Api.getSecret(secret.id);
      zone.innerHTML = "";
      const contentWrap = el("div", { class: "reveal-content" }, [
        el("pre", {}, full.content),
        el("div", { class: "reveal-scan" }),
        el("button", { class: "hide-btn", title: "Masquer", onclick: () => zone._renderMasked() }, "masquer"),
      ]);
      zone.appendChild(contentWrap);
      contentWrap.querySelector("pre").addEventListener("click", async () => {
        try { await navigator.clipboard.writeText(full.content); toast("Copié dans le presse-papiers.", "success"); } catch { /* clipboard indisponible */ }
      });
      setTimeout(() => { const s = zone.querySelector(".reveal-scan"); if (s) s.remove(); }, 600);
    } catch (err) {
      toast(friendlyError(err), "error");
      zone._renderMasked();
    }
  }

  // ------------------------------------------------------------------
  // Trash rendering
  // ------------------------------------------------------------------
  function renderTrash(list) {
    const container = $("#trashView");
    container.innerHTML = "";
    const showEmpty = list.length === 0;
    $("#emptyState").classList.toggle("hidden", !showEmpty);
    if (showEmpty) {
      $("#emptyTitle").textContent = viewMeta.trash.emptyTitle;
      $("#emptyText").textContent = viewMeta.trash.emptyText;
      return;
    }
    list.forEach((secret) => {
      const card = el("div", { class: "secret-card is-trashed" }, [
        el("div", { class: "secret-card-head" }, [
          el("div", { class: "secret-card-title-row" }, [
            el("span", { class: `type-badge type-${secret.secret_type || "other"}` }, TYPE_ICONS[secret.secret_type] || "📦"),
            el("div", {}, [
              el("div", { class: "secret-card-title" }, secret.title),
              el("div", { class: "secret-card-meta" }, `Supprimé le ${formatDateShort(secret.deleted_at)}`),
            ]),
          ]),
        ]),
        el("div", { class: "trash-actions" }, [
          el("button", { class: "btn btn-ghost", onclick: async () => {
            try { await Api.restoreSecret(secret.id); toast("Secret restauré.", "success"); await loadCurrentView(); }
            catch (err) { toast(friendlyError(err), "error"); }
          } }, "↩ Restaurer"),
          el("button", { class: "btn btn-danger", onclick: () => openPurgeConfirm(secret) }, "Supprimer définitivement"),
        ]),
      ]);
      container.appendChild(card);
    });
  }

  // ------------------------------------------------------------------
  // Create / Edit secret
  // ------------------------------------------------------------------
  $("#newSecretBtn").addEventListener("click", () => openCreateModal());

  function updatePasswordUI() {
    const type = $("#secretTypeSelect").value;
    const isPassword = type === "password";
    $("#generatePwBtn").classList.toggle("hidden", !isPassword);
    $("#strengthMeter").classList.toggle("hidden", !isPassword);
    if (isPassword) updateStrengthMeter($("#secretForm").elements.content.value);
  }
  $("#secretTypeSelect").addEventListener("change", updatePasswordUI);
  $("#secretForm").elements.content.addEventListener("input", (e) => {
    if ($("#secretTypeSelect").value === "password") updateStrengthMeter(e.target.value);
  });

  function scorePassword(pw) {
    if (!pw) return 0;
    let score = 0;
    if (pw.length >= 8) score++;
    if (pw.length >= 12) score++;
    if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) score++;
    if (/[0-9]/.test(pw)) score++;
    if (/[^a-zA-Z0-9]/.test(pw)) score++;
    return Math.min(score, 4);
  }
  function updateStrengthMeter(pw) {
    const score = scorePassword(pw);
    const levels = [
      { pct: "15%", color: "var(--danger)", label: "Très faible" },
      { pct: "35%", color: "var(--danger)", label: "Faible" },
      { pct: "60%", color: "var(--gold)", label: "Correct" },
      { pct: "85%", color: "var(--seafoam)", label: "Fort" },
      { pct: "100%", color: "var(--mint)", label: "Excellent" },
    ];
    const lvl = levels[score];
    const fill = $("#strengthFill");
    fill.style.width = lvl.pct;
    fill.style.background = lvl.color;
    $("#strengthLabel").textContent = pw ? lvl.label : "";
  }

  function generateStrongPassword(length = 18) {
    const sets = {
      lower: "abcdefghijkmnpqrstuvwxyz",
      upper: "ABCDEFGHJKLMNPQRSTUVWXYZ",
      digits: "23456789",
      symbols: "!@#$%^&*-_=+?",
    };
    const all = sets.lower + sets.upper + sets.digits + sets.symbols;
    const randomInt = (max) => {
      const arr = new Uint32Array(1);
      crypto.getRandomValues(arr);
      return arr[0] % max;
    };
    let pw = [sets.lower, sets.upper, sets.digits, sets.symbols].map((s) => s[randomInt(s.length)]).join("");
    for (let i = pw.length; i < length; i++) pw += all[randomInt(all.length)];
    return pw.split("").sort(() => randomInt(3) - 1).join("");
  }

  $("#generatePwBtn").addEventListener("click", () => {
    const pw = generateStrongPassword();
    const textarea = $("#secretForm").elements.content;
    textarea.value = pw;
    updateStrengthMeter(pw);
    toast("Mot de passe généré.", "success");
  });

  function openCreateModal() {
    $("#secretModalTitle").textContent = "Nouveau secret";
    const form = $("#secretForm");
    form.reset();
    form.elements.id.value = "";
    form.elements.content.required = true;
    form.elements.content.placeholder = "Ce texte sera chiffré avant stockage.";
    form.elements.secret_type.value = "password";
    form.elements.category_id.value = state.activeCategoryId || "";
    renderCategorySelect();
    form.elements.category_id.value = state.activeCategoryId || "";
    setError("secretForm", "");
    updatePasswordUI();
    openModal("secretModal");
    form.elements.title.focus();
  }

  function openEditModal(secret) {
    $("#secretModalTitle").textContent = "Modifier le secret";
    const form = $("#secretForm");
    form.reset();
    form.elements.id.value = secret.id;
    form.elements.title.value = secret.title;
    form.elements.secret_type.value = secret.secret_type || "other";
    renderCategorySelect();
    form.elements.category_id.value = secret.category_id || "";
    form.elements.expires_at.value = secret.expires_at ? secret.expires_at.slice(0, 10) : "";
    form.elements.content.value = "";
    form.elements.content.placeholder = "Laisser vide pour conserver le contenu actuel";
    form.elements.content.required = false;
    setError("secretForm", "");
    updatePasswordUI();
    openModal("secretModal");
  }

  $("#secretForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    setError("secretForm", "");
    const fd = new FormData(e.target);
    const id = fd.get("id");
    const submitBtn = e.target.querySelector("button[type=submit]");
    submitBtn.disabled = true;

    const expiresRaw = fd.get("expires_at");
    try {
      if (id) {
        const patch = {
          title: fd.get("title").trim(),
          secret_type: fd.get("secret_type"),
          category_id: fd.get("category_id") || null,
          expires_at: expiresRaw ? `${expiresRaw}T00:00:00` : null,
        };
        const content = fd.get("content");
        if (content) patch.content = content;
        await Api.updateSecret(id, patch);
        toast("Secret modifié.", "success");
      } else {
        await Api.createSecret({
          title: fd.get("title").trim(),
          content: fd.get("content"),
          secret_type: fd.get("secret_type"),
          category_id: fd.get("category_id") || null,
          expires_at: expiresRaw ? `${expiresRaw}T00:00:00` : null,
        });
        toast("Secret créé et chiffré.", "success");
      }
      closeModal("secretModal");
      await refreshStats();
      await loadCurrentView();
    } catch (err) {
      setError("secretForm", friendlyError(err));
    } finally { submitBtn.disabled = false; }
  });

  // ------------------------------------------------------------------
  // Trash / restore / purge (avec confirmation)
  // ------------------------------------------------------------------
  let pendingAction = null; // { type: 'trash' | 'purge', id }

  function openTrashConfirm(secret) {
    pendingAction = { type: "trash", id: secret.id };
    $("#confirmModalTitle").textContent = "Supprimer ce secret ?";
    $("#confirmModalText").innerHTML = `Le secret « <strong>${escapeHtml(secret.title)}</strong> » sera déplacé dans la corbeille. Vous pourrez le restaurer plus tard.`;
    $("#confirmActionBtn").textContent = "Déplacer dans la corbeille";
    openModal("confirmModal");
  }
  function openPurgeConfirm(secret) {
    pendingAction = { type: "purge", id: secret.id };
    $("#confirmModalTitle").textContent = "Suppression définitive";
    $("#confirmModalText").innerHTML = `Le secret « <strong>${escapeHtml(secret.title)}</strong> » sera supprimé pour toujours. Cette action est irréversible.`;
    $("#confirmActionBtn").textContent = "Supprimer définitivement";
    openModal("confirmModal");
  }
  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  $("#confirmActionBtn").addEventListener("click", async () => {
    if (!pendingAction) return;
    try {
      if (pendingAction.type === "trash") {
        await Api.trashSecret(pendingAction.id);
        toast("Secret déplacé dans la corbeille.", "success");
      } else {
        await Api.purgeSecret(pendingAction.id);
        toast("Secret supprimé définitivement.", "success");
      }
      closeModal("confirmModal");
      await refreshStats();
      await loadCurrentView();
    } catch (err) {
      toast(friendlyError(err), "error");
    } finally { pendingAction = null; }
  });

  // ------------------------------------------------------------------
  // Share / revoke — sélecteur de destinataires avec recherche par nom
  // ------------------------------------------------------------------
  let recipientSearchDebounce;

  async function openShareModal(secret) {
    $("#shareSecretTitle").textContent = secret.title;
    $("#shareForm").elements.secretId.value = secret.id;
    $("#recipientEmail").value = "";
    $("#recipientQuery").value = "";
    $("#recipientResults").classList.add("hidden");
    setError("shareForm", "");
    $("#shareList").innerHTML = `<li class="share-list-empty">Chargement…</li>`;
    openModal("shareModal");
    try {
      renderShareList(await Api.listShares(secret.id));
    } catch {
      $("#shareList").innerHTML = `<li class="share-list-empty">Impossible de charger les partages.</li>`;
    }
  }

  function renderShareList(shares) {
    const listEl = $("#shareList");
    listEl.innerHTML = "";
    if (shares.length === 0) {
      listEl.innerHTML = `<li class="share-list-empty">Ce secret n'est partagé avec personne.</li>`;
      return;
    }
    shares.forEach((s) => {
      listEl.appendChild(el("li", {}, [
        el("span", {}, [
          el("span", { class: "share-list-name" }, s.full_name || "Utilisateur"),
          el("span", { class: "share-list-email" }, s.email || ""),
        ]),
      ]));
    });
  }

  $("#recipientQuery").addEventListener("input", (e) => {
    $("#recipientEmail").value = ""; // toute nouvelle frappe invalide la sélection précédente
    clearTimeout(recipientSearchDebounce);
    const query = e.target.value.trim();
    const resultsEl = $("#recipientResults");
    if (query.length < 2) { resultsEl.classList.add("hidden"); return; }

    resultsEl.innerHTML = `<div class="recipient-loading">Recherche…</div>`;
    resultsEl.classList.remove("hidden");
    recipientSearchDebounce = setTimeout(async () => {
      try {
        const users = await Api.searchUsers(query);
        renderRecipientResults(users);
      } catch {
        resultsEl.innerHTML = `<div class="recipient-empty">Recherche indisponible.</div>`;
      }
    }, 200);
  });

  function renderRecipientResults(users) {
    const resultsEl = $("#recipientResults");
    resultsEl.innerHTML = "";
    if (users.length === 0) {
      resultsEl.innerHTML = `<div class="recipient-empty">Aucun utilisateur trouvé.</div>`;
      return;
    }
    users.forEach((u) => {
      const btn = el("button", { type: "button", class: "recipient-result" }, [
        el("span", { class: "recipient-avatar" }, initials(u.full_name || u.email)),
        el("div", {}, [
          el("div", { class: "recipient-name" }, u.full_name || "(sans nom)"),
          el("div", { class: "recipient-email" }, u.email),
        ]),
      ]);
      btn.addEventListener("click", () => {
        $("#recipientEmail").value = u.email;
        $("#recipientQuery").value = `${u.full_name} (${u.email})`;
        resultsEl.classList.add("hidden");
      });
      resultsEl.appendChild(btn);
    });
  }

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".recipient-picker")) $("#recipientResults").classList.add("hidden");
  });

  $("#shareForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    setError("shareForm", "");
    const fd = new FormData(e.target);
    const secretId = fd.get("secretId");
    const email = fd.get("email");
    if (!email) {
      setError("shareForm", "Sélectionnez un destinataire dans la liste des suggestions.");
      return;
    }
    const submitBtn = e.target.querySelector("button[type=submit]");
    submitBtn.disabled = true;
    try {
      await Api.shareSecret(secretId, email);
      toast("Secret partagé.", "success");
      $("#recipientQuery").value = "";
      $("#recipientEmail").value = "";
      renderShareList(await Api.listShares(secretId));
    } catch (err) { setError("shareForm", friendlyError(err)); }
    finally { submitBtn.disabled = false; }
  });

  // ------------------------------------------------------------------
  // Logs
  // ------------------------------------------------------------------
  const actionLabels = {
    register: "Inscription",
    login: "Connexion",
    change_password: "Mot de passe modifié",
    vault_create: "Secret créé",
    vault_read: "Secret consulté",
    vault_update: "Secret modifié",
    vault_favorite: "Favori basculé",
    vault_trash: "Secret déplacé dans la corbeille",
    vault_restore: "Secret restauré",
    vault_purge: "Secret supprimé définitivement",
    vault_access_denied: "Accès refusé",
    share_create: "Secret partagé",
    share_revoke: "Partage révoqué",
    share_denied: "Partage refusé",
    category_create: "Catégorie créée",
    category_update: "Catégorie modifiée",
    category_delete: "Catégorie supprimée",
    category_access_denied: "Accès catégorie refusé",
  };

  function renderLogs(logs) {
    const container = $("#logsView");
    container.innerHTML = "";
    $("#emptyState").classList.toggle("hidden", logs.length !== 0);
    if (logs.length === 0) {
      $("#emptyTitle").textContent = viewMeta.logs.emptyTitle;
      $("#emptyText").textContent = viewMeta.logs.emptyText;
      return;
    }
    container.appendChild(el("div", { class: "log-row head" }, [
      el("span", {}, "Horodatage"), el("span", {}, ""), el("span", {}, "Action"), el("span", {}, "Statut"), el("span", {}, "IP"),
    ]));
    logs.forEach((log) => {
      const ok = !!log.success;
      container.appendChild(el("div", { class: "log-row" }, [
        el("span", { class: "log-time" }, formatDate(log.timestamp)),
        el("span", { class: `log-icon ${ok ? "ok" : "fail"}` }, ok ? "✓" : "✕"),
        el("div", {}, [
          el("div", { class: "log-action" }, actionLabels[log.action] || log.action),
          log.details ? el("div", { class: "log-details" }, log.details) : null,
        ]),
        el("span", { class: `log-status ${ok ? "ok" : "fail"}` }, ok ? "Succès" : "Échec"),
        el("span", { class: "log-ip" }, log.ip_address || "—"),
      ]));
    });
  }

  // ------------------------------------------------------------------
  // Boot
  // ------------------------------------------------------------------
  (async function boot() {
    try {
      const user = await Api.me();
      await onAuthenticated(user);
    } catch { /* pas de session active -> écran de connexion déjà affiché */ }
  })();
})();
