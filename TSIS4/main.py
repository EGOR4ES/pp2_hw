import pygame
from game import SnakeGame

def main():
    pygame.init()
    pygame.display.set_caption("TSIS 4 — Snake Game")
    game = SnakeGame()
    game.run()
    pygame.quit()

if __name__ == "__main__":
    main()
