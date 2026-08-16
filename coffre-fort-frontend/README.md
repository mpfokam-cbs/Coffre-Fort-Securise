# Coffre-Fort Numérique Sécurisé — Frontend (version avancée)

Interface graphique statique (HTML/CSS/JS, sans build) pour le backend Flask de la Phase 2.
Aucune dépendance à installer côté frontend — n'importe quel serveur de fichiers statiques suffit.

## Nouveautés de cette version

- **Inscription nominative** — champs « Noms et Prénoms » et « Confirmer le mot de passe »
  sur le formulaire de création de compte, avec vérification de correspondance avant tout
  appel réseau.
- **Sélecteur de destinataires** — dans la modale de partage, un champ de recherche affiche
  en direct les comptes existants (nom + email) ; on clique sur une suggestion au lieu de
  taper une adresse email à la main.
- **Catégories** — créez vos propres catégories (nom, icône, couleur) dans la sidebar, filtrez le coffre-fort en un clic.
- **Types de secrets** — mot de passe 🔑, note 📝, clé API 🔐, carte 💳, autre 📦 — avec filtres dédiés.
- **Favoris** — étoile cliquable sur chaque carte, vue « Favoris » dédiée.
- **Tableau de bord intelligent** — barre de statistiques (total, favoris, mots de passe faibles, à renouveler), cliquable pour filtrer instantanément.
- **Générateur de mot de passe** — bouton « 🎲 Générer » dans le formulaire (18 caractères, aléatoire cryptographique via `crypto.getRandomValues`), avec jauge de robustesse en temps réel.
- **Détection de mots de passe faibles** — badge ⚠ sur les secrets concernés (calculé côté serveur à l'écriture, jamais en déchiffrant après coup).
- **Rappels de renouvellement** — champ de date optionnel à la création, badge ⏰ une fois la date passée.
- **Corbeille** — suppression douce avec restauration possible, purge définitive séparée et confirmée.

## Structure

```
index.html          Un seul fichier HTML : écran de connexion + coquille applicative + modales
css/styles.css        Tous les styles (palette, composants, responsive)
js/config.js            Adresse du backend (API_BASE_URL)
js/api.js                 Client API — un seul rôle : parler au backend (fetch + cookies de session)
js/app.js                   État, rendu, interactions (catégories, favoris, corbeille, générateur...)
assets/favicon.svg
tests/e2e_check.mjs          Script Node de vérification bout-en-bout contre un vrai backend
```

## Lancer le projet

**1. Démarrer le backend** (voir le README du dossier backend) — par défaut sur `http://127.0.0.1:5000`.
Vérifier que `.env` contient bien :
```
FRONTEND_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
```

**2. Servir ce dossier en statique**, sur le port 5500 :
```bash
cd frontend
python3 -m http.server 5500
```
Puis ouvrir **http://127.0.0.1:5500** dans le navigateur.

> Si vous changez de port ou d'adresse, mettez à jour `js/config.js` (`API_BASE_URL`) **et**
> `FRONTEND_ORIGINS` dans le `.env` du backend.

## Vérifier que tout communique correctement

```bash
cd frontend/tests
node e2e_check.mjs
```

## Choix de conception

- **Aucune dépendance / aucun build** : trois fichiers JS lisibles, pas de React ni de bundler.
- **`api.js` séparé de `app.js`** : même principe de séparation des responsabilités que le backend (SRP).
- **Rien n'est stocké en clair côté client** : le contenu d'un secret n'est demandé au serveur qu'au
  moment où l'utilisateur clique sur « Déchiffrer ».
- **Le générateur de mot de passe reste 100 % côté client** (`crypto.getRandomValues`) — aucun aller-retour
  réseau, donc aucune fuite possible d'un mot de passe généré avant même d'être enregistré.
- **La jauge de robustesse affichée en temps réel** est une heuristique purement indicative côté client ;
  le badge ⚠ affiché sur les cartes reflète, lui, l'évaluation faite par le backend au moment de
  l'écriture (`IPasswordStrengthChecker`), qui fait foi.
- **Palette "Teal Trust"** reprise de la Note de Cadrage et du PowerPoint (Phase 1) pour une identité
  visuelle cohérente sur l'ensemble du livrable, enrichie ici de couleurs d'accent (or, corail) pour
  les badges d'alerte (faible / à renouveler).
- **Typographie** : Sora (titres/UI) + Inter (texte courant) + IBM Plex Mono pour tout ce qui est
  donnée sensible ou technique.

## Limites connues (hors périmètre)

- Pas de rafraîchissement automatique (websocket) — la liste se recharge à chaque changement de vue/filtre.
- Le champ « partagé par / avec » affiche un identifiant utilisateur tronqué, pas un email.
- La corbeille n'a pas de purge automatique programmée (ex. après 30 jours) — purge manuelle uniquement.
