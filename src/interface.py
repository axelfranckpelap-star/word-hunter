"""
interface.py - Tout l'affichage Pygame de WORD HUNTER.

Contenu (étape 2):
    UIContent : état partagé de l'interface(thème,langue,polices)
    Button    :bouton cliquable générique
    LanguageButton,ThemeButton:boutons spécialisés
    Screen     : classe de base de tout les écrans
    HomeScreen  :écran d'accueil
    App         :la fenètre et la boucle de jeu

Règle : aucune règle du jeu ici. Ce module affiche et transmet les clics.
"""

import math

import pygame

import config

#===============================================================================
# CONTEXTE PARTAGÉ
#===============================================================================
class UIContext:
    """Regroupe ce que tous les écrans partagent:thème,langue et polices
    """
    def __init__(self):
        self.theme_name=config.DEFAULT_THEME
        self.language=config.DEFAULT_LANGUAGE
        # Dictionnaire en compréhension : une police par usage, créée une seule fois.
        self.fonts={name:pygame.font.Font(None,size) for name,size in config.FONT_SIZES.items()}

    @property
    def colors(self):
        """Couleurs su th\me actif. @property : s'utilise comme un attribut (ctx.colors)."""
        return config.THEMES[self.theme_name]
    def t(self,key,**values):
        """Raccourci de traduction : ctx.t("play") → "Jouer" ou "Play"."""
        return config.get_text(self.language,key,**values)
    def toggle_theme(self):
        """Passe du thème clair au sombre et inversement."""
        self.theme_name = "dark" if self.theme_name == "light" else "light"
    def toggle_language(self):
        """Passe à la langue suivante de config.LANGUAGES (fr → en → fr…)."""
        index = config.LANGUAGES.index(self.language)
        self.language = config.LANGUAGES[(index + 1) % len(config.LANGUAGES)]


# ========================================================================================================
# FONCTIONS DE DESSIN
# ==================================================================================================================
def draw_text(surface, font, text, color, **position):
    """
    Dessine 'text' positionné par un argument nommé Rect, par exemple:
        draw_text(screen,font,ÈBonjourÈ,couleur,center=(500,300))
        draw_text(screen,font,'v0.2',couleur,bottomright(990,710))
    """
    image=font.render(text,True,color)
    rect=image.get_rect(**position)
    surface.blit(image,rect)
    return rect

def draw_letter_tile(surface, font, letter, rect, fill_color):
    """ Dessine une case colorée contenant une lettre (réutilisée pour la grille de jeu ). """
    pygame.draw.rect(surface,fill_color,rect,border_radius=10)
    draw_text(surface, font,letter,config.LETTER_TEXT_COLOR,center=rect.center)

# ===================================================================================================================
# BOUTONS
# ===================================================================================================================
class Button:
    """
    Bouton rectangulaire cliquable.

    text_key : clé de traduction (le texte suit automatiquement la langue)
    rect     : pygame.Rect donnant position et taille
    on_click : fonction appelée, sans argument, lors d'un clic gauche
    primary  : True pour le bouton principal (couleur d'accent)
    """
    def __init__(self, text_key, rect, on_click, primary=False):
        self.text_key=text_key
        self.rect=rect
        self.on_click=on_click
        self.primary=primary

    def is_hovered(self):
        """True si la souris est au-dessus du bouton."""
        return self.rect.collidepoint(pygame.mouse.get_pos())

    def handle_event(self,event):
        """Déclenche on_click si l'événement est un clic gauche sur le bouton. Renvoie True si traité."""
        if (
            event.type==pygame.MOUSEBUTTONDOWN
            and event.button==1
            and self.rect.collidepoint(event.pos)
        ):
            self.on_click()
            return True
        return False
    def get_label(self,ctx):
        """Texte affiché. Les sous-classes peuvent le redéfinir."""
        return ctx.t(self.text_key)

    def get_colors(self,ctx):
        """Renvoie (couleur de fond, couleur du texte) selon le style et le survol."""
        c=ctx.colors
        if self.primary:
            return (c["accent_hover"] if self.is_hovered() else c["accent"]),c["accent_text"]
        return (c["button_hover"] if self.is_hovered() else c["button"]), c["button_text"]

    def draw(self, surface,ctx):
        """Dessine le fond puis le contenu du bouton."""
        background, foreground=self.get_colors(ctx)
        pygame.draw.rect(surface,background,self.rect,border_radius=12)
        self.draw_content(surface,ctx,background,foreground)

    def draw_content(self,surface,ctx,background,foreground):
        """Contenu du bouton : le texte centré. Redéfini par ThemeButton pour dessiner une icône."""
        draw_text(surface,ctx.fonts["button"],self.get_label(ctx),foreground,center=self.rect.center)

