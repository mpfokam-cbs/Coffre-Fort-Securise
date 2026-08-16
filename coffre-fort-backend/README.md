# Coffre-Fort Numérique Sécurisé — Phase 2 (Implémentation avancée)

API REST Flask implémentant l'architecture SOLID définie en Phase 1 (Note de Cadrage),
enrichie de fonctionnalités « coffre-fort intelligent » : catégories, favoris, types de
secrets, détection des mots de passe faibles, rappels de renouvellement, corbeille récupérable.

## Structure du projet

```
app/
├── config.py              # Configuration centralisée (rien de sensible en dur)
├── extensions.py          # Instances Flask (db, login_manager, limiter)
├── container.py           # Composition root : choisit les implémentations et les injecte (DIP)
├── models.py               # User, Secret, Category, SharedSecret, AuditLog
│
├── interfaces/             # ABSTRACTIONS — contrats, aucune logique
│   ├── hashing.py           # IHashingService
│   ├── encryption.py        # IEncryptionService
│   ├── repositories.py      # IUserRepository, IVaultRepository, ICategoryRepository
│   ├── audit.py             # IAuditLogger
│   └── strength.py          # IPasswordStrengthChecker
│
├── implementations/         # IMPLÉMENTATIONS CONCRÈTES — interchangeables (LSP)
│   ├── hashing_argon2.py     # Argon2Hasher (utilisé par défaut)
│   ├── hashing_bcrypt.py     # BcryptHasher (alternative, même contrat)
│   ├── encryption_fernet.py  # FernetEncryption (utilisé par défaut)
│   ├── encryption_aes.py     # AESGCMEncryption (alternative, même contrat)
│   ├── user_repository.py    # SQLAlchemyUserRepository
│   ├── vault_repository.py   # SQLAlchemyVaultRepository (CRUD + corbeille + stats)
│   ├── category_repository.py # SQLAlchemyCategoryRepository
│   ├── strength_checker.py    # BasicStrengthChecker (règles simples, remplaçable)
│   └── audit_logger.py       # DBAuditLogger
│
├── services/                # MÉTIER — une responsabilité chacun (SRP)
│   ├── auth_service.py        # Inscription, connexion, verrouillage de compte
│   ├── vault_service.py       # CRUD chiffré, favoris, corbeille, statistiques
│   ├── category_service.py    # CRUD des catégories personnelles
│   ├── sharing_service.py     # Partage et révocation entre utilisateurs
│   └── logging_service.py     # Lecture des journaux d'audit
│
└── routes/                  # PRÉSENTATION — aucune logique métier
    ├── auth_routes.py         # /api/auth/*
    ├── vault_routes.py        # /api/vault/* (CRUD, favoris, corbeille, stats)
    ├── categories_routes.py   # /api/categories/*
    ├── sharing_routes.py      # /api/vault/<id>/share, /api/shared-with-me
    └── logs_routes.py         # /api/logs
```

## Lancer le projet

```bash
python3 -m venv venv
source venv/bin/activate          # Windows : venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Générer une vraie clé Fernet :
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# La coller dans .env sous ENCRYPTION_KEY=

python run.py
# -> serveur sur http://127.0.0.1:5000
```

> ⚠️ Ce projet ajoute de nouvelles colonnes au schéma (catégories, favoris, corbeille,
> nom/prénom...). Si vous aviez une base `instance/vault.db` d'une version précédente,
> supprimez-la avant de relancer — elle sera recréée automatiquement avec le nouveau schéma.

## Inspecter la base de données

Un script `inspect_db.py` est fourni à la racine pour voir concrètement le chiffrement et
le hachage en action :
```bash
python inspect_db.py
```
Affiche les mots de passe hachés (Argon2id), le contenu chiffré des secrets (Fernet), les
catégories et un résumé — utile pour démontrer la sécurité "by design" du projet.

## Endpoints

### Authentification
| Méthode | Route | Description |
|---|---|---|
| POST | `/api/auth/register` | Inscription (`email`, `password`, `confirm_password`, `full_name`) |
| POST | `/api/auth/login` | Connexion (rate-limité + verrouillage anti brute-force) |
| POST | `/api/auth/logout` | Déconnexion |
| GET | `/api/auth/me` | Session courante (`id`, `email`, `full_name`) |
| POST | `/api/auth/change-password` | Changement de mot de passe |
| GET | `/api/auth/users/search?q=` | Recherche d'utilisateurs par nom/email (sélecteur de partage, 2 caractères min.) |

