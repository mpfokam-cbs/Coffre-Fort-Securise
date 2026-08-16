// Simule exactement les appels que fait js/app.js + js/api.js, en vérifiant
// que la forme des réponses correspond à ce que le frontend attend.
const BASE = "http://127.0.0.1:5000/api";
let cookie = "";

async function call(path, { method = "GET", body } = {}) {
  const res = await fetch(BASE + path, {
    method,
    headers: {
      ...(body ? { "Content-Type": "application/json" } : {}),
      ...(cookie ? { Cookie: cookie } : {}),
      "Origin": "http://localhost:5500",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const setCookie = res.headers.get("set-cookie");
  if (setCookie) cookie = setCookie.split(";")[0];
  const text = await res.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  return { status: res.status, data };
}

function assert(cond, msg) {
  if (!cond) throw new Error("ÉCHEC: " + msg);
  console.log("  OK -", msg);
}

const email = `frontend.e2e.${Date.now()}@ensp.cm`;
const email2 = `frontend.e2e2.${Date.now()}@ensp.cm`;
const password = "MotDePasseFrontend!42";

(async () => {
  console.log("1) Inscription");
  let r = await call("/auth/register", { method: "POST", body: { email, password, confirm_password: password, full_name: "Test E2E" } });
  assert(r.status === 201, `status 201 (reçu ${r.status})`);
  assert(typeof r.data.id === "string" && r.data.email === email, "champs id/email présents");

  console.log("2) Connexion");
  r = await call("/auth/login", { method: "POST", body: { email, password, confirm_password: password, full_name: "Test E2E" } });
  assert(r.status === 200, `status 200 (reçu ${r.status})`);
  const userId = r.data.id;

  console.log("3) /auth/me (utilisé au boot du frontend)");
  r = await call("/auth/me");
  assert(r.status === 200 && r.data.id === userId, "session valide via cookie");

  console.log("4) Liste des secrets (vide au départ)");
  r = await call("/vault");
  assert(r.status === 200 && Array.isArray(r.data), "tableau reçu");

  console.log("5) Création d'un secret");
  r = await call("/vault", { method: "POST", body: { title: "Test E2E Frontend", content: "valeur-secrete-123" } });
  assert(r.status === 201, `status 201 (reçu ${r.status})`);
  assert(["id", "title", "owner_id", "created_at", "updated_at"].every((k) => k in r.data), "forme attendue par buildSecretCard()");
  const secretId = r.data.id;

  console.log("6) Lecture (déchiffrement) — utilisé par revealSecret()");
  r = await call(`/vault/${secretId}`);
  assert(r.status === 200 && r.data.content === "valeur-secrete-123", "contenu déchiffré correct");

  console.log("7) Modification (édition) — utilisé par le formulaire d'édition");
  r = await call(`/vault/${secretId}`, { method: "PUT", body: { title: "Test E2E Frontend (modifié)" } });
  assert(r.status === 200 && r.data.title.includes("modifié"), "titre mis à jour");

  console.log("8) Inscription d'un 2e utilisateur pour tester le partage");
  await call("/auth/register", { method: "POST", body: { email: email2, password, confirm_password: password, full_name: "Test E2E 2" } });

  console.log("9) Partage du secret");
  r = await call(`/vault/${secretId}/share`, { method: "POST", body: { email: email2 } });
  assert(r.status === 201, `status 201 (reçu ${r.status})`);

  console.log("10) Liste des partages — utilisé par openShareModal()");
  r = await call(`/vault/${secretId}/shares`);
  assert(r.status === 200 && Array.isArray(r.data) && r.data[0].shared_with_user_id, "forme attendue par renderShareList()");

  console.log("11) Connexion en tant qu'utilisateur 2 et vérification de shared-with-me");
  const cookieOwner = cookie;
  cookie = "";
  await call("/auth/login", { method: "POST", body: { email: email2, password, confirm_password: password, full_name: "Test E2E 2" } });
  r = await call("/shared-with-me");
  assert(r.status === 200 && r.data.some((s) => s.id === secretId), "le secret partagé apparaît bien");

  console.log("12) L'utilisateur 2 peut lire le contenu déchiffré via le partage");
  r = await call(`/vault/${secretId}`);
  assert(r.status === 200 && r.data.content === "valeur-secrete-123", "lecture autorisée pour le destinataire");

  console.log("13) Retour utilisateur 1 : révocation du partage");
  cookie = cookieOwner;
  r = await call(`/vault/${secretId}/share`, { method: "DELETE", body: { email: email2 } });
  assert(r.status === 200, `status 200 (reçu ${r.status})`);

  console.log("14) Journal d'activité — utilisé par renderLogs()");
  r = await call("/logs?limit=100");
  assert(r.status === 200 && Array.isArray(r.data) && r.data.length > 0, "logs non vides");
  const logKeys = ["timestamp", "action", "resource_id", "success", "ip_address", "details"];
  assert(logKeys.every((k) => k in r.data[0]), "forme attendue par renderLogs()");

  console.log("15) Changement de mot de passe");
  r = await call("/auth/change-password", { method: "POST", body: { old_password: password, new_password: "NouveauMotDePasse!99" } });
  assert(r.status === 200, `status 200 (reçu ${r.status})`);

  console.log("16) Suppression du secret");
  r = await call(`/vault/${secretId}`, { method: "DELETE" });
  assert(r.status === 204, `status 204 (reçu ${r.status})`);

  console.log("17) Déconnexion");
  r = await call("/auth/logout", { method: "POST" });
  assert(r.status === 200, `status 200 (reçu ${r.status})`);

  console.log("\n✅ TOUS LES SCÉNARIOS FRONTEND↔BACKEND SONT VALIDÉS");
})().catch((err) => {
  console.error("\n❌", err.message);
  process.exit(1);
});