class LanguageButton(Button):
    """ Bouton qui affiche la langur courante (« FR » ou « EN »)."""
    def get_label(self,ctx):
        return ctx.language.upper()

class ThemeButton(Button):
    """Bouton qui dessine un soleil (thème clair) ou une lune (thème sombre)."""

    def draw_content(self, surface, ctx, background, foreground):
        cx,cy=self.rect.center
        color=ctx.colors["icon"]
        if ctx.theme_name=="light":
            # Soleil : un disque et 8 rayons répartis AUTOUR DE 45°
            pygame.draw.circle(surface,color,(cx,cy),7)
            for i in range(8):
                angle=math.radians(i*45)
                start=(cx+11*math.cos(angle),cy+11*math.sin(angle))
                end=(cx+15*math.cos(angle),cy+15*math.sin(angle))
                pygame.draw.line(surface,color,start,end,3)
        else:
             # Lune : un disque, puis un second disque de la couleur du fond qui « croque » le premier.
             pygame.draw.circle(surface,color,(cx,cy),12)
             pygame.draw.circle(surface,background,(cx+6,cy-4),10)

# =====================================================================================================================
# ÉCRANS
# ==================================================================================================================================
class Screen:
    """
    Classe de base de tous les écrans.

    Chaque écran possède une liste de boutons ; la base se charge de leur transmettre
    les événements et de les dessiner. Les sous-classes ajoutent leur propre contenu.
    """

    def __init__(self,app):
        self.app=app
        self.ctx=app.ctx
        self.buttons=[]

    def handle_event(self,event):
        """Transmet l'événement aux boutons ; s'arrête au premier qui le traite."""
        for button in self.buttons:
             if button.handle_event(event):
                 return True
        return False

    def update(self,dt):
        """Mise à jour de l'état ; dt = secondes écoulées depuis l'image précédente."""

    def draw(self,surface):
        """Dessine le fond et les boutons. Les sous-classes appellent super().draw() puis ajoutent le reste."""
        surface.fill(self.ctx.colors["background"])
        for button in self.buttons:
            button.draw(surface, self.ctx)

    def is_hovering_button(self):
        """True si la souris survole au moins un bouton de l'écran."""
        return any( button.is_hovered() for button in self.buttons)


