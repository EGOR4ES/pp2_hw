"""TSIS 3 Racer - entry point. Run:  python main.py"""
import pygame
import persistence as P
import ui
from racer import Game, Sfx


def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    screen = pygame.display.set_mode((ui.W, ui.H))
    pygame.display.set_caption("TSIS 3 Racer")
    clock = pygame.time.Clock()
    settings = P.load_settings()
    try:
        sfx = Sfx(settings)
    except Exception:
        sfx = None

    class _Silent:
        def play(self, *_):
            pass
    sfx = sfx or _Silent()

    while True:
        choice = ui.main_menu(screen, clock)
        if choice == "quit":
            break
        if choice == "leaderboard":
            ui.leaderboard_screen(screen, clock)
        elif choice == "settings":
            ui.settings_screen(screen, clock, settings)
        elif choice == "play":
            name = ui.name_screen(screen, clock, settings.get("name", ""))
            if not name:
                continue
            settings["name"] = name
            P.save_settings(settings)
            while True:
                result = Game(screen, clock, settings, sfx).run()
                if result is None:           # Esc -> back to menu
                    break
                rank = P.add_score(name, result["score"], result["distance"], result["coins"])
                if ui.game_over_screen(screen, clock, result, rank) != "retry":
                    break
    pygame.quit()


if __name__ == "__main__":
    main()
