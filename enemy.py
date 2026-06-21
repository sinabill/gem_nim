# enemy.py
# ─── Les 4 niveaux d'IA ─────────────────────────────────────
import random


# ── Niveau 1 : Débutant (aléatoire) ────────────────────────
def ia_debutant(piles):
    piles_valides = [i for i in range(len(piles)) if piles[i] > 0]
    i = random.choice(piles_valides)
    nb = random.randint(1, piles[i])
    return i, nb


# ── Niveau 2 : Intermédiaire (heuristique) ─────────────────
def ia_intermediaire(piles):
    """Prend dans la plus grande pile, retire la moitié."""
    i = piles.index(max(piles))
    nb = max(1, piles[i] // 2)
    return i, nb


# ── Niveau 3 : Avancé (Minimax) ────────────────────────────
def minimax(piles, est_max, profondeur):
    if sum(piles) == 0:
        return -1 if est_max else 1
    if profondeur == 0:
        return 0

    if est_max:
        meilleur = -999
        for i in range(len(piles)):
            for nb in range(1, piles[i] + 1):
                nouvelles = piles[:]
                nouvelles[i] -= nb
                score = minimax(nouvelles, False, profondeur - 1)
                if score > meilleur:
                    meilleur = score
        return meilleur
    else:
        pire = 999
        for i in range(len(piles)):
            for nb in range(1, piles[i] + 1):
                nouvelles = piles[:]
                nouvelles[i] -= nb
                score = minimax(nouvelles, True, profondeur - 1)
                if score < pire:
                    pire = score
        return pire


def ia_avancee(piles):
    meilleur_score = -999
    meilleur_coup = None
    for i in range(len(piles)):
        for nb in range(1, piles[i] + 1):
            nouvelles = piles[:]
            nouvelles[i] -= nb
            score = minimax(nouvelles, False, 5)
            if score > meilleur_score:
                meilleur_score = score
                meilleur_coup = (i, nb)
    return meilleur_coup


# ── Niveau 4 : Expert (Nim-Sum / XOR) ──────────────────────
def ia_expert(piles):
    nim_sum = 0
    for p in piles:
        nim_sum = nim_sum ^ p

    if nim_sum == 0:
        return ia_debutant(piles)

    for i in range(len(piles)):
        cible = piles[i] ^ nim_sum
        if cible < piles[i]:
            return i, piles[i] - cible


# ── Fonction unique pour appeler la bonne IA ───────────────
def jouer_ia(piles, niveau):
    if niveau == 1: return ia_debutant(piles)
    if niveau == 2: return ia_intermediaire(piles)
    if niveau == 3: return ia_avancee(piles)
    if niveau == 4: return ia_expert(piles)