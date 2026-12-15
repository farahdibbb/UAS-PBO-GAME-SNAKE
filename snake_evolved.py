"""Snake Evolved - UAS PBO (Cozy Minimalist). Jalankan: tombol Run di VS Code (butuh: pip install pygame)
1 Pengaturan  2 Gambar  3 Ular  4 Makanan  5 Efek  6 Suara & skor  7 Mode  8 Game  9 Jalankan"""
# ===== 1. IMPORT & PENGATURAN =====
import array, json, math, os, random
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
import pygame

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()

WIDTH, HEIGHT, FPS = 720, 620, 60
CELL, COLS, ROWS, TOP, CX = 24, 30, 22, 82, WIDTH // 2
UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
WHITE, SAGE, SAGE_DARK = (255, 253, 250), (122, 168, 134), (96, 142, 108)
CORAL, HONEY, LAVENDER = (224, 122, 114), (232, 184, 96), (168, 146, 198)
SKY, APRICOT, BLUSH = (126, 168, 196), (228, 152, 112), (242, 164, 168)

KEYS = "name bg_top bg_bot card border shadow ink sub_ink grid_a grid_b".split()
THEMES = [dict(zip(KEYS, v)) for v in (
    ("Matcha Cream", (250, 246, 238), (242, 234, 222), (255, 253, 249), (226, 218, 206), (222, 213, 200),
     (74, 68, 64), (138, 130, 124), (232, 238, 224), (224, 232, 216)),
    ("Misty Sky", (238, 244, 248), (226, 236, 244), (252, 254, 255), (206, 220, 230), (200, 215, 226),
     (62, 74, 86), (124, 138, 152), (222, 234, 242), (214, 228, 238)),
    ("Cozy Dusk", (44, 42, 56), (36, 34, 46), (54, 52, 68), (76, 73, 94), (28, 26, 36),
     (236, 232, 226), (166, 160, 174), (52, 50, 66), (47, 45, 60)))]

FOLDER = os.path.dirname(os.path.abspath(__file__))
TITLE_FONT, BIG, MID, SMALL = (pygame.font.SysFont("trebuchetms,arial", s, bold=True) for s in (40, 32, 19, 14))


# ===== 2. FUNGSI BANTU GAMBAR =====
def draw_text(surf, text, font, color, pos):
    img = font.render(text, True, color)
    surf.blit(img, img.get_rect(center=pos))


def draw_card(surf, rect, fill, border, shadow, radius=18):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, shadow, rect.move(0, 3), border_radius=radius)
    pygame.draw.rect(surf, fill, rect, border_radius=radius)
    pygame.draw.rect(surf, border, rect, 2, border_radius=radius)


def center_of(pos):
    return (pos[0] * CELL + CELL // 2, TOP + pos[1] * CELL + CELL // 2)


# ===== 5. EFEK VISUAL (INHERITANCE) =====
class Effect(ABC):
    def __init__(self, x, y, life):
        self._x, self._y, self._life = x, y, life

    def update(self):
        self._life -= 1
        return self._life > 0

    @abstractmethod
    def draw(self, surf): pass


class Particle(Effect):
    def __init__(self, x, y, color):
        super().__init__(x, y, 28)
        self.__color, self.__vx, self.__vy = color, random.uniform(-2.5, 2.5), random.uniform(-3.5, 1.5)

    def update(self):
        self._x, self._y, self.__vy = self._x + self.__vx, self._y + self.__vy, self.__vy + 0.12
        return super().update()

    def draw(self, surf):
        pygame.draw.circle(surf, self.__color, (int(self._x), int(self._y)), 3)


class FloatText(Effect):
    def __init__(self, x, y, text, color):
        super().__init__(x, y, 45)
        self.__text, self.__color = text, color

    def update(self):
        self._y -= 0.8
        return super().update()

    def draw(self, surf):
        draw_text(surf, self.__text, MID, self.__color, (self._x, self._y))
        