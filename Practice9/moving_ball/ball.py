"""ball.py - the Ball class (position + bounded movement)."""
import pygame

RED = (255, 0, 0)


class Ball:
    RADIUS = 25      # 50x50 pixels
    STEP = 20        # pixels per key press

    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.x = screen_width // 2
        self.y = screen_height // 2

    def move(self, dx, dy):
        """Move by (dx, dy) pixels. Ignored entirely if it would leave the screen."""
        new_x, new_y = self.x + dx, self.y + dy
        if (self.RADIUS <= new_x <= self.screen_width - self.RADIUS and
                self.RADIUS <= new_y <= self.screen_height - self.RADIUS):
            self.x, self.y = new_x, new_y

    def handle_key(self, key):
        """Translate an arrow key into a move."""
        moves = {
            pygame.K_UP: (0, -self.STEP),
            pygame.K_DOWN: (0, self.STEP),
            pygame.K_LEFT: (-self.STEP, 0),
            pygame.K_RIGHT: (self.STEP, 0),
        }
        if key in moves:
            self.move(*moves[key])

    def draw(self, screen):
        pygame.draw.circle(screen, RED, (self.x, self.y), self.RADIUS)
