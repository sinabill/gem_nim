# main.py
# ─── Interface graphique Tkinter (100% procédurale) ─────────
import tkinter as tk
from tkinter import ttk, messagebox
import time
import os
import pygame
from PIL import Image, ImageTk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from settings import (PILES_DEFAUT, COULEURS, POLICES,
                      IMG_LOGO, IMG_OBJET, IMG_GOLD, IMG_SILVER,
                      SON_CLIC, SON_VICTOIRE)
from player   import creer_joueur, liste_joueurs, get_stats_joueur
from enemy    import jouer_ia
from database import (sauvegarder_partie, get_statistiques, get_historique,
                       get_stats_globales, figure_classement,
                       figure_parties_par_niveau, figure_evolution)


# ─── Initialisation pygame pour le son ──────────────────────
pygame.mixer.init()


# ─── Variables globales d'état ──────────────────────────────
fenetre          = None
piles            = []
piles_init       = []
mode             = None
niveau_ia        = None
noms_joueurs     = []
tour             = 0
debut_partie     = None
pile_choisie     = None
cadre_action     = None
cadre_graph      = None
graphique_actif  = "classement"
joueur_evolution = None
images_cache     = {}


# ─── Utilitaires ────────────────────────────────────────────
def vider_fenetre():
    for widget in fenetre.winfo_children():
        widget.destroy()


def charger_image(chemin, taille=None):
    cle = f"{chemin}_{taille}"
    if cle in images_cache:
        return images_cache[cle]

    try:
        img = Image.open(chemin)
        if taille:
            img = img.resize(taille, Image.LANCZOS)
        tk_img = ImageTk.PhotoImage(img)
        images_cache[cle] = tk_img
        return tk_img
    except Exception as e:
        print(f"Erreur image {chemin} : {e}")
        return None


def jouer_son(chemin):
    try:
        if os.path.exists(chemin):
            pygame.mixer.music.load(chemin)
            pygame.mixer.music.play()
    except Exception as e:
        print(f"Erreur son : {e}")


def arreter_son():
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass


def bouton_principal(parent, texte, commande, largeur=25):
    return tk.Button(parent, text=texte, font=POLICES["bouton"],
                     bg=COULEURS["primaire"], fg="white",
                     activebackground=COULEURS["primaire_fonce"],
                     activeforeground="white",
                     bd=0, relief="flat", cursor="hand2",
                     width=largeur, height=2,
                     command=commande)


def bouton_secondaire(parent, texte, commande, largeur=25):
    return tk.Button(parent, text=texte, font=POLICES["normal"],
                     bg=COULEURS["secondaire"], fg=COULEURS["primaire_fonce"],
                     activebackground=COULEURS["accent"],
                     bd=0, relief="flat", cursor="hand2",
                     width=largeur, height=2,
                     command=commande)


def bouton_outline(parent, texte, commande, largeur=25):
    return tk.Button(parent, text=texte, font=POLICES["normal"],
                     bg=COULEURS["fond_carte"], fg=COULEURS["primaire"],
                     activebackground=COULEURS["fond"],
                     bd=2, relief="solid", cursor="hand2",
                     width=largeur, height=2,
                     command=commande)

