/**
 * Client API — une seule responsabilité : parler au backend Flask.
 * Aucune logique d'affichage ici (SRP), pour rester interchangeable
 * si l'API évolue (ex. passer de sessions à des tokens JWT).
 */
const Api = (() => {
  async function request(path, { method = "GET", body } = {}) {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      method,
      credentials: "include", // nécessaire pour envoyer/recevoir le cookie de session
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });

    let data = null;
    const text = await res.text();
    if (text) {
      try { data = JSON.parse(text); } catch { data = null; }
    }

    if (!res.ok) {
      const message = (data && data.error) || `Erreur ${res.status}`;
      const err = new Error(message);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  return {
    // --- Auth ---
    register: (email, password, full_name, confirm_password) =>
      request("/auth/register", { method: "POST", body: { email, password, full_name, confirm_password } }),
    login: (email, password) => request("/auth/login", { method: "POST", body: { email, password } }),
    logout: () => request("/auth/logout", { method: "POST" }),
    me: () => request("/auth/me"),
    changePassword: (old_password, new_password) =>
      request("/auth/change-password", { method: "POST", body: { old_password, new_password } }),
    searchUsers: (query) => request(`/auth/users/search?q=${encodeURIComponent(query)}`),

    // --- Vault ---
    listSecrets: (filters = {}) => {
      const params = new URLSearchParams();
      if (filters.categoryId) params.set("category_id", filters.categoryId);
      if (filters.type) params.set("type", filters.type);
      if (filters.favorite) params.set("favorite", "true");
      const qs = params.toString();
      return request(`/vault${qs ? "?" + qs : ""}`);
    },
    getStats: () => request("/vault/stats"),
    listTrash: () => request("/vault/trash"),
    createSecret: (payload) => request("/vault", { method: "POST", body: payload }),
    getSecret: (id) => request(`/vault/${id}`),
    updateSecret: (id, patch) => request(`/vault/${id}`, { method: "PUT", body: patch }),
    toggleFavorite: (id) => request(`/vault/${id}/favorite`, { method: "POST" }),
    trashSecret: (id) => request(`/vault/${id}`, { method: "DELETE" }),
    restoreSecret: (id) => request(`/vault/${id}/restore`, { method: "POST" }),
    purgeSecret: (id) => request(`/vault/${id}/permanent`, { method: "DELETE" }),

    // --- Categories ---
    listCategories: () => request("/categories"),
    createCategory: (name, color, icon) => request("/categories", { method: "POST", body: { name, color, icon } }),
    updateCategory: (id, patch) => request(`/categories/${id}`, { method: "PUT", body: patch }),
    deleteCategory: (id) => request(`/categories/${id}`, { method: "DELETE" }),

    // --- Sharing ---
    shareSecret: (id, email) => request(`/vault/${id}/share`, { method: "POST", body: { email } }),
    revokeShare: (id, email) => request(`/vault/${id}/share`, { method: "DELETE", body: { email } }),
    listShares: (id) => request(`/vault/${id}/shares`),
    sharedWithMe: () => request("/shared-with-me"),

    // --- Logs ---
    getLogs: (limit = 100) => request(`/logs?limit=${limit}`),
  };
})();
