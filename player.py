# player.py
# ─── Gestion des profils joueurs ────────────────────────────
import mysql.connector
from settings import DB_HOST, DB_USER, DB_PASSWORD, DB_NAME


def connecter_db():
    return mysql.connector.connect(
        host=DB_HOST, user=DB_USER,
        password=DB_PASSWORD, database=DB_NAME
    )


def creer_joueur(nom):
    """Crée un joueur s'il n'existe pas déjà."""
    try:
        conn = connecter_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT IGNORE INTO joueurs (nom) VALUES (%s)", (nom,)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print("Erreur creer_joueur :", e)
        return False


def liste_joueurs():
    """Retourne la liste des noms des joueurs."""
    try:
        conn = connecter_db()
        cursor = conn.cursor()
        cursor.execute("SELECT nom FROM joueurs ORDER BY nom")
        resultats = cursor.fetchall()
        conn.close()
        return [r[0] for r in resultats]
    except Exception as e:
        print("Erreur liste_joueurs :", e)
        return []


def get_stats_joueur(nom):
    """Retourne les stats détaillées d'un joueur."""
    try:
        conn = connecter_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT victoires, defaites, parties_jouees
            FROM joueurs WHERE nom = %s
        """, (nom,))
        result = cursor.fetchone()
        conn.close()
        if result:
            return {"victoires": result[0],
                    "defaites":  result[1],
                    "parties":   result[2]}
        return None
    except Exception as e:
        print("Erreur get_stats_joueur :", e)
        return None