class HomeScreen(Screen):
    """Écran d'accueil : logo, slogan, menu principal, réglages thème/langue."""
    MESSAGE_DURATION=2.5 # secondes d'affichage du message « bientôt disponible »

    def __init__(self, app):
        super().__init__(app)
        self.message_key=None
        self.message_step=0
        self.message_timer=0.0
        self._build_buttons()

    def _build_buttons(self):
        """Crée les boutons du menu, centrés horizontalement et empilés verticalement."""
        center_x=config.WIDTH//2
        width,height,gap=320,58,16
        top=390
        menu=[
            ("play", lambda: self.show_coming_soon(6), True),
            ("leaderboard", lambda: self.show_coming_soon(10), False),
            ("stats", lambda: self.show_coming_soon(11), False),
            ("quit", self.app.quit, False),
        ]
        for i, (key,action,primary) in enumerate(menu):
            rect=pygame.Rect(0,0,width,height)
            rect.center=(center_x, top +i*(height + gap))
            self.buttons.append(Button(key,rect,action,primary))

        # Réglages en haut à droite : langue puis thème.
        self.buttons.append(LanguageButton("", pygame.Rect(config.WIDTH - 136, 20, 56, 48), self.ctx.toggle_language))
        self.buttons.append(ThemeButton("", pygame.Rect(config.WIDTH - 68, 20, 48, 48), self.ctx.toggle_theme))

    def show_coming_soon(self,step):
        """Affiche temporairement « Bientôt disponible (étape n) »."""
        self.message_key = "coming_soon"
        self.message_step = step
        self.message_timer = self.MESSAGE_DURATION

    def handle_event(self, event):
        if super().handle_event(event):          # d'abord les boutons
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.quit()
            return True
        return False

    def update(self, dt):
        if self.message_timer > 0:
            self.message_timer -= dt             # le minuteur décroît du temps réellement écoulé
            if self.message_timer <= 0:
                self.message_key = None

    def draw(self, surface):
        super().draw(surface)                    # fond + boutons
        self._draw_logo(surface)
        c, f = self.ctx.colors, self.ctx.fonts
        center_x = config.WIDTH // 2
        draw_text(surface, f["body"], self.ctx.t("tagline"), c["text_secondary"], center=(center_x, 305))
        if self.message_key:
            draw_text(surface, f["body"], self.ctx.t(self.message_key, step=self.message_step),
                      c["accent"], center=(center_x, 670))
        draw_text(surface, f["small"], self.ctx.t("shortcuts"), c["text_secondary"],
                  bottomleft=(20, config.HEIGHT - 16))

    def _draw_logo(self, surface):
        """Logo : « WORD » en cases colorées façon Wordle, « HUNTER » en grand dessous."""
        size, gap = 74, 10
        letters = [("W", "correct"), ("O", "present"), ("R", "correct"), ("D", "absent")]
        total_width = len(letters) * size + (len(letters) - 1) * gap
        x = (config.WIDTH - total_width) // 2
        for i, (letter, state) in enumerate(letters):
            rect = pygame.Rect(x + i * (size + gap), 90, size, size)
            draw_letter_tile(surface, self.ctx.fonts["tile"], letter, rect, config.LETTER_COLORS[state])
        draw_text(surface, self.ctx.fonts["logo"], "HUNTER", self.ctx.colors["text"],
                  center=(config.WIDTH // 2, 228))


# ===========================================================================
# APPLICATION
# ===========================================================================
class App:
    """La fenêtre, l'écran affiché et la boucle de jeu."""

    def __init__(self):
        pygame.init()
        self.display = pygame.display.set_mode((config.WIDTH, config.HEIGHT))
        pygame.display.set_caption(config.WINDOW_TITLE)
        self.clock = pygame.time.Clock()
        self.ctx = UIContext()                   # après pygame.init() : les polices en ont besoin
        self.running = True
        self.hand_cursor = False                 # True quand le curseur est en forme de main
        self.current_screen = HomeScreen(self)

    def change_screen(self, screen):
        """Remplace l'écran affiché (servira dès qu'on aura plusieurs écrans)."""
        self.current_screen = screen

    def quit(self):
        """Demande l'arrêt de la boucle à la fin de l'image en cours."""
        self.running = False

    def handle_global_shortcuts(self, event):
        """Raccourcis valables sur tous les écrans. Renvoie True si l'événement est traité."""
        if event.type != pygame.KEYDOWN or not event.mod & pygame.KMOD_CTRL:
            return False
        if event.key == pygame.K_t:
            self.ctx.toggle_theme()
            return True
        if event.key == pygame.K_l:
            self.ctx.toggle_language()
            return True
        return False

    def update_cursor(self):
        """Curseur « main » au survol d'un bouton, flèche sinon (changé seulement si nécessaire)."""
        hovering = self.current_screen.is_hovering_button()
        if hovering != self.hand_cursor:
            self.hand_cursor = hovering
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if hovering else pygame.SYSTEM_CURSOR_ARROW)

    def run(self):
        """Boucle de jeu : écouter → mettre à jour → dessiner, FPS fois par seconde."""
        while self.running:
            dt = self.clock.tick(config.FPS) / 1000      # millisecondes → secondes
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                elif not self.handle_global_shortcuts(event):
                    self.current_screen.handle_event(event)
            self.current_screen.update(dt)
            self.current_screen.draw(self.display)
            self.update_cursor()
            pygame.display.flip()
        pygame.quit()
    


        

        