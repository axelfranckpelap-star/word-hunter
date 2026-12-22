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
from pathlib import Path

import pygame

import config
from game import WON, Game
from game_logic import GuessError
from word_manager import NoWordAvailableError, WordManager, normalize_word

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
        """Couleurs su thème actif. @property : s'utilise comme un attribut (ctx.colors)."""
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

class KeyButton(Button):
    """
    Touche du clavier à l'écran.

    label     : la lettre affichée, ou une clé de traduction si translate=True ("enter", "delete")
    get_state : fonction sans argument qui renvoie l'état de la lettre ("G", "Y", "R" ou None)
    """

    def __init__(self, label, rect, on_click, get_state=None, translate=False):
        super().__init__(label, rect, on_click)
        self.get_state = get_state
        self.translate = translate

    def get_label(self, ctx):
        return ctx.t(self.text_key) if self.translate else self.text_key

    def get_colors(self, ctx):
        state = self.get_state() if self.get_state else None
        if state:
            return config.LETTER_COLORS[state], config.LETTER_TEXT_COLOR
        return super().get_colors(ctx)

    def draw_content(self, surface, ctx, background, foreground):
        draw_text(surface, ctx.fonts["key"], self.get_label(ctx), foreground, center=self.rect.center)

# =====================================================================================================================
# ÉCRANS
# ==================================================================================================================================
class Screen:
    """
    Classe de base de tous les écrans.

    Gère ce qui est commun : les boutons, les réglages (langue/thème),
    un message temporaire et le retour à l'accueil.
    """

    allows_language_change = True    # False sur l'écran de jeu : on ne change pas de dictionnaire en pleine partie
    MESSAGE_DURATION = 2.5           # secondes d'affichage d'un message temporaire

    def __init__(self, app):
        self.app = app
        self.ctx = app.ctx
        self.buttons = []
        self.message_key = None      # clé de traduction du message affiché (None = aucun)
        self.message_values = {}     # valeurs à insérer dans le message
        self.message_timer = 0.0

    # ----- Outils partagés par tous les écrans ------------------------------
    def add_settings_buttons(self, language=True):
        """Ajoute en haut à droite le bouton de langue (si demandé) et celui du thème."""
        if language:
            self.buttons.append(LanguageButton("", pygame.Rect(config.WIDTH - 136, 20, 56, 48),
                                               self.ctx.toggle_language))
        self.buttons.append(ThemeButton("", pygame.Rect(config.WIDTH - 68, 20, 48, 48), self.ctx.toggle_theme))

    def go_home(self):
        """Revient à l'écran d'accueil."""
        self.app.change_screen(HomeScreen(self.app))

    def show_message(self, key, **values):
        """Affiche temporairement le texte `key` (traduit, avec ses valeurs)."""
        self.message_key = key
        self.message_values = values
        self.message_timer = self.MESSAGE_DURATION

    def draw_message(self, surface, center, color_role="accent"):
        """Dessine le message temporaire s'il y en a un."""
        if self.message_key:
            text = self.ctx.t(self.message_key, **self.message_values)
            draw_text(surface, self.ctx.fonts["body"], text, self.ctx.colors[color_role], center=center)

    # ----- Boucle : événements, mise à jour, dessin --------------------------
    def handle_event(self, event):
        """Transmet l'événement aux boutons ; s'arrête au premier qui le traite."""
        for button in self.buttons:
            if button.handle_event(event):
                return True
        return False

    def update(self, dt):
        """Fait disparaître le message temporaire une fois son temps écoulé."""
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message_key = None

    def draw(self, surface):
        """Dessine le fond et les boutons. Les sous-classes appellent super().draw() puis ajoutent le reste."""
        surface.fill(self.ctx.colors["background"])
        for button in self.buttons:
            button.draw(surface, self.ctx)

    def is_hovering_button(self):
        """True si la souris survole au moins un bouton de l'écran."""
        return any(button.is_hovered() for button in self.buttons)


