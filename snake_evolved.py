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

# ===== 3. ULAR (ENCAPSULATION) =====
class Snake:
    def __init__(self, speed=8.0):
        self.__body = deque((COLS // 2 - i, ROWS // 2) for i in range(3))
        self.__dir, self.__queue = RIGHT, deque()
        self.__grow, self.__base, self.__boost = 0, speed, 0.0

    def get_body(self): return list(self.__body)
    def get_head(self): return self.__body[0]
    def get_length(self): return len(self.__body)
    def get_speed(self): return min(20, self.__base * (1.6 if self.__boost > 0 else 1))
    def set_base_speed(self, value): self.__base = max(3, min(16, value))
    def grow(self, n=1): self.__grow += n
    def speed_up(self, seconds=5.0): self.__boost = seconds
    def tick(self, dt): self.__boost = max(0, self.__boost - dt)

    def shrink(self, n=1):
        for _ in range(min(n, len(self.__body) - 2)):
            self.__body.pop()

    def turn(self, new):
        last = self.__queue[-1] if self.__queue else self.__dir
        if new != last and new != (-last[0], -last[1]) and len(self.__queue) < 2:
            self.__queue.append(new)

    def move(self, wrap):                               # False = mati
        if self.__queue:
            self.__dir = self.__queue.popleft()
        x, y = self.__body[0][0] + self.__dir[0], self.__body[0][1] + self.__dir[1]
        if wrap:
            x, y = x % COLS, y % ROWS
        body = list(self.__body) if self.__grow else list(self.__body)[:-1]
        if not (0 <= x < COLS and 0 <= y < ROWS) or (x, y) in body:
            return False
        self.__body.appendleft((x, y))
        if self.__grow:
            self.__grow -= 1
        else:
            self.__body.pop()
        return True

    def draw(self, surf):
        for i, pos in reversed(list(enumerate(self.__body))):
            rect = pygame.Rect(0, 0, CELL - 2, CELL - 2)
            rect.center = center_of(pos)
            color = SAGE_DARK if i == 0 else SAGE if i % 2 == 0 else (144, 186, 154)
            pygame.draw.rect(surf, color, rect, border_radius=9)
            if self.__boost > 0:
                pygame.draw.rect(surf, HONEY, rect, 2, border_radius=9)
        hx, hy = center_of(self.__body[0])
        dx, dy = self.__dir
        for s in (-1, 1):                               # pipi & mata
            pygame.draw.circle(surf, BLUSH, (hx + dx, hy + s * 7) if dx else (hx + s * 7, hy + dy), 2)
            eye = (hx + dx * 4, hy + s * 4) if dx else (hx + s * 4, hy + dy * 4)
            pygame.draw.circle(surf, WHITE, eye, 4)
            pygame.draw.circle(surf, (64, 58, 56), eye, 2)


# ===== 4. MAKANAN (INHERITANCE + POLYMORPHISM) =====
class Food(ABC):
    NAME, DESC, COLOR, OUTLINE, TTL, SOUND = "", "", WHITE, WHITE, None, "eat"

    def __init__(self, pos):
        self.__pos, self.__ttl = pos, self.TTL

    def get_pos(self): return self.__pos

    def update(self, dt):
        if self.__ttl is None:
            return True
        self.__ttl -= dt
        return self.__ttl > 0

    @abstractmethod
    def apply_effect(self, snake): """Mengembalikan perubahan skor."""

    def draw_at(self, surf, center):
        r = 9 + round(math.sin(pygame.time.get_ticks() * 0.006))
        pygame.draw.circle(surf, self.OUTLINE, center, r + 2)
        pygame.draw.circle(surf, self.COLOR, center, r)
        pygame.draw.circle(surf, WHITE, (center[0] - 3, center[1] - 3), 2)


class NormalFood(Food):
    NAME, DESC, COLOR, OUTLINE = "Apel", "Apel: panjang +1, skor +10", CORAL, (176, 86, 80)

    def apply_effect(self, snake):
        snake.grow()
        return 10

    def draw_at(self, surf, center):
        super().draw_at(surf, center)
        pygame.draw.ellipse(surf, SAGE, (center[0], center[1] - 13, 6, 4))


class SpeedFood(Food):
    NAME, DESC, COLOR, OUTLINE = "Petir", "Petir: ngebut 5 detik, skor +25", HONEY, (186, 140, 62)
    TTL, SOUND = 8, "speed"

    def apply_effect(self, snake):
        snake.speed_up()
        return 25

    def draw_at(self, surf, center):
        super().draw_at(surf, center)
        x, y = center
        pygame.draw.lines(surf, WHITE, False, [(x + 2, y - 6), (x - 2, y), (x + 2, y), (x - 2, y + 6)], 2)


class PoisonFood(Food):
    NAME, DESC, COLOR, OUTLINE = "Racun", "Racun: ekor -2, skor -15", LAVENDER, (124, 102, 152)
    TTL, SOUND = 10, "poison"

    def apply_effect(self, snake):
        snake.shrink(2)
        return -15

    def draw_at(self, surf, center):
        super().draw_at(surf, center)
        x, y = center
        for d in (-3, 3):
            pygame.draw.line(surf, WHITE, (x - 3, y - d), (x + 3, y + d), 2)


FOODS = (NormalFood, SpeedFood, PoisonFood)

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
        