### Coffre-fort
| Méthode | Route | Description |
|---|---|---|
| POST | `/api/vault` | Créer un secret (`title`, `content`, `secret_type`, `category_id?`, `expires_at?`) |
| GET | `/api/vault?category_id=&type=&favorite=` | Lister mes secrets actifs, filtrable |
| GET | `/api/vault/stats` | Tableau de bord (total, favoris, faibles, à renouveler, corbeille) |
| GET | `/api/vault/trash` | Lister les secrets supprimés (corbeille) |
| GET | `/api/vault/<id>` | Lire un secret (déchiffré à la volée) |
| PUT | `/api/vault/<id>` | Modifier titre/contenu/type/catégorie/favori/expiration |
| POST | `/api/vault/<id>/favorite` | Basculer le statut favori |
| DELETE | `/api/vault/<id>` | Déplacer vers la corbeille (suppression douce) |
| POST | `/api/vault/<id>/restore` | Restaurer depuis la corbeille |
| DELETE | `/api/vault/<id>/permanent` | Purge définitive (irréversible) |

### Catégories
| Méthode | Route | Description |
|---|---|---|
| POST | `/api/categories` | Créer (`name`, `color`, `icon`) |
| GET | `/api/categories` | Lister mes catégories |
| PUT | `/api/categories/<id>` | Modifier |
| DELETE | `/api/categories/<id>` | Supprimer (les secrets associés perdent juste leur catégorie) |

### Partage & journal
| Méthode | Route | Description |
|---|---|---|
| POST | `/api/vault/<id>/share` | Partager avec un autre utilisateur |
| DELETE | `/api/vault/<id>/share` | Révoquer un partage |
| GET | `/api/vault/<id>/shares` | Lister les destinataires d'un secret |
| GET | `/api/shared-with-me` | Secrets partagés avec moi |
| GET | `/api/logs` | Mon journal d'audit |

## Fonctionnalités « coffre-fort intelligent »
- **Identité des comptes** — chaque utilisateur a un nom et prénom (`full_name`), demandé à
  l'inscription et confirmé par une re-saisie du mot de passe (`confirm_password`, vérifiée
  côté serveur — jamais uniquement côté client).
- **Sélecteur de destinataires** — le partage d'un secret ne nécessite plus de connaître l'email
  exact : `GET /api/auth/users/search?q=` retourne les comptes correspondants (nom ou email),
  avec un minimum de 2 caractères pour limiter l'énumération triviale des comptes.
- **Types de secrets** (`password`, `note`, `api_key`, `card`, `other`) — chaque type a son icône côté frontend.
- **Catégories personnelles** — organisation libre (couleur + icône), un secret peut appartenir à une seule catégorie.
- **Favoris** — épingler les secrets consultés fréquemment.
- **Détection des mots de passe faibles** — au moment de créer/modifier un secret de type `password`,
  `IPasswordStrengthChecker` évalue la robustesse (longueur, diversité de caractères, dictionnaire de
  mots de passe courants) et stocke un indicateur `is_weak` — **jamais en déchiffrant a posteriori**,
  ce qui évite un déchiffrement inutile pour le seul affichage du tableau de bord.
- **Rappels de renouvellement** — `expires_at` optionnel ; le tableau de bord (`/api/vault/stats`)
  compte les secrets à renouveler.
- **Corbeille récupérable** — suppression douce (`deleted_at`) au lieu d'une perte immédiate ; purge
  définitive séparée et explicite.

## Sécurité implémentée (traçabilité vers la Phase 1)

- **Mots de passe** : jamais stockés en clair — hachés avec Argon2id (`implementations/hashing_argon2.py`).
- **Secrets** : chiffrés avec Fernet/AES-256 avant écriture en base — vérifiable en inspectant la colonne `ciphertext` de la table `secrets`.
- **IDOR** : chaque accès à un secret ou une catégorie vérifie `owner_id` ou l'existence d'un partage explicite ; un accès refusé renvoie 404 (pas 403).
- **Brute-force** : Flask-Limiter sur `/api/auth/login`, complété par un verrouillage de compte après 5 échecs (15 minutes).
- **Injection SQL** : aucune requête SQL brute — uniquement l'ORM SQLAlchemy avec requêtes paramétrées.
- **Traçabilité** : chaque action sensible (login, CRUD de secret, favori, corbeille, restauration, purge, partage, catégorie) est journalisée avec horodatage, IP et succès/échec.
- **Cookies de session** : `HttpOnly`, `SameSite=Lax`, `Secure` activable en production.

## Changer une implémentation (démonstration du DIP/OCP)

Tout se joue dans `app/container.py`. Par exemple, passer d'Argon2 à Bcrypt, ou brancher un
vérificateur de robustesse plus avancé (ex. zxcvbn) :

```python
# Avant
self.hasher = Argon2Hasher()
self.strength_checker = BasicStrengthChecker()
# Après
self.hasher = BcryptHasher()
self.strength_checker = ZxcvbnStrengthChecker()  # nouvelle classe, même contrat IPasswordStrengthChecker
```

Aucun service, aucune route n'a besoin d'être modifié.
