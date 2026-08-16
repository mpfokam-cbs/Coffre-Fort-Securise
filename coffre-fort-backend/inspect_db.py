"""
Script d'inspection de la base de données du coffre-fort.

À lancer depuis ce dossier (celui qui contient run.py) avec :
    python inspect_db.py

Montre concrètement :
  - que les mots de passe des utilisateurs sont hachés (Argon2id), jamais en clair
  - que le contenu des secrets est chiffré (Fernet), jamais en clair
  - la structure des catégories et de la corbeille
"""
import sqlite3
import os

DB_PATH = os.path.join("instance", "vault.db")

if not os.path.exists(DB_PATH):
    print(f"❌ Base introuvable : {DB_PATH}")
    print("   Lance ce script depuis le dossier backend (celui qui contient run.py).")
    raise SystemExit(1)

con = sqlite3.connect(DB_PATH)
cur = con.cursor()


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


# ------------------------------------------------------------------
section("UTILISATEURS — mots de passe hachés (Argon2id)")
cur.execute("SELECT id, email, full_name, password_hash FROM users")
rows = cur.fetchall()
if not rows:
    print("(aucun utilisateur pour l'instant — inscris-toi via l'application)")
for user_id, email, full_name, pw_hash in rows:
    print(f"\n  Nom          : {full_name}")
    print(f"  Email        : {email}")
    print(f"  ID           : {user_id}")
    print(f"  password_hash: {pw_hash}")
    print(f"  -> Ce n'est PAS le mot de passe réel : c'est le résultat d'Argon2id,")
    print(f"     impossible à inverser pour retrouver le mot de passe original.")

# ------------------------------------------------------------------
section("SECRETS — contenu chiffré (Fernet)")
cur.execute("SELECT id, title, ciphertext, secret_type, is_weak, category_id, deleted_at FROM secrets")
rows = cur.fetchall()
if not rows:
    print("(aucun secret pour l'instant — crée-en un via l'application)")
for sid, title, ciphertext, secret_type, is_weak, category_id, deleted_at in rows:
    status = "à la corbeille" if deleted_at else "actif"
    print(f"\n  Titre        : {title}  [{secret_type}, {status}]")
    print(f"  Faible ?     : {'oui ⚠️' if is_weak else 'non'}")
    preview = ciphertext[:60] if isinstance(ciphertext, (bytes, bytearray)) else str(ciphertext)[:60]
    print(f"  ciphertext   : {preview}...")
    print(f"  -> Illisible sans ENCRYPTION_KEY (stockée uniquement dans .env,")
    print(f"     jamais dans la base). C'est ce que verrait un attaquant qui")
    print(f"     volerait uniquement le fichier vault.db.")

# ------------------------------------------------------------------
section("CATÉGORIES")
cur.execute("SELECT name, color, icon FROM categories")
rows = cur.fetchall()
if not rows:
    print("(aucune catégorie créée)")
for name, color, icon in rows:
    print(f"  {icon}  {name}  ({color})")

# ------------------------------------------------------------------
section("RÉSUMÉ")
cur.execute("SELECT COUNT(*) FROM users")
print(f"  Utilisateurs         : {cur.fetchone()[0]}")
cur.execute("SELECT COUNT(*) FROM secrets WHERE deleted_at IS NULL")
print(f"  Secrets actifs       : {cur.fetchone()[0]}")
cur.execute("SELECT COUNT(*) FROM secrets WHERE deleted_at IS NOT NULL")
print(f"  Secrets en corbeille : {cur.fetchone()[0]}")

con.close()
print("\nTerminé.\n")