def creer_zone_scrollable(parent):
    """Crée un cadre scrollable avec la molette de la souris.
    Retourne le cadre intérieur dans lequel ajouter le contenu."""

    # Canvas pour le scroll
    canvas = tk.Canvas(parent, bg=COULEURS["fond"], highlightthickness=0)
    scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)

    # Cadre intérieur qui contiendra tout
    cadre_interieur = tk.Frame(canvas, bg=COULEURS["fond"])

    # Mise en place
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    # Quand le cadre intérieur change de taille, on met à jour la zone scrollable
    def maj_scroll(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    cadre_interieur.bind("<Configure>", maj_scroll)
    canvas.create_window((0, 0), window=cadre_interieur, anchor="nw",
                          width=860)  # largeur fixe pour éviter problèmes

    # Activer la molette de la souris
    def molette(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind_all("<MouseWheel>", molette)

    return cadre_interieur
# ─── ÉCRAN 1 : Menu principal ───────────────────────────────
def afficher_menu():
    arreter_son()
    vider_fenetre()

    cadre = tk.Frame(fenetre, bg=COULEURS["fond"])
    cadre.pack(expand=True)

    img_logo = charger_image(IMG_LOGO, taille=(110, 110))
    if img_logo:
        tk.Label(cadre, image=img_logo, bg=COULEURS["fond"]).pack(pady=(15, 5))

    tk.Label(cadre, text="Jeu de Nim", font=POLICES["titre"],
             bg=COULEURS["fond"], fg=COULEURS["primaire"]).pack(pady=(0, 5))
    tk.Label(cadre, text="Un jeu de stratégie classique",
             font=POLICES["normal"], bg=COULEURS["fond"],
             fg=COULEURS["texte_clair"]).pack(pady=(0, 25))

    bouton_principal(cadre, "Joueur vs Joueur",
                     lambda: choisir_mode("JcJ")).pack(pady=6)
    bouton_secondaire(cadre, "Joueur vs IA",
                      lambda: choisir_mode("JcIA")).pack(pady=6)
    bouton_outline(cadre, "Statistiques", afficher_stats).pack(pady=6)
    bouton_outline(cadre, "Historique", afficher_historique).pack(pady=6)
    bouton_outline(cadre, "Quitter", fenetre.destroy).pack(pady=6)

    tk.Label(cadre, text="Retirez les objets des piles. Le dernier à jouer gagne.",
             font=POLICES["petit"], bg=COULEURS["fond"],
             fg=COULEURS["texte_clair"]).pack(pady=20)


# ─── ÉCRAN 2 : Choix mode ──────────────────────────────────
def choisir_mode(m):
    global mode, niveau_ia
    mode = m
    if mode == "JcIA":
        afficher_choix_niveau()
    else:
        niveau_ia = None
        afficher_saisie_noms()


# ─── ÉCRAN 3 : Choix niveau IA ─────────────────────────────
def afficher_choix_niveau():
    vider_fenetre()
    cadre = tk.Frame(fenetre, bg=COULEURS["fond"])
    cadre.pack(expand=True)

    tk.Label(cadre, text="Choisir le niveau de l'IA",
             font=POLICES["sous_titre"], bg=COULEURS["fond"],
             fg=COULEURS["primaire"]).pack(pady=(30, 15))

    niveaux = [
        (1, "Débutant", "Coups aléatoires"),
        (2, "Intermédiaire", "Heuristique simple"),
        (3, "Avancé", "Algorithme Minimax"),
        (4, "Expert", "Stratégie Nim-Sum (XOR)"),
    ]

    for n, nom, desc in niveaux:
        f = tk.Frame(cadre, bg=COULEURS["fond_carte"], bd=2, relief="solid")
        f.pack(pady=5, padx=20, fill="x")
        f.config(highlightbackground=COULEURS["secondaire"], highlightthickness=1)

        contenu = tk.Frame(f, bg=COULEURS["fond_carte"])
        contenu.pack(fill="x", padx=15, pady=8, side="left", expand=True)

        tk.Label(contenu, text=f"Niveau {n} — {nom}",
                 font=POLICES["bouton"], bg=COULEURS["fond_carte"],
                 fg=COULEURS["primaire"]).pack(anchor="w")
        tk.Label(contenu, text=desc, font=POLICES["petit"],
                 bg=COULEURS["fond_carte"], fg=COULEURS["texte_clair"]).pack(anchor="w")

        tk.Button(f, text="Choisir", font=POLICES["normal"],
                  bg=COULEURS["primaire"], fg="white", bd=0, cursor="hand2",
                  command=lambda x=n: choisir_niveau(x)).pack(side="right", padx=15, pady=10)

    bouton_outline(cadre, "← Retour", afficher_menu, largeur=20).pack(pady=15)


def choisir_niveau(n):
    global niveau_ia
    niveau_ia = n
    afficher_saisie_noms()


# ─── ÉCRAN 4 : Saisie / sélection joueur ───────────────────
def afficher_saisie_noms():
    vider_fenetre()
    cadre = tk.Frame(fenetre, bg=COULEURS["fond"])
    cadre.pack(expand=True)

    tk.Label(cadre, text="Qui joue ?", font=POLICES["sous_titre"],
             bg=COULEURS["fond"], fg=COULEURS["primaire"]).pack(pady=(40, 20))

    joueurs_existants = liste_joueurs()

    tk.Label(cadre, text="Joueur 1", font=POLICES["bouton"],
             bg=COULEURS["fond"], fg=COULEURS["texte"]).pack()
    combo1 = ttk.Combobox(cadre, values=joueurs_existants,
                          font=POLICES["normal"], width=25)
    combo1.pack(pady=5)

    combo2 = None
    if mode == "JcJ":
        tk.Label(cadre, text="Joueur 2", font=POLICES["bouton"],
                 bg=COULEURS["fond"], fg=COULEURS["texte"]).pack(pady=(15, 0))
        combo2 = ttk.Combobox(cadre, values=joueurs_existants,
                              font=POLICES["normal"], width=25)
        combo2.pack(pady=5)

    tk.Label(cadre, text="(Choisir dans la liste ou taper un nouveau nom)",
             font=POLICES["petit"], bg=COULEURS["fond"],
             fg=COULEURS["texte_clair"]).pack(pady=5)

    def valider():
        global noms_joueurs
        nom1 = combo1.get().strip()
        if not nom1:
            messagebox.showwarning("Erreur", "Entrez un nom !")
            return
        creer_joueur(nom1)

        if mode == "JcJ":
            nom2 = combo2.get().strip()
            if not nom2:
                messagebox.showwarning("Erreur", "Entrez les deux noms !")
                return
            if nom1 == nom2:
                messagebox.showwarning("Erreur", "Noms identiques !")
                return
            creer_joueur(nom2)
            noms_joueurs = [nom1, nom2]
        else:
            noms_joueurs = [nom1, "IA"]

        afficher_config_piles()

    bouton_principal(cadre, "Continuer", valider).pack(pady=20)
    bouton_outline(cadre, "← Retour", afficher_menu, largeur=20).pack()


# ─── ÉCRAN 5 : Configuration des piles ─────────────────────
def afficher_config_piles():
    vider_fenetre()
    cadre = tk.Frame(fenetre, bg=COULEURS["fond"])
    cadre.pack(expand=True)

    tk.Label(cadre, text="Configuration des piles",
             font=POLICES["sous_titre"], bg=COULEURS["fond"],
             fg=COULEURS["primaire"]).pack(pady=(30, 10))

    tk.Label(cadre, text="Choisis ta configuration",
             font=POLICES["normal"], bg=COULEURS["fond"],
             fg=COULEURS["texte_clair"]).pack(pady=(0, 20))

    def demarrer_avec_config(config):
        global piles, piles_init, tour, debut_partie
        piles = config[:]
        piles_init = config[:]
        tour = 0
        debut_partie = time.time()
        afficher_plateau()

    configs = [
        ("Classique (3, 5, 7)",   [3, 5, 7]),
        ("Court (1, 3, 5)",       [1, 3, 5]),
        ("Long (5, 7, 9)",        [5, 7, 9]),
        ("4 piles (1, 3, 5, 7)",  [1, 3, 5, 7]),
    ]

    for libelle, conf in configs:
        bouton_principal(cadre, libelle,
                         lambda c=conf: demarrer_avec_config(c),
                         largeur=30).pack(pady=4)

    tk.Label(cadre, text="ou configuration perso (ex: 2,4,6) :",
             font=POLICES["petit"], bg=COULEURS["fond"],
             fg=COULEURS["texte_clair"]).pack(pady=(15, 5))

    entree = tk.Entry(cadre, font=POLICES["normal"], width=20, justify="center")
    entree.pack(pady=5)

    def valider_perso():
        try:
            txt = entree.get().strip()
            config = [int(x) for x in txt.split(",")]
            if any(x < 1 for x in config) or len(config) < 2:
                raise ValueError
            demarrer_avec_config(config)
        except ValueError:
            messagebox.showerror("Erreur",
                "Entrez au moins 2 nombres positifs séparés par des virgules.")

    bouton_secondaire(cadre, "Démarrer perso", valider_perso, largeur=20).pack(pady=5)
    bouton_outline(cadre, "← Retour", afficher_menu, largeur=20).pack(pady=10)


# ─── ÉCRAN 6 : Plateau de jeu ──────────────────────────────
def afficher_plateau():
    global pile_choisie, cadre_action
    pile_choisie = None
    vider_fenetre()

    haut = tk.Frame(fenetre, bg=COULEURS["fond"])
    haut.pack(fill="x", pady=(20, 10))

    joueur_actuel = noms_joueurs[tour % 2]
    badge = tk.Frame(haut, bg=COULEURS["fond_carte"], padx=20, pady=8)
    badge.pack()
    tk.Label(badge, text=f"Tour de {joueur_actuel}",
             font=POLICES["bouton"], bg=COULEURS["fond_carte"],
             fg=COULEURS["primaire"]).pack()

    # Plateau vert (comme l'image du PDF)
    cadre_plateau = tk.Frame(fenetre, bg="#0a4d2e", bd=4, relief="ridge")
    cadre_plateau.pack(pady=20, padx=40)

    cadre_piles = tk.Frame(cadre_plateau, bg="#0a4d2e", padx=20, pady=20)
    cadre_piles.pack()

    img_match = charger_image(IMG_OBJET, taille=(28, 75))

    for i in range(len(piles)):
        cadre = tk.Frame(cadre_piles, bg="#0a4d2e")
        cadre.pack(side="left", padx=12)

        tk.Label(cadre, text=f"Pile {i+1}", font=POLICES["normal"],
                 bg="#0a4d2e", fg="white").pack()

        hauteur = max(piles_init) * 28 + 30
        canvas = tk.Canvas(cadre, width=120, height=hauteur,
                           bg="#0a4d2e", highlightthickness=0)
        canvas.pack(pady=5)

        nb = piles[i]
        if nb > 0 and img_match:
            largeur_canvas = 120
            espacement = 10
            largeur_totale = (nb - 1) * espacement
            x_depart = (largeur_canvas - largeur_totale) // 2

            for j in range(nb):
                x = x_depart + j * espacement
                y = hauteur - 5
                canvas.create_image(x, y, image=img_match, anchor="s")
        elif nb == 0:
            canvas.create_text(60, hauteur // 2, text="(vide)",
                               fill="#cccccc",
                               font=POLICES["petit"])

        tk.Label(cadre, text=str(piles[i]),
                 font=POLICES["grand_chiffre"],
                 bg="#0a4d2e", fg="white").pack()

        btn = tk.Button(cadre, text="Choisir",
                        font=POLICES["petit"],
                        bg=COULEURS["primaire"] if piles[i] > 0 else "#444444",
                        fg="white",
                        bd=0, cursor="hand2", width=10,
                        state="normal" if piles[i] > 0 else "disabled",
                        command=lambda idx=i: choisir_pile(idx))
        btn.pack(pady=5)

    cadre_action = tk.Frame(fenetre, bg=COULEURS["fond"])
    cadre_action.pack(fill="x", pady=20)

    tk.Label(cadre_action, text="Sélectionne une pile pour jouer",
             font=POLICES["normal"], bg=COULEURS["fond"],
             fg=COULEURS["texte_clair"]).pack()

    if mode == "JcIA" and tour % 2 == 1:
        for w in cadre_action.winfo_children():
            w.destroy()
        tk.Label(cadre_action, text="L'IA réfléchit...",
                 font=POLICES["bouton"], bg=COULEURS["fond"],
                 fg=COULEURS["primaire"]).pack()
        fenetre.after(1200, jouer_tour_ia)


def choisir_pile(index):
    global pile_choisie
    jouer_son(SON_CLIC)
    pile_choisie = index

    for w in cadre_action.winfo_children():
        w.destroy()

    tk.Label(cadre_action,
             text=f"Combien d'objets retirer de la pile {index+1} ?",
             font=POLICES["bouton"], bg=COULEURS["fond"],
             fg=COULEURS["primaire"]).pack(pady=5)

    sous = tk.Frame(cadre_action, bg=COULEURS["fond"])
    sous.pack(pady=5)

    for n in range(1, piles[index] + 1):
        tk.Button(sous, text=str(n), font=POLICES["bouton"],
                  bg=COULEURS["fond_carte"], fg=COULEURS["primaire"],
                  bd=2, relief="solid", cursor="hand2",
                  width=3, height=1,
                  command=lambda nb=n: jouer_coup(index, nb)).pack(side="left", padx=3)


def jouer_coup(i, nb):
    global piles, tour
    piles[i] -= nb
    tour += 1

    if sum(piles) == 0:
        fin_partie()
    else:
        afficher_plateau()


def jouer_tour_ia():
    i, nb = jouer_ia(piles, niveau_ia)
    jouer_coup(i, nb)


# ─── ÉCRAN 7 : Fin de partie ───────────────────────────────
def fin_partie():
    gagnant = noms_joueurs[(tour - 1) % 2]
    perdant = noms_joueurs[tour % 2]
    duree = int(time.time() - debut_partie)

    sauvegarder_partie(mode, niveau_ia, piles_init, gagnant, perdant, duree)
    jouer_son(SON_VICTOIRE)

    vider_fenetre()

    cadre = tk.Frame(fenetre, bg=COULEURS["fond"])
    cadre.pack(expand=True, fill="both")

    tk.Label(cadre, text="Fin de la partie",
             font=POLICES["titre"], bg=COULEURS["fond"],
             fg=COULEURS["primaire"]).pack(pady=(20, 10))

    # ── Deux cartes : gagnant + perdant ──
    cadre_resultats = tk.Frame(cadre, bg=COULEURS["fond"])
    cadre_resultats.pack(pady=10)

    # Carte gagnant (Gold)
    carte_g = tk.Frame(cadre_resultats, bg=COULEURS["fond_carte"],
                       padx=20, pady=10, bd=2, relief="solid")
    carte_g.pack(side="left", padx=12)
    carte_g.config(highlightbackground="#FFD700", highlightthickness=2)

    img_gold = charger_image(IMG_GOLD, taille=(80, 80))
    if img_gold:
        tk.Label(carte_g, image=img_gold, bg=COULEURS["fond_carte"]).pack()
    tk.Label(carte_g, text="GAGNANT", font=POLICES["petit"],
             bg=COULEURS["fond_carte"], fg=COULEURS["texte_clair"]).pack()
    tk.Label(carte_g, text=gagnant, font=POLICES["sous_titre"],
             bg=COULEURS["fond_carte"], fg=COULEURS["succes"]).pack(pady=(2, 0))

    # Carte perdant (Silver)
    carte_p = tk.Frame(cadre_resultats, bg=COULEURS["fond_carte"],
                       padx=20, pady=10, bd=2, relief="solid")
    carte_p.pack(side="left", padx=12)
    carte_p.config(highlightbackground="#C0C0C0", highlightthickness=2)

    img_silver = charger_image(IMG_SILVER, taille=(80, 80))
    if img_silver:
        tk.Label(carte_p, image=img_silver, bg=COULEURS["fond_carte"]).pack()
    tk.Label(carte_p, text="2ÈME PLACE", font=POLICES["petit"],
             bg=COULEURS["fond_carte"], fg=COULEURS["texte_clair"]).pack()
    tk.Label(carte_p, text=perdant, font=POLICES["sous_titre"],
             bg=COULEURS["fond_carte"], fg=COULEURS["texte_clair"]).pack(pady=(2, 0))

    # ── Infos de la partie ──
    info = tk.Frame(cadre, bg=COULEURS["fond_carte"], padx=25, pady=10)
    info.pack(pady=15)

    tk.Label(info, text=f"Durée : {duree} secondes",
             font=POLICES["normal"], bg=COULEURS["fond_carte"]).pack()

    mode_lisible = "Joueur vs Joueur" if mode == "JcJ" else "Joueur vs IA"
    tk.Label(info, text=f"Mode : {mode_lisible}",
             font=POLICES["normal"], bg=COULEURS["fond_carte"]).pack()

    if mode == "JcIA" and niveau_ia:
        noms_niveaux = {1: "Débutant", 2: "Intermédiaire",
                        3: "Avancé", 4: "Expert"}
        tk.Label(info, text=f"Niveau IA : {niveau_ia} - {noms_niveaux[niveau_ia]}",
                 font=POLICES["normal"], bg=COULEURS["fond_carte"]).pack()

    tk.Label(info, text=f"Configuration : {piles_init}",
             font=POLICES["normal"], bg=COULEURS["fond_carte"]).pack()

    # ── Boutons ──
    bouton_principal(cadre, "Rejouer", afficher_config_piles).pack(pady=(15, 5))
    bouton_outline(cadre, "Menu principal", afficher_menu).pack(pady=(0, 20))


# ─── ÉCRAN 8 : Statistiques ────────────────────────────────
def afficher_stats():
    arreter_son()
    vider_fenetre()

    # ── Bouton retour en haut (toujours visible) ──
    cadre_haut = tk.Frame(fenetre, bg=COULEURS["fond"])
    cadre_haut.pack(fill="x", padx=20, pady=10)

    tk.Button(cadre_haut, text="← Retour", font=POLICES["normal"],
              bg=COULEURS["fond_carte"], fg=COULEURS["primaire"],
              bd=2, relief="solid", cursor="hand2",
              width=12, command=afficher_menu).pack(side="left")

    tk.Label(cadre_haut, text="Statistiques",
             font=POLICES["titre"], bg=COULEURS["fond"],
             fg=COULEURS["primaire"]).pack(side="left", padx=(150, 0))

    # ── Zone scrollable ──
    contenu = creer_zone_scrollable(fenetre)

    # Cartes globales
    globales = get_stats_globales()
    cadre_g = tk.Frame(contenu, bg=COULEURS["fond"])
    cadre_g.pack(pady=10)

    for libelle, valeur in [
        ("Parties totales", globales["total"]),
        ("Temps moyen",     f"{globales['moyenne']}s"),
    ]:
        carte = tk.Frame(cadre_g, bg=COULEURS["fond_carte"], padx=20, pady=10)
        carte.pack(side="left", padx=8)
        tk.Label(carte, text=str(valeur), font=POLICES["grand_chiffre"],
                 bg=COULEURS["fond_carte"], fg=COULEURS["primaire"]).pack()
        tk.Label(carte, text=libelle, font=POLICES["petit"],
                 bg=COULEURS["fond_carte"], fg=COULEURS["texte_clair"]).pack()

    # Titre classement
    tk.Label(contenu, text="Classement", font=POLICES["sous_titre"],
             bg=COULEURS["fond"], fg=COULEURS["texte"]).pack(pady=(15, 5))

    stats = get_statistiques()
    if not stats:
        tk.Label(contenu, text="Aucune partie enregistrée.",
                 font=POLICES["normal"], bg=COULEURS["fond"],
                 fg=COULEURS["texte_clair"]).pack(pady=10)
    else:
        cadre_tab = tk.Frame(contenu, bg=COULEURS["fond_carte"])
        cadre_tab.pack(padx=30)

        entetes = ["Rang", "Joueur", "Victoires", "Défaites", "Parties", "Taux"]
        for col, txt in enumerate(entetes):
            tk.Label(cadre_tab, text=txt, width=10,
                     font=POLICES["bouton"], bg=COULEURS["primaire"],
                     fg="white", padx=5, pady=4).grid(row=0, column=col, padx=1, pady=1)

        for ligne, (nom, v, d, p) in enumerate(stats, start=1):
            taux = f"{(v/p*100):.0f}%" if p > 0 else "0%"
            valeurs = [f"#{ligne}", nom, v, d, p, taux]
            for col, val in enumerate(valeurs):
                tk.Label(cadre_tab, text=val, width=10,
                         font=POLICES["normal"],
                         bg=COULEURS["fond_carte"], fg=COULEURS["texte"],
                         padx=5, pady=4).grid(row=ligne, column=col, padx=1, pady=1)

    # Boutons graphiques
    cadre_btn = tk.Frame(contenu, bg=COULEURS["fond"])
    cadre_btn.pack(pady=10)

    tk.Button(cadre_btn, text="Classement", font=POLICES["normal"],
              bg=COULEURS["primaire"], fg="white", bd=0,
              padx=10, pady=5, cursor="hand2",
              command=lambda: changer_graphique("classement")).pack(side="left", padx=4)

    tk.Button(cadre_btn, text="Parties par niveau", font=POLICES["normal"],
              bg=COULEURS["primaire"], fg="white", bd=0,
              padx=10, pady=5, cursor="hand2",
              command=lambda: changer_graphique("niveau")).pack(side="left", padx=4)

    tk.Label(cadre_btn, text=" | Évolution :", font=POLICES["normal"],
             bg=COULEURS["fond"], fg=COULEURS["texte_clair"]).pack(side="left", padx=4)

    combo_joueur = ttk.Combobox(cadre_btn, values=liste_joueurs(),
                                 font=POLICES["normal"], width=12)
    combo_joueur.pack(side="left", padx=4)

    def afficher_evo():
        global joueur_evolution, graphique_actif
        nom = combo_joueur.get().strip()
        if nom:
            joueur_evolution = nom
            graphique_actif = "evolution"
            afficher_graphique_dans_cadre()

    tk.Button(cadre_btn, text="Afficher", font=POLICES["normal"],
              bg=COULEURS["secondaire"], fg=COULEURS["primaire_fonce"], bd=0,
              padx=8, pady=5, cursor="hand2",
              command=afficher_evo).pack(side="left", padx=4)

    # Graphique
    global cadre_graph
    cadre_graph = tk.Frame(contenu, bg=COULEURS["fond_carte"], height=400)
    cadre_graph.pack(pady=10, padx=20, fill="x")
    cadre_graph.pack_propagate(False)

    afficher_graphique_dans_cadre()

def afficher_graphique_dans_cadre():
    for w in cadre_graph.winfo_children():
        w.destroy()

    if graphique_actif == "classement":
        fig = figure_classement()
    elif graphique_actif == "niveau":
        fig = figure_parties_par_niveau()
    elif graphique_actif == "evolution":
        fig = figure_evolution(joueur_evolution)
    else:
        fig = figure_classement()

    canvas = FigureCanvasTkAgg(fig, master=cadre_graph)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)


def changer_graphique(nom):
    global graphique_actif
    graphique_actif = nom
    afficher_graphique_dans_cadre()


# ─── ÉCRAN 9 : Historique ──────────────────────────────────
def afficher_historique():
    arreter_son()
    vider_fenetre()

    # Bouton retour en haut
    cadre_haut = tk.Frame(fenetre, bg=COULEURS["fond"])
    cadre_haut.pack(fill="x", padx=20, pady=10)

    tk.Button(cadre_haut, text="← Retour", font=POLICES["normal"],
              bg=COULEURS["fond_carte"], fg=COULEURS["primaire"],
              bd=2, relief="solid", cursor="hand2",
              width=12, command=afficher_menu).pack(side="left")

    tk.Label(cadre_haut, text="Historique des parties",
             font=POLICES["titre"], bg=COULEURS["fond"],
             fg=COULEURS["primaire"]).pack(side="left", padx=(80, 0))

    # Zone scrollable
    contenu = creer_zone_scrollable(fenetre)

    historique = get_historique(limite=50)  # plus de parties affichées

    if not historique:
        tk.Label(contenu, text="Aucune partie jouée pour l'instant.",
                 font=POLICES["normal"], bg=COULEURS["fond"],
                 fg=COULEURS["texte_clair"]).pack(pady=30)
    else:
        cadre = tk.Frame(contenu, bg=COULEURS["fond_carte"])
        cadre.pack(padx=20, pady=15)

        entetes = ["Date", "Mode", "Niv.", "Piles", "Gagnant", "Perdant", "Durée"]
        for col, txt in enumerate(entetes):
            tk.Label(cadre, text=txt, font=POLICES["bouton"],
                     bg=COULEURS["primaire"], fg="white",
                     padx=8, pady=5, width=10).grid(row=0, column=col, padx=1, pady=1)

        for ligne, partie in enumerate(historique, start=1):
            date, m, n, p_init, g, perd, duree = partie
            date_str = date.strftime("%d/%m %H:%M") if date else "?"
            niveau_str = str(n) if n else "-"
            valeurs = [date_str, m, niveau_str, p_init, g, perd, f"{duree}s"]
            for col, val in enumerate(valeurs):
                tk.Label(cadre, text=str(val), font=POLICES["petit"],
                         bg=COULEURS["fond_carte"], fg=COULEURS["texte"],
                         padx=8, pady=5, width=10).grid(row=ligne, column=col, padx=1, pady=1)


# ─── POINT D'ENTRÉE ────────────────────────────────────────
def lancer_application():
    global fenetre
    fenetre = tk.Tk()
    fenetre.title("Jeu de Nim")
    fenetre.geometry("900x800")
    fenetre.configure(bg=COULEURS["fond"])
    fenetre.resizable(False, False)
    afficher_menu()
    fenetre.mainloop()


if __name__ == "__main__":
    lancer_application()