class HomeScreen(Screen):
    """Écran d'accueil : logo, slogan, menu principal, réglages thème/langue."""

    def __init__(self, app):
        super().__init__(app)
        self._build_buttons()

    def _build_buttons(self):
        """Crée les boutons du menu, centrés horizontalement et empilés verticalement."""
        center_x = config.WIDTH // 2
        width, height, gap = 320, 58, 16
        top = 390
        menu = [
            ("play", lambda: self.app.change_screen(DifficultyScreen(self.app)), True),
            ("leaderboard", lambda: self.show_message("coming_soon", step=10), False),
            ("stats", lambda: self.show_message("coming_soon", step=11), False),
            ("quit", self.app.quit, False),
        ]
        for i, (key, action, primary) in enumerate(menu):
            rect = pygame.Rect(0, 0, width, height)
            rect.center = (center_x, top + i * (height + gap))
            self.buttons.append(Button(key, rect, action, primary))
        self.add_settings_buttons()

    def handle_event(self, event):
        if super().handle_event(event):
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.quit()
            return True
        return False

    def draw(self, surface):
        super().draw(surface)
        self._draw_logo(surface)
        c, f = self.ctx.colors, self.ctx.fonts
        center_x = config.WIDTH // 2
        draw_text(surface, f["body"], self.ctx.t("tagline"), c["text_secondary"], center=(center_x, 305))
        self.draw_message(surface, (center_x, 670))
        draw_text(surface, f["small"], self.ctx.t("shortcuts"), c["text_secondary"],
                  bottomleft=(20, config.HEIGHT - 16))

    def _draw_logo(self, surface):
        """Logo : « WORD » en cases colorées façon Wordle, « HUNTER » en grand dessous."""
        size, gap = 74, 10
        letters = [("W", config.CORRECT), ("O", config.PRESENT), ("R", config.CORRECT), ("D", config.ABSENT)]
        total_width = len(letters) * size + (len(letters) - 1) * gap
        x = (config.WIDTH - total_width) // 2
        for i, (letter, state) in enumerate(letters):
            rect = pygame.Rect(x + i * (size + gap), 90, size, size)
            draw_letter_tile(surface, self.ctx.fonts["tile"], letter, rect, config.LETTER_COLORS[state])
        draw_text(surface, self.ctx.fonts["logo"], "HUNTER", self.ctx.colors["text"],
                  center=(config.WIDTH // 2, 228))

class DifficultyScreen(Screen):
    """Choix de la difficulté, puis lancement d'une partie."""

    def __init__(self, app):
        super().__init__(app)
        center_x = config.WIDTH // 2
        width, height, gap = 320, 64, 18
        for i, difficulty in enumerate(config.DIFFICULTIES):
            rect = pygame.Rect(0, 0, width, height)
            rect.center = (center_x, 300 + i * (height + gap))
            # difficulty=difficulty fige la valeur courante dans la lambda (voir explications).
            self.buttons.append(Button(difficulty, rect, lambda difficulty=difficulty: self.start(difficulty)))
        self.buttons.append(Button("back", pygame.Rect(20, 20, 140, 48), self.go_home))
        self.add_settings_buttons()

    def start(self, difficulty):
        """Crée l'écran de jeu ; en cas de problème de dictionnaire, affiche un message au lieu de planter."""
        try:
            screen = GameScreen(self.app, difficulty)
        except NoWordAvailableError:
            self.show_message("no_word_available")
            return
        except FileNotFoundError as error:
            self.show_message("dictionary_error", name=Path(error.filename).name)
            return
        self.app.change_screen(screen)

    def handle_event(self, event):
        if super().handle_event(event):
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.go_home()
            return True
        return False

    def draw(self, surface):
        super().draw(surface)
        draw_text(surface, self.ctx.fonts["title"], self.ctx.t("choose_difficulty"), self.ctx.colors["text"],
                  center=(config.WIDTH // 2, 170))
        self.draw_message(surface, (config.WIDTH // 2, 600), color_role="error")


class GameScreen(Screen):
    """
    Écran de jeu : grille des propositions, saisie, clavier à l'écran, fin de partie.

    Toute la logique est déléguée à l'objet Game ; cet écran ne fait qu'afficher
    son état et lui transmettre les propositions.
    """

    allows_language_change = False

    # Géométrie (en pixels)
    TILE, TILE_GAP = 54, 8                     # cases de la grille
    GRID_CENTER_X, GRID_TOP = 400, 96
    KEY_W, KEY_H, KEY_GAP = 44, 46, 6          # touches du clavier
    WIDE_KEY_W = 84                            # touches Entrée et Effacer
    KEYBOARD_TOP = 540
    PANEL_X = 720                              # colonne d'informations à droite

    def __init__(self, app, difficulty):
        super().__init__(app)
        self.difficulty = difficulty
        self.game = app.new_game(difficulty)   # peut lever NoWordAvailableError / FileNotFoundError
        self.current = ""                      # lettres tapées pour la proposition en cours
        self.end_buttons = []                  # boutons de la fin de partie (actifs seulement à la fin)
        self._build_buttons()
        pygame.key.start_text_input()          # active les événements TEXTINPUT

    # ----- Construction ------------------------------------------------------
    def _build_buttons(self):
        self.buttons.append(Button("menu", pygame.Rect(20, 20, 120, 48), self.go_home))
        self.add_settings_buttons(language=False)
        self._build_keyboard()
        card = self._end_card_rect()
        self.end_buttons = [
            Button("play_again", pygame.Rect(card.centerx - 230, card.bottom - 90, 220, 58), self.play_again, True),
            Button("menu", pygame.Rect(card.centerx + 10, card.bottom - 90, 220, 58), self.go_home),
        ]

    def _build_keyboard(self):
        """Une touche par lettre de la disposition de la langue, plus Entrée et Effacer sur la dernière rangée."""
        rows = config.KEYBOARD_LAYOUTS[self.game.language]
        for row_index, row in enumerate(rows):
            is_last = row_index == len(rows) - 1
            widths = [self.KEY_W] * len(row)
            if is_last:
                widths = [self.WIDE_KEY_W] + widths + [self.WIDE_KEY_W]
            total = sum(widths) + self.KEY_GAP * (len(widths) - 1)
            x = self.GRID_CENTER_X - total // 2
            y = self.KEYBOARD_TOP + row_index * (self.KEY_H + self.KEY_GAP)

            labels = list(row)
            if is_last:
                labels = ["enter"] + labels + ["delete"]
            for label, width in zip(labels, widths):
                rect = pygame.Rect(x, y, width, self.KEY_H)
                if label == "enter":
                    key = KeyButton("enter", rect, self.submit, translate=True)
                elif label == "delete":
                    key = KeyButton("delete", rect, self.delete_letter, translate=True)
                else:
                    key = KeyButton(label, rect, lambda letter=label: self.add_letter(letter),
                                    get_state=lambda letter=label: self.game.letter_states.get(letter))
                self.buttons.append(key)
                x += width + self.KEY_GAP

    # ----- Actions du joueur -------------------------------------------------
    def add_letter(self, text):
        """Ajoute une lettre à la proposition en cours (accents retirés, longueur limitée)."""
        letter = normalize_word(text)
        if len(letter) == 1 and letter.isascii() and letter.isalpha() and len(self.current) < self.game.word_length:
            self.current += letter

    def delete_letter(self):
        self.current = self.current[:-1]

    def submit(self):
        """Envoie la proposition à Game ; affiche le motif si elle est refusée."""
        try:
            self.game.submit(self.current)
        except GuessError as error:
            self.show_message(error.key, **error.values)
            return
        self.current = ""
        self.message_key = None                # la proposition est acceptée : on efface l'éventuelle erreur

    def play_again(self):
        """Nouvelle partie, même difficulté, même langue."""
        self.app.change_screen(GameScreen(self.app, self.difficulty))

    # ----- Boucle --------------------------------------------------------------
    def handle_event(self, event):
        if self.game.is_over:
            return self._handle_end_event(event)
        if super().handle_event(event):                      # boutons : Menu, thème, clavier à l'écran
            return True
        if event.type == pygame.TEXTINPUT:                   # lettres tapées au clavier physique
            for char in event.text:
                self.add_letter(char)
            return True
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.submit()
            elif event.key == pygame.K_BACKSPACE:
                self.delete_letter()
            elif event.key == pygame.K_ESCAPE:
                self.go_home()
            return True
        return False

    def _handle_end_event(self, event):
        """En fin de partie : seuls les boutons de fin, Entrée (rejouer) et Échap (menu) répondent."""
        for button in self.end_buttons:
            if button.handle_event(event):
                return True
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.play_again()
            elif event.key == pygame.K_ESCAPE:
                self.go_home()
            return True
        return False

    def update(self, dt):
        super().update(dt)
        self.game.update(dt)

    def is_hovering_button(self):
        buttons = self.end_buttons if self.game.is_over else self.buttons
        return any(button.is_hovered() for button in buttons)

    # ----- Dessin ----------------------------------------------------------------
    def draw(self, surface):
        super().draw(surface)                                # fond, Menu, thème, clavier
        draw_text(surface, self.ctx.fonts["button"], config.WINDOW_TITLE, self.ctx.colors["text_secondary"],
                  center=(config.WIDTH // 2, 44))
        self.draw_message(surface, (self.GRID_CENTER_X, 76), color_role="error")
        self._draw_grid(surface)
        self._draw_panel(surface)
        if self.game.is_over:
            self._draw_end_card(surface)

    def _tile_rect(self, row, col):
        """Rectangle de la case (ligne, colonne) de la grille."""
        length = self.game.word_length
        width = length * self.TILE + (length - 1) * self.TILE_GAP
        x = self.GRID_CENTER_X - width // 2 + col * (self.TILE + self.TILE_GAP)
        y = self.GRID_TOP + row * (self.TILE + self.TILE_GAP)
        return pygame.Rect(x, y, self.TILE, self.TILE)

    def _draw_grid(self, surface):
        """Lignes jouées (colorées), ligne en cours (cadre d'accent), lignes restantes (vides)."""
        c, font = self.ctx.colors, self.ctx.fonts["grid"]
        current_row = len(self.game.guesses)
        for row in range(self.game.max_attempts):
            for col in range(self.game.word_length):
                rect = self._tile_rect(row, col)
                if row < current_row:                                    # proposition déjà jouée
                    record = self.game.guesses[row]
                    draw_letter_tile(surface, font, record.word[col], rect, config.LETTER_COLORS[record.feedback[col]])
                    continue
                pygame.draw.rect(surface, c["surface"], rect, border_radius=8)
                is_active = row == current_row and not self.game.is_over
                border = c["accent"] if is_active and col < len(self.current) else c["border"]
                pygame.draw.rect(surface, border, rect, width=2, border_radius=8)
                if is_active and col < len(self.current):
                    draw_text(surface, font, self.current[col], c["text"], center=rect.center)

    def _draw_panel(self, surface):
        """Colonne d'informations à droite (le pendu s'y ajoutera à l'étape 8)."""
        c, f = self.ctx.colors, self.ctx.fonts
        x, y = self.PANEL_X, 110
        lines = [
            (f["body"], self.ctx.t("level", level=self.ctx.t(self.difficulty)), c["text"]),
            (f["body"], self.ctx.t("letters", n=self.game.word_length), c["text"]),
            (f["body"], self.ctx.t("attempts_left", n=self.game.attempts_left), c["accent"]),
        ]
        for font, text, color in lines:
            draw_text(surface, font, text, color, topleft=(x, y))
            y += 40
        draw_text(surface, f["small"], self.ctx.t("game_hint"), c["text_secondary"], topleft=(x, y + 10))

    def _end_card_rect(self):
        rect = pygame.Rect(0, 0, 560, 330)
        rect.center = (config.WIDTH // 2, config.HEIGHT // 2)
        return rect

    def _draw_end_card(self, surface):
        """Voile semi-transparent puis carte de résultat avec le mot secret révélé."""
        c, f = self.ctx.colors, self.ctx.fonts
        veil = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)   # surface avec transparence
        veil.fill((*c["background"], config.OVERLAY_ALPHA))
        surface.blit(veil, (0, 0))

        card = self._end_card_rect()
        pygame.draw.rect(surface, c["surface"], card, border_radius=16)
        pygame.draw.rect(surface, c["border"], card, width=2, border_radius=16)

        won = self.game.status == WON
        state = config.CORRECT if won else config.ABSENT
        title = self.ctx.t("won") if won else self.ctx.t("lost")
        detail = (self.ctx.t("won_detail", n=self.game.attempts_used) if won
                  else self.ctx.t("lost_detail", word=self.game.secret.text))
        draw_text(surface, f["title"], title, config.LETTER_COLORS[state], center=(card.centerx, card.top + 50))
        draw_text(surface, f["body"], detail, c["text_secondary"], center=(card.centerx, card.top + 98))

        # Le mot secret en cases colorées.
        word = self.game.secret.text
        size, gap = 50, 8
        x = card.centerx - (len(word) * size + (len(word) - 1) * gap) // 2
        for i, letter in enumerate(word):
            draw_letter_tile(surface, f["grid"], letter, pygame.Rect(x + i * (size + gap), card.top + 130, size, size),
                             config.LETTER_COLORS[state])

        for button in self.end_buttons:
            button.draw(surface, self.ctx)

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
        self.word_managers = {}                  # un WordManager par langue, chargé à la première partie
        self.current_screen = HomeScreen(self)

    def change_screen(self, screen):
        """Remplace l'écran affiché (servira dès qu'on aura plusieurs écrans)."""
        self.current_screen = screen
    def get_word_manager(self, language):
        """Renvoie le dictionnaire de la langue, en le chargeant la première fois seulement."""
        if language not in self.word_managers:
            manager, report = WordManager.from_files(language)
            for message in report.errors:                    # avertissements dans le terminal
                print(f"[{language}] {message}")
            self.word_managers[language] = manager
        return self.word_managers[language]

    def new_game(self, difficulty):
        """Tire un mot de la difficulté demandée dans la langue courante et crée la partie."""
        manager = self.get_word_manager(self.ctx.language)
        secret = manager.draw_word(difficulty)
        return Game(secret, manager.is_accepted_guess, self.ctx.language)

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
        if event.key == pygame.K_l and self.current_screen.allows_language_change:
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
    


        

        