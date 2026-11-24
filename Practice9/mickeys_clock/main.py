"""main.py - entry point for Mickey's Clock."""
import pygame

from clock import MickeyClock

WIDTH, HEIGHT = 600, 700
WHITE = (255, 255, 255)


def draw_face(screen, center):
    """Draw 60 tick marks (longer every 5th)."""
    vec = pygame.math.Vector2
    for i in range(60):
        direction = vec(0, -1).rotate(i * 6)
        outer = vec(center) + direction * 260
        inner = vec(center) + direction * (235 if i % 5 == 0 else 248)
        pygame.draw.line(screen, (0, 0, 0), inner, outer, 4 if i % 5 == 0 else 2)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Mickey's Clock")
    center = (WIDTH // 2, 300)
    clock = MickeyClock(center)
    fps = pygame.time.Clock()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_q, pygame.K_ESCAPE):
                running = False

        screen.fill(WHITE)
        draw_face(screen, center)
        clock.draw(screen)  # reads the system time every frame -> always in sync
        pygame.display.flip()
        fps.tick(10)        # display refreshes well within each second

    pygame.quit()


if __name__ == "__main__":
    main()
