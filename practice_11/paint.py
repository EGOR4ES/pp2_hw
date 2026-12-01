import pygame, sys, math

pygame.init()

# ---------- Settings ----------
WIDTH, HEIGHT = 950, 650
TOOLBAR_H = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Paint")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 14)

# The canvas keeps the finished drawing; previews are drawn on the screen only
canvas = pygame.Surface((WIDTH, HEIGHT - TOOLBAR_H))
canvas.fill((255, 255, 255))

COLORS = [(0, 0, 0), (255, 0, 0), (0, 160, 0), (0, 0, 255), (255, 215, 0),
          (255, 140, 0), (128, 0, 128), (0, 200, 200), (139, 69, 19)]
TOOLS = ["Pencil", "Rect", "Square", "Circle", "R-Tri", "Eq-Tri", "Rhombus", "Eraser"]
SHAPE_TOOLS = ("Rect", "Square", "Circle", "R-Tri", "Eq-Tri", "Rhombus")

# Toolbar buttons (rectangles)
tool_buttons = {t: pygame.Rect(10 + i * 72, 15, 68, 30) for i, t in enumerate(TOOLS)}
color_buttons = [(c, pygame.Rect(610 + i * 36, 15, 28, 30)) for i, c in enumerate(COLORS)]


def to_canvas(pos):
    """Convert screen position to canvas position."""
    return pos[0], pos[1] - TOOLBAR_H


def make_rect(a, b):
    """Rectangle between two corner points (works in any drag direction)."""
    return pygame.Rect(min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1]))


def draw_shape(surface, tool, color, start, end, width=3):
    if tool == "Rect":
        pygame.draw.rect(surface, color, make_rect(start, end), width)
    elif tool == "Square":
        # Square: both sides equal to the shorter dragged side, in the drag direction
        side = min(abs(end[0] - start[0]), abs(end[1] - start[1]))
        sx = 1 if end[0] >= start[0] else -1
        sy = 1 if end[1] >= start[1] else -1
        r = pygame.Rect(0, 0, side, side)
        r.topleft = (min(start[0], start[0] + sx * side), min(start[1], start[1] + sy * side))
        pygame.draw.rect(surface, color, r, width)
    elif tool == "R-Tri":
        # Right triangle: right angle in the bottom-left corner of the dragged box
        r = make_rect(start, end)
        pygame.draw.polygon(surface, color, [r.topleft, r.bottomleft, r.bottomright], width)
    elif tool == "Eq-Tri":
        # Equilateral triangle: base = dragged width, height = base * sqrt(3) / 2
        r = make_rect(start, end)
        h = r.width * math.sqrt(3) / 2
        up = -1 if end[1] <= start[1] else 1       # apex points in the vertical drag direction
        base_y = start[1]
        pygame.draw.polygon(surface, color, [(r.left, base_y), (r.right, base_y),
                                             (r.centerx, base_y + up * h)], width)
    elif tool == "Rhombus":
        # Rhombus: vertices at the middle of each side of the dragged box
        r = make_rect(start, end)
        pygame.draw.polygon(surface, color, [(r.centerx, r.top), (r.right, r.centery),
                                             (r.centerx, r.bottom), (r.left, r.centery)], width)
    elif tool == "Circle":
        # Circle inscribed in the dragged rectangle
        r = make_rect(start, end)
        radius = min(r.width, r.height) // 2
        if radius > 0:
            pygame.draw.circle(surface, color, r.center, radius, width)


def draw_toolbar(tool, color):
    pygame.draw.rect(screen, (220, 220, 220), (0, 0, WIDTH, TOOLBAR_H))
    for name, rect in tool_buttons.items():
        pygame.draw.rect(screen, (150, 200, 255) if name == tool else (245, 245, 245), rect)
        pygame.draw.rect(screen, (0, 0, 0), rect, 1)
        label = font.render(name, True, (0, 0, 0))
        screen.blit(label, label.get_rect(center=rect.center))
    for c, rect in color_buttons:
        pygame.draw.rect(screen, c, rect)
        pygame.draw.rect(screen, (0, 0, 0), rect, 3 if c == color else 1)


def main():
    tool, color = "Pencil", COLORS[0]
    drawing = False
    start = last = None

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if event.pos[1] < TOOLBAR_H:
                    # Click on toolbar: select tool or color
                    for name, rect in tool_buttons.items():
                        if rect.collidepoint(event.pos):
                            tool = name
                    for c, rect in color_buttons:
                        if rect.collidepoint(event.pos):
                            color = c
                else:
                    drawing = True
                    start = last = to_canvas(event.pos)

            elif event.type == pygame.MOUSEMOTION and drawing:
                pos = to_canvas(event.pos)
                if tool == "Pencil":
                    pygame.draw.line(canvas, color, last, pos, 4)
                elif tool == "Eraser":
                    pygame.draw.line(canvas, (255, 255, 255), last, pos, 24)
                last = pos

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and drawing:
                drawing = False
                # Commit rectangle/circle to the canvas on release
                draw_shape(canvas, tool, color, start, to_canvas(event.pos))

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_c:
                canvas.fill((255, 255, 255))      # C clears the canvas

        screen.blit(canvas, (0, TOOLBAR_H))
        # Live preview of the shape while dragging
        if drawing and tool in SHAPE_TOOLS:
            preview = canvas.copy()
            draw_shape(preview, tool, color, start, to_canvas(pygame.mouse.get_pos()))
            screen.blit(preview, (0, TOOLBAR_H))
        draw_toolbar(tool, color)

        pygame.display.flip()
        clock.tick(120)


main()
