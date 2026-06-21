# database.py
# ─── Sauvegarde + statistiques + graphiques ─────────────────
import mysql.connector
import matplotlib.pyplot as plt
from settings import DB_HOST, DB_USER, DB_PASSWORD, DB_NAME


def connecter():
    return mysql.connector.connect(
        host=DB_HOST, user=DB_USER,
        password=DB_PASSWORD, database=DB_NAME
    )


def sauvegarder_partie(mode, niveau, piles_init, gagnant, perdant, duree):
    """Enregistre la partie + met à jour les stats."""
    try:
        conn = connecter()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO parties
                (duree_secondes, mode_jeu, niveau_ia,
                 piles_initiales, gagnant, perdant)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (duree, mode, niveau, str(piles_init), gagnant, perdant))

        cursor.execute("""
            UPDATE joueurs
            SET victoires = victoires + 1, parties_jouees = parties_jouees + 1
            WHERE nom = %s
        """, (gagnant,))

        if perdant != "IA":
            cursor.execute("""
                UPDATE joueurs
                SET defaites = defaites + 1, parties_jouees = parties_jouees + 1
                WHERE nom = %s
            """, (perdant,))

        conn.commit()
        conn.close()
    except Exception as e:
        print("Erreur sauvegarder_partie :", e)


def get_statistiques():
    """Retourne le classement des joueurs."""
    try:
        conn = connecter()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT nom, victoires, defaites, parties_jouees
            FROM joueurs
            WHERE parties_jouees > 0
            ORDER BY victoires DESC, parties_jouees DESC
        """)
        resultats = cursor.fetchall()
        conn.close()
        return resultats
    except Exception as e:
        print("Erreur get_statistiques :", e)
        return []


def get_historique(nom_joueur=None, limite=20):
    """Retourne l'historique des parties."""
    try:
        conn = connecter()
        cursor = conn.cursor()
        if nom_joueur:
            cursor.execute("""
                SELECT date_heure, mode_jeu, niveau_ia,
                       piles_initiales, gagnant, perdant, duree_secondes
                FROM parties
                WHERE gagnant = %s OR perdant = %s
                ORDER BY date_heure DESC LIMIT %s
            """, (nom_joueur, nom_joueur, limite))
        else:
            cursor.execute("""
                SELECT date_heure, mode_jeu, niveau_ia,
                       piles_initiales, gagnant, perdant, duree_secondes
                FROM parties
                ORDER BY date_heure DESC LIMIT %s
            """, (limite,))
        resultats = cursor.fetchall()
        conn.close()
        return resultats
    except Exception as e:
        print("Erreur get_historique :", e)
        return []


def get_stats_globales():
    """Total parties + temps moyen."""
    try:
        conn = connecter()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*), AVG(duree_secondes) FROM parties
        """)
        total, moyenne = cursor.fetchone()
        conn.close()
        return {
            "total":   total or 0,
            "moyenne": int(moyenne) if moyenne else 0
        }
    except Exception as e:
        print("Erreur get_stats_globales :", e)
        return {"total": 0, "moyenne": 0}


def get_parties_par_niveau():
    """Nombre de parties pour chaque niveau d'IA."""
    try:
        conn = connecter()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT niveau_ia, COUNT(*) FROM parties
            WHERE niveau_ia IS NOT NULL
            GROUP BY niveau_ia ORDER BY niveau_ia
        """)
        resultats = cursor.fetchall()
        conn.close()
        return resultats
    except Exception as e:
        print("Erreur get_parties_par_niveau :", e)
        return []


def get_evolution_joueur(nom):
    """Retourne l'évolution du score (V/D cumulés) d'un joueur."""
    try:
        conn = connecter()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT gagnant, perdant FROM parties
            WHERE gagnant = %s OR perdant = %s
            ORDER BY date_heure ASC
        """, (nom, nom))
        resultats = cursor.fetchall()
        conn.close()

        evolution = []
        score = 0
        for g, _ in resultats:
            score = score + 1 if g == nom else score - 1
            evolution.append(score)
        return evolution
    except Exception as e:
        print("Erreur get_evolution_joueur :", e)
        return []


# ─── GRAPHIQUES MATPLOTLIB ──────────────────────────────────
from matplotlib.figure import Figure


def figure_classement():
    """Retourne une figure Matplotlib du classement."""
    stats = get_statistiques()
    fig = Figure(figsize=(6, 4), dpi=90)
    ax = fig.add_subplot(111)

    if not stats:
        ax.text(0.5, 0.5, "Aucune donnée", ha="center", va="center")
        return fig

    noms = [s[0] for s in stats]
    victoires = [s[1] for s in stats]
    defaites  = [s[2] for s in stats]

    x = range(len(noms))
    ax.bar(x, victoires, width=0.4, label="Victoires", color="#185FA5")
    ax.bar([i + 0.4 for i in x], defaites, width=0.4, label="Défaites", color="#dc3545")
    ax.set_xticks([i + 0.2 for i in x])
    ax.set_xticklabels(noms, rotation=15)
    ax.set_title("Classement des joueurs")
    ax.set_ylabel("Nombre de parties")
    ax.legend()
    fig.tight_layout()
    return fig


def figure_parties_par_niveau():
    """Retourne une figure Matplotlib en camembert."""
    data = get_parties_par_niveau()
    fig = Figure(figsize=(6, 4), dpi=90)
    ax = fig.add_subplot(111)

    if not data:
        ax.text(0.5, 0.5, "Aucune partie contre l'IA", ha="center", va="center")
        return fig

    labels = [f"Niveau {n}" for n, _ in data]
    valeurs = [v for _, v in data]
    couleurs = ["#B5D4F4", "#85B7EB", "#378ADD", "#185FA5"]
    ax.pie(valeurs, labels=labels, autopct='%1.1f%%',
           colors=couleurs[:len(valeurs)], startangle=90)
    ax.set_title("Parties jouées par niveau d'IA")
    fig.tight_layout()
    return fig


def figure_evolution(nom):
    """Retourne une figure Matplotlib de l'évolution d'un joueur."""
    evolution = get_evolution_joueur(nom)
    fig = Figure(figsize=(6, 4), dpi=90)
    ax = fig.add_subplot(111)

    if not evolution:
        ax.text(0.5, 0.5, f"Pas de données pour {nom}", ha="center", va="center")
        return fig

    ax.plot(range(1, len(evolution) + 1), evolution,
            marker='o', color="#7c5cbf", linewidth=2)
    ax.axhline(0, color="gray", linestyle="--", linewidth=0.5)
    ax.set_title(f"Évolution du score de {nom}")
    ax.set_xlabel("Numéro de partie")
    ax.set_ylabel("Score cumulé (V - D)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig