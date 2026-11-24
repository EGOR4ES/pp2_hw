"""clock.py - Mickey's Clock logic and drawing.

The right hand is the MINUTES hand, the left hand is the SECONDS hand.
Both are the same image (mickey_hand.png); the left one is flipped.
The image must point straight UP (0 deg = up) with its pivot at the
bottom centre.
"""
import os
import time

import pygame

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_PATH = os.path.join(BASE_DIR, "images", "mickey_hand.png")


def blit_rotate(surf, image, pivot_pos, pivot_in_image, angle):
    """Draw `image` rotated around a pivot point.

    pivot_pos       -- where the pivot sits on the screen
    pivot_in_image  -- the pivot's position inside the un-rotated image
    angle           -- counter-clockwise degrees (pygame convention)
    """
    image_rect = image.get_rect(
        topleft=(pivot_pos[0] - pivot_in_image[0], pivot_pos[1] - pivot_in_image[1])
    )
    offset_center_to_pivot = pygame.math.Vector2(pivot_pos) - image_rect.center
    rotated_offset = offset_center_to_pivot.rotate(-angle)
    rotated_center = (pivot_pos[0] - rotated_offset.x, pivot_pos[1] - rotated_offset.y)
    rotated_image = pygame.transform.rotate(image, angle)
    surf.blit(rotated_image, rotated_image.get_rect(center=rotated_center))


class MickeyClock:
    def __init__(self, center):
        self.center = center
        hand = pygame.image.load(IMAGE_PATH).convert_alpha()
        self.minute_img = hand                                   # right hand
        self.second_img = pygame.transform.flip(hand, True, False)  # left hand
        # Pivot = bottom centre of the image
        self.pivot = (hand.get_width() // 2, hand.get_height() - 10)
        self.font = pygame.font.SysFont(None, 48)

    @staticmethod
    def get_time():
        """Return (minutes, seconds) from the system clock.

        struct_time.tm_sec can be 60 or 61 on a leap second, so clamp it
        to 59 to keep the angle valid (edge case).
        """
        now = time.localtime()
        return now.tm_min, min(now.tm_sec, 59)

    @staticmethod
    def angles(minutes, seconds):
        """Clockwise angles in degrees (0 = up) for the two hands."""
        second_angle = seconds * 6                      # 360 / 60
        minute_angle = minutes * 6 + seconds * 0.1      # moves smoothly
        return minute_angle, second_angle

    def draw(self, screen):
        minutes, seconds = self.get_time()
        minute_angle, second_angle = self.angles(minutes, seconds)

        # pygame rotates counter-clockwise, clock angles are clockwise -> negate
        blit_rotate(screen, self.minute_img, self.center, self.pivot, -minute_angle)
        blit_rotate(screen, self.second_img, self.center, self.pivot, -second_angle)

        # centre pin
        pygame.draw.circle(screen, (0, 0, 0), self.center, 10)

        # digital readout (minutes and seconds only)
        label = self.font.render(f"{minutes:02d}:{seconds:02d}", True, (0, 0, 0))
        screen.blit(label, label.get_rect(midtop=(self.center[0], self.center[1] + 230)))
