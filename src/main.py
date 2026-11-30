'''
main.py - Point d'entrée de WORD HUNTER.
Étape 1: une fenêtre,la boucle de jeu,la bascule de thème claire/sombre.
les constantes déménageront dans config.py à nlèétape 2.

Lancement depuis la racine du projet:
python src/main.py
'''
import sys
import pygame

#-----------------------------------------------
# Contantes
#--------------------------------------------------
WIDTH,HEIGHT=1000,720   # taille de l'ecran
FPS=60  #  Nombre maximal d'images par seconde
WINDOW_TITLE="WORD HUNTER"  #texte affiché dans la barre de titre

# Un thème associe un RÔLE (fond, texte…) à une couleur (Rouge, Vert, Bleu) entre 0 et 255.
# Le code de dessin demande toujours un rôle, jamais une couleur précise :
# c'est ce qui rend la bascule de thème triviale.
THEMES = {
    "light": {
        "background": (245, 244, 239),
        "text": (25, 25, 30),
        "text_secondary": (110, 110, 120),
    },
    "dark": {
        "background": (18, 18, 24),
        "text": (235, 235, 235),
        "text_secondary": (150, 150, 160),
    },
}

#--------------------------------------------------------------------------
# FONCTIONS UTILITAIRES
#---------------------------------------------------------------------------
def draw_centered_text(surface,font,text,color,center):
    """
    Dessine 'text' sur 'surface', centré sur le point (tuple x,y).
    
    surface: la Surface ou dessiner (en général l'écran)
    font: un objet pygamefontFont
    color: tuple (R,V,B)
    """
    image=font.render(text,True,color) # transforme le texte en image; True=bords lissés
    rect=image.get_rect(center=center) # rectangle de la taille de l'image, centré sur écran
    surface.blit(image,rect)      #colle l'image sur la surface à lèemplacement du rectangle

def toggle_theme(current_theme):
    """ Renvoie le nom de l'autre thème :'light'->'dark' et 'dark' -> 'light'
    """
    return "dark" if current_theme=="light" else "light"

#---------------------------------------------------------------------------------------------
# PROGRAMME PRINCIPAL
#----------------------------------------------------------------------------------
def main():
    """Initialise Pygame, fait tourner la boucle de jeu puis ferme proprement."""
    #--1. Initialisation--
    pygame.init() #demarre le module pygame
    screen=pygame.display.set_mode((WIDTH,HEIGHT))  # ouvre la fenêtre ; `screen` est la Surface à dessiner
    pygame.display.set_caption(WINDOW_TITLE)   # titre de la fenêtre
    clock=pygame.time.Clock()               # horloge qui régule la vitesse de la boucle

    # Polices créées UNE SEULE FOIS, avant la boucle (les créer à chaque image serait très lent).
    # None = police par défaut fournie avec Pygame ; le nombre est la taille.
    title_font=pygame.font.Font(None,120)
    subtitle_font=pygame.font.Font(None,32)
    small_font=pygame.font.Font(None,24)

    current_theme="light" # on stocke le NOM du thème, pas le dictionnaire de couleurs
    running=True        # la boucle tourne tant que cette variable vaut True
    # --2. Boucle de jeu ---
    while running:
        # 2a. ÉCOUTER: on traite tous les évènements arrivés depuis lèimage précédente
        for event in pygame.event.get():
            if event.type== pygame.QUIT:
                runnimg= False
            elif event.type== pygame.KEYDOWN:
                if event.key== pygame.K_ESCAPE:
                    running=False
                elif event.key==pygame.K_t and event.mod & pygame.KMOD_CTRL:
                    current_theme=toggle_theme(current_theme)

        # 2b. Mettre à jour

        # 2.c. Dessiner: on repart d'un écran vide à chaque image
        colors=THEMES[current_theme]
        screen.fill(colors["background"])

        center_x=WIDTH // 2
        title_y = HEIGHT //3
        draw_centered_text(screen,title_font,"WORD HUNTER",colors["text"],(center_x,title_y))
        draw_centered_text(
            screen,
            subtitle_font,
            "Appuie sur CTRL+T pour changer le thème · Échap pour quitter",
            colors["text_secondary"],
            (center_x,title_y+90)
        )
        # Compteur d'images par seconde en haut à gauche.
        # :.0f = nombre à virgule affiché sans décimale
        fps_image=small_font.render(f"{clock.get_fps():.0f} FPS",True, colors["text_secondary"])
        screen.blit(fps_image,(12,12))

        pygame.display.flip()
        clock.tick(FPS)

    # --- 3. Fermeture ---
    pygame.quit()
    sys.exit()

if __name__=="__main__":
    main()


        