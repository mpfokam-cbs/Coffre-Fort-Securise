const BASE = "http://127.0.0.1:5000/api";
let cookie = "";

async function call(path, { method = "GET", body } = {}) {
  const res = await fetch(BASE + path, {
    method,
    headers: { ...(body ? { "Content-Type": "application/json" } : {}), ...(cookie ? { Cookie: cookie } : {}), Origin: "http://localhost:5500" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const sc = res.headers.get("set-cookie");
  if (sc) cookie = sc.split(";")[0];
  const t = await res.text();
  let d = null; try { d = t ? JSON.parse(t) : null; } catch { d = t; }
  return { status: res.status, data: d };
}
function assert(cond, msg, extra) {
  if (!cond) throw new Error("ÉCHEC: " + msg + " -> " + JSON.stringify(extra));
  console.log("  OK -", msg);
}

(async () => {
  const stamp = Date.now();
  const alice = { email: `alice.ui.${stamp}@ensp.cm`, password: "MotDePasseAlice!1", full_name: "Alice Ngo Bilong" };
  const bob = { email: `bob.ui.${stamp}@ensp.cm`, password: "MotDePasseBob!12", full_name: "Bob Martin Essomba" };

  console.log("=== Simulation exacte du formulaire d'inscription (registerForm) ===");
  // Le JS vérifie password === confirm_password AVANT d'appeler l'API ; ici on simule un appel valide.
  let r = await call("/auth/register", { method: "POST", body: { email: alice.email, password: alice.password, confirm_password: alice.password, full_name: alice.full_name } });
  assert(r.status === 201, "inscription Alice réussie", r.data);
  assert(r.data.full_name === alice.full_name, "full_name renvoyé et affichable dans la sidebar (userEmail textContent)");

  await call("/auth/register", { method: "POST", body: { email: bob.email, password: bob.password, confirm_password: bob.password, full_name: bob.full_name } });

  console.log("\n=== Connexion Alice + création d'un secret ===");
  await call("/auth/login", { method: "POST", body: { email: alice.email, password: alice.password } });
  r = await call("/vault", { method: "POST", body: { title: "Accès serveur", content: "ssh key contents" } });
  const secretId = r.data.id;
  assert(r.status === 201, "secret créé");

  console.log("\n=== Simulation exacte du sélecteur de destinataires (openShareModal) ===");
  console.log("  Utilisateur tape 'Bob' dans #recipientQuery (>= 2 caractères -> déclenche la recherche)");
  r = await call("/auth/users/search?q=Bob");
  assert(r.status === 200 && r.data.some((u) => u.email === bob.email), "Bob apparaît bien dans les résultats", r.data);
  const selected = r.data.find((u) => u.email === bob.email);
  assert(selected.full_name === bob.full_name, "le nom affiché dans la liste déroulante est correct");
  console.log(`  Utilisateur clique sur la suggestion "${selected.full_name} (${selected.email})"`);
  console.log("  -> #recipientEmail.value =", selected.email, "(champ caché soumis au clic sur Partager)");

  r = await call(`/vault/${secretId}/share`, { method: "POST", body: { email: selected.email } });
  assert(r.status === 201, "partage réussi via l'email sélectionné", r.data);

  console.log("\n=== Vérification de la liste des partages affichée dans la modale ===");
  r = await call(`/vault/${secretId}/shares`);
  assert(r.data.some((s) => s.full_name === bob.full_name && s.email === bob.email),
    "renderShareList() affichera bien le nom ET l'email de Bob", r.data);

  console.log("\n=== Recherche avec requête trop courte (protection anti-énumération) ===");
  r = await call("/auth/users/search?q=B");
  assert(r.data.length === 0, "aucun résultat pour 1 seul caractère (comportement attendu par l'UI)");

  console.log("\n=== Vue 'Partagés avec moi' de Bob affiche le nom du propriétaire ===");
  const cookieAlice = cookie; cookie = "";
  await call("/auth/login", { method: "POST", body: { email: bob.email, password: bob.password } });
  r = await call("/shared-with-me");
  assert(r.data[0].owner_full_name === alice.full_name, "buildSecretCard() affichera 'partagé par Alice Ngo Bilong'", r.data);

  console.log("\n✅ LE FLUX COMPLET DE L'INTERFACE (inscription nominative + sélecteur de destinataires) EST VALIDÉ");
})().catch((e) => { console.error("\n❌", e.message); process.exit(1); });
