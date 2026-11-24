"""main.py - keyboard-controlled music player UI.

P = Play / resume    S = Stop        N = Next      B = Previous (Back)
Space = Pause        Up/Down = Volume              Q = Quit
"""
import os

import pygame

from player import MusicPlayer

WIDTH, HEIGHT = 640, 360
BG, FG, ACCENT, DIM = (24, 26, 33), (235, 235, 240), (80, 200, 120), (120, 125, 140)
MUSIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music")


def fmt(seconds):
    seconds = int(seconds or 0)
    return f"{seconds // 60}:{seconds % 60:02d}"


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Music Player")
    big = pygame.font.SysFont(None, 44)
    mid = pygame.font.SysFont(None, 30)
    small = pygame.font.SysFont(None, 24)

    player = MusicPlayer(MUSIC_DIR)
    fps = pygame.time.Clock()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    player.play()
                elif event.key == pygame.K_s:
                    player.stop()
                elif event.key == pygame.K_n:
                    player.next()
                elif event.key == pygame.K_b:
                    player.previous()
                elif event.key == pygame.K_SPACE:
                    player.toggle_pause()
                elif event.key == pygame.K_UP:
                    player.change_volume(+0.1)
                elif event.key == pygame.K_DOWN:
                    player.change_volume(-0.1)
                elif event.key == pygame.K_q:
                    running = False

        player.update()

        # ---- draw ----
        screen.fill(BG)
        status = "Paused" if player.paused else "Playing" if player.playing else "Stopped"
        screen.blit(small.render(status.upper(), True, ACCENT if player.playing else DIM), (30, 25))

        name = big.render(player.current_name, True, FG)
        screen.blit(name, (30, 60))
        if player.playlist:
            info = f"Track {player.index + 1} of {len(player.playlist)}"
            screen.blit(mid.render(info, True, DIM), (30, 105))

        # progress bar
        bar = pygame.Rect(30, 170, WIDTH - 60, 12)
        pygame.draw.rect(screen, (50, 53, 65), bar, border_radius=6)
        length, pos = player.track_length(), player.position()
        if length:
            fill = bar.copy()
            fill.width = int(bar.width * min(1.0, pos / length))
            pygame.draw.rect(screen, ACCENT, fill, border_radius=6)
        screen.blit(small.render(fmt(pos), True, FG), (30, 190))
        end = small.render(fmt(length), True, FG)
        screen.blit(end, (WIDTH - 30 - end.get_width(), 190))

        # playlist
        for i, path in enumerate(player.playlist[:5]):
            colour = ACCENT if i == player.index else DIM
            marker = ">" if i == player.index else " "
            screen.blit(small.render(f"{marker} {i + 1}. {os.path.basename(path)}", True, colour),
                        (30, 225 + i * 22))

        help_text = "P play  S stop  N next  B back  Space pause  Up/Down vol  Q quit"
        screen.blit(small.render(help_text, True, DIM), (30, HEIGHT - 30))
        screen.blit(small.render(f"Vol {int(player.volume * 100)}%", True, DIM), (WIDTH - 100, 25))

        pygame.display.flip()
        fps.tick(30)

    player.stop()
    pygame.quit()


if __name__ == "__main__":
    main()
