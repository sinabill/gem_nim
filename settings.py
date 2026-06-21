# settings.py
# ─── Constantes globales ────────────────────────────────────
import os

PILES_DEFAUT = [3, 5, 7]

# ── Palette de couleurs (BLEU) ──
COULEURS = {
    "fond":           "#eff5fb",
    "fond_carte":     "#ffffff",
    "primaire":       "#185FA5",
    "primaire_fonce": "#0C447C",
    "secondaire":     "#85B7EB",
    "accent":         "#378ADD",
    "texte":          "#2C2C2A",
    "texte_clair":    "#5F5E5A",
    "succes":         "#28a745",
    "danger":         "#dc3545",
    "pile_active":    "#185FA5",
    "pile_inactive":  "#E6F1FB",
}

POLICES = {
    "titre":         ("Helvetica", 28, "bold"),
    "sous_titre":    ("Helvetica", 16, "bold"),
    "bouton":        ("Helvetica", 12, "bold"),
    "normal":        ("Helvetica", 11),
    "petit":         ("Helvetica", 9),
    "grand_chiffre": ("Helvetica", 24, "bold"),
}

# ── Chemins des assets ──
DOSSIER_BASE   = os.path.dirname(os.path.abspath(__file__))
DOSSIER_IMAGES = os.path.join(DOSSIER_BASE, "assets", "images")
DOSSIER_SONS   = os.path.join(DOSSIER_BASE, "assets", "sounds")

IMG_LOGO   = os.path.join(DOSSIER_IMAGES, "game.png")
IMG_OBJET  = os.path.join(DOSSIER_IMAGES, "match.png")
IMG_GOLD   = os.path.join(DOSSIER_IMAGES, "gold-cup.png")
IMG_SILVER = os.path.join(DOSSIER_IMAGES, "silver-cup.png")

SON_CLIC     = os.path.join(DOSSIER_SONS, "clic.wav")
SON_VICTOIRE = os.path.join(DOSSIER_SONS, "victoire.wav")

# ── Base de données MySQL ──
DB_HOST     = "localhost"
DB_USER     = "root"
DB_PASSWORD = ""
DB_NAME     = "nim_game"