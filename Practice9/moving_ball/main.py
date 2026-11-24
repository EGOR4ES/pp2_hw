"""main.py - Moving Ball game: arrow keys move a red ball by 20 px."""
import pygame

from ball import Ball

WIDTH, HEIGHT = 640, 480
WHITE = (255, 255, 255)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Moving Ball")
    ball = Ball(WIDTH, HEIGHT)
    clock = pygame.time.Clock()
    pygame.key.set_repeat(200, 60)   # holding a key keeps moving 20 px per repeat

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                else:
                    ball.handle_key(event.key)

        screen.fill(WHITE)
        ball.draw(screen)
        pygame.display.flip()
        clock.tick(60)   # frame-rate control

    pygame.quit()


if __name__ == "__main__":
    main()
