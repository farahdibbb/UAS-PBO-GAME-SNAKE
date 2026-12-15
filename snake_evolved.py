
"""Snake Evolved - Cozy Minimalist
Jalankan: python snake_evolved.py
Dependensi: pip install pygame
"""

# ===== 1. IMPORT & PENGATURAN =====
import array
import json
import math
import os
import random
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass

import pygame

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()

WIDTH, HEIGHT, FPS = 720, 620, 60
CELL, COLS, ROWS, TOP, CX = 24, 30, 22, 82, WIDTH // 2
UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)

WHITE = (255, 253, 250)
SAGE, SAGE_DARK = (122, 168, 134), (96, 142, 108)
CORAL, HONEY, LAVENDER = (224, 122, 114), (232, 184, 96), (168, 146, 198)
SKY, APRICOT, BLUSH = (126, 168, 196), (228, 152, 112), (242, 164, 168)

KEYS = "name bg_top bg_bot card border shadow ink sub_ink grid_a grid_b".split()
THEMES = [dict(zip(KEYS, values)) for values in (
    ("Matcha Cream", (250, 246, 238), (242, 234, 222), (255, 253, 249),
     (226, 218, 206), (222, 213, 200), (74, 68, 64), (138, 130, 124),
     (232, 238, 224), (224, 232, 216)),
    ("Misty Sky", (238, 244, 248), (226, 236, 244), (252, 254, 255),
     (206, 220, 230), (200, 215, 226), (62, 74, 86), (124, 138, 152),
     (222, 234, 242), (214, 228, 238)),
    ("Cozy Dusk", (44, 42, 56), (36, 34, 46), (54, 52, 68),
     (76, 73, 94), (28, 26, 36), (236, 232, 226), (166, 160, 174),
     (52, 50, 66), (47, 45, 60)),
)]

FOLDER = os.path.dirname(os.path.abspath(__file__))
TITLE_FONT, BIG, MID, SMALL = (
    pygame.font.SysFont("trebuchetms,arial", size, bold=True)
    for size in (40, 32, 19, 14)
)


# ===== 2. FUNGSI BANTU GAMBAR =====
def draw_text(surf, text, font, color, pos):
    image = font.render(str(text), True, color)
    surf.blit(image, image.get_rect(center=pos))


def draw_card(surf, rect, fill, border, shadow, radius=18):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, shadow, rect.move(0, 3), border_radius=radius)
    pygame.draw.rect(surf, fill, rect, border_radius=radius)
    pygame.draw.rect(surf, border, rect, 2, border_radius=radius)


def center_of(pos):
    return pos[0] * CELL + CELL // 2, TOP + pos[1] * CELL + CELL // 2


# ===== 3. CLASS ULAR =====
class Snake:
    def __init__(self, speed):
        start_x, start_y = COLS // 2, ROWS // 2
        self._body = deque([
            (start_x, start_y),
            (start_x - 1, start_y),
            (start_x - 2, start_y),
        ])
        self._direction = RIGHT
        self._next_direction = RIGHT
        self._base_speed = float(speed)
        self._speed_bonus = 0.0
        self._bonus_time = 0.0
        self._grow_next = False

    def get_body(self):
        return list(self._body)

    def get_head(self):
        return self._body[0]

    def get_length(self):
        return len(self._body)

    def get_speed(self):
        return max(3.0, self._base_speed + self._speed_bonus)

    def set_base_speed(self, speed):
        self._base_speed = float(speed)

    def boost_speed(self, amount=3.0, duration=5.0):
        self._speed_bonus = amount
        self._bonus_time = duration

    def tick(self, dt):
        if self._bonus_time > 0:
            self._bonus_time -= dt
            if self._bonus_time <= 0:
                self._speed_bonus = 0.0

    def turn(self, direction):
        if direction != (-self._direction[0], -self._direction[1]):
            self._next_direction = direction

    def move(self, wrap):
        self._direction = self._next_direction
        x, y = self.get_head()
        dx, dy = self._direction
        nx, ny = x + dx, y + dy

        if wrap:
            nx %= COLS
            ny %= ROWS
        elif not (0 <= nx < COLS and 0 <= ny < ROWS):
            return False

        new_head = (nx, ny)
        body_to_check = list(self._body)[:-1]

        if new_head in body_to_check:
            return False

        self._body.appendleft(new_head)

        if not self._grow_next:
            self._body.pop()

        self._grow_next = False
        return True

    def grow(self):
        self._grow_next = True

    def draw(self, surf):
        for index, (x, y) in enumerate(self._body):
            rect = pygame.Rect(
                x * CELL + 2,
                TOP + y * CELL + 2,
                CELL - 4,
                CELL - 4
            )

            color = SAGE_DARK if index == 0 else SAGE
            pygame.draw.rect(surf, color, rect, border_radius=7)

            if index == 0:
                cx, cy = center_of((x, y))
                pygame.draw.circle(surf, WHITE, (cx - 4, cy - 3), 2)
                pygame.draw.circle(surf, WHITE, (cx + 4, cy - 3), 2)


# ===== 4. CLASS MAKANAN (INHERITANCE & POLYMORPHISM) =====
class Food(ABC):
    NAME = "Makanan"
    DESC = "Makanan"
    COLOR = HONEY
    SOUND = "eat"
    POINTS = 10
    LIFETIME = 0

    def __init__(self, pos):
        self._pos = pos
        self._remaining = float(self.LIFETIME)

    def get_pos(self):
        return self._pos

    def update(self, dt):
        if self.LIFETIME <= 0:
            return True

        self._remaining -= dt
        return self._remaining > 0

    @abstractmethod
    def apply_effect(self, snake):
        raise NotImplementedError

    def draw_at(self, surf, center):
        pygame.draw.circle(surf, self.COLOR, center, CELL // 2 - 3)
        pygame.draw.circle(
            surf, WHITE, (center[0] - 3, center[1] - 3), 2
        )


class NormalFood(Food):
    NAME = "Normal"
    DESC = "Apel: +10 poin"
    COLOR = CORAL
    SOUND = "eat"
    POINTS = 10

    def apply_effect(self, snake):
        snake.grow()
        return self.POINTS


class SpeedFood(Food):
    NAME = "Speed"
    DESC = "Petir: +20 poin dan cepat"
    COLOR = HONEY
    SOUND = "speed"
    POINTS = 20
    LIFETIME = 9

    def apply_effect(self, snake):
        snake.grow()
        snake.boost_speed()
        return self.POINTS


class PoisonFood(Food):
    NAME = "Poison"
    DESC = "Racun: -15 poin"
    COLOR = LAVENDER
    SOUND = "poison"
    POINTS = -15
    LIFETIME = 8

    def apply_effect(self, snake):
        return self.POINTS


FOODS = [NormalFood, SpeedFood, PoisonFood]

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
    def draw(self, surf):
        pass


class Particle(Effect):
    def __init__(self, x, y, color):
        super().__init__(x, y, 28)
        self.__color = color
        self.__vx = random.uniform(-2.5, 2.5)
        self.__vy = random.uniform(-3.5, 1.5)

    def update(self):
        self._x += self.__vx
        self._y += self.__vy
        self.__vy += 0.12
        return super().update()

    def draw(self, surf):
        pygame.draw.circle(
            surf, self.__color,
            (int(self._x), int(self._y)), 3
        )


class FloatText(Effect):
    def __init__(self, x, y, text, color):
        super().__init__(x, y, 45)
        self.__text = text
        self.__color = color

    def update(self):
        self._y -= 0.8
        return super().update()

    def draw(self, surf):
        draw_text(
            surf, self.__text, MID,
            self.__color, (self._x, self._y)
        )


# ===== 6. SUARA, MUSIK & LEADERBOARD =====
class SoundManager:
    def __init__(self):
        self.enabled = True
        self.music_on = True
        self.__sounds = {}
        self.__music = None
        self.__music_sound = None

        try:
            mixer_info = pygame.mixer.get_init()

            if mixer_info is None:
                return

            rate, _, channels = mixer_info
            n = max(1, int(rate * 0.08))

            for name, freqs in {
                "eat": (660, 880),
                "speed": (523, 784, 1047),
                "poison": (300, 200),
                "die": (330, 262, 196),
            }.items():

                samples = (
                    3200 * (1 - i / n)
                    * math.sin(math.tau * freq * i / rate)
                    for freq in freqs
                    for i in range(n)
                )

                self.__sounds[name] = self.__make(samples, channels)

        except (pygame.error, TypeError, IndexError):
            self.__sounds = {}

    @staticmethod
    def __make(wave, channels=1):
        data = array.array(
            "h",
            (
                max(-32768, min(32767, int(value)))
                for value in wave
                for _ in range(channels)
            )
        )

        return pygame.mixer.Sound(buffer=data.tobytes())

    def start_music(self):
        try:
            mixer_info = pygame.mixer.get_init()

            if mixer_info is None:
                return

            rate, _, channels = mixer_info

            melody = [
                523, 659, 784, 659, 880, 784, 659, 587,
                523, 659, 784, 1047, 880, 784, 587, 659,
                698, 880, 1047, 880, 784, 659, 523, 659,
                587, 698, 880, 698, 784, 587, 494, 587,
            ]

            bass = [131, 110, 131, 98, 175, 131, 147, 98]
            n = max(1, int(rate * 0.22))

            samples = (
                min(1, i / 240) * (1 - i / n) * (
                    1500 * math.sin(math.tau * freq * i / rate)
                    + 1100 * math.sin(
                        math.tau * bass[k // 4] * i / rate
                    )
                )
                for k, freq in enumerate(melody)
                for i in range(n)
            )

            self.__music_sound = self.__make(samples, channels)
            pygame.mixer.set_reserved(1)
            self.__music = pygame.mixer.Channel(0)
            self.__music.set_volume(1.0 if self.music_on else 0.0)
            self.__music.play(self.__music_sound, loops=-1)

        except pygame.error:
            self.__music = None
            self.__music_sound = None

    def toggle_music(self):
        self.music_on = not self.music_on

        if self.__music:
            self.__music.set_volume(
                1.0 if self.music_on else 0.0
            )

    def play(self, name):
        if self.enabled and name in self.__sounds:
            try:
                self.__sounds[name].play()
            except pygame.error:
                pass


class LeaderboardManager:
    FILE = os.path.join(FOLDER, "snake_leaderboard.json")

    def __init__(self):
        try:
            with open(self.FILE, "r", encoding="utf-8") as file:
                data = json.load(file)

            self.__data = data if isinstance(data, dict) else {}

        except (OSError, ValueError):
            self.__data = {}

    def get_scores(self, mode):
        return list(self.__data.get(mode, []))

    def add_score(self, mode, score):
        if score <= 0:
            return

        self.__data[mode] = sorted(
            self.get_scores(mode) + [score],
            reverse=True
        )[:5]

        try:
            with open(self.FILE, "w", encoding="utf-8") as file:
                json.dump(self.__data, file, indent=2)

        except OSError:
            pass


# ===== 7. MODE PERMAINAN =====
@dataclass(frozen=True)
class Mode:
    name: str
    wrap: bool
    speed: float


MODES = [
    Mode("Santai", True, 7),
    Mode("Klasik", False, 8),
    Mode("Ngebut", False, 11),
]

MODE_RECTS = [
    pygame.Rect(60 + i * 206, 338, 188, 66)
    for i in range(3)
]


# ===== 8. KONTROLER GAME =====
class Game:
    DIRS = {
        pygame.K_UP: UP,
        pygame.K_w: UP,
        pygame.K_DOWN: DOWN,
        pygame.K_s: DOWN,
        pygame.K_LEFT: LEFT,
        pygame.K_a: LEFT,
        pygame.K_RIGHT: RIGHT,
        pygame.K_d: RIGHT,
    }

    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(
            "Snake Evolved - Cozy Minimalist"
        )

        self.sound = SoundManager()
        self.board = LeaderboardManager()

        self.state = "MENU"
        self.mode_idx = 1
        self.theme_idx = 0

        self.sound.start_music()
        self.reset()

    def reset(self):
        self.mode = MODES[self.mode_idx]
        self.snake = Snake(self.mode.speed)

        self.foods = []
        self.effects = []

        self.score = 0
        self.acc = 0.0
        self.timer = 5.0
        self.ready = 1.5

        self.stats = {
            food.NAME: 0
            for food in FOODS
        }

        self.spawn(NormalFood)

    def start(self):
        self.reset()
        self.state = "PLAYING"

    def spawn(self, cls):
        taken = (
            set(self.snake.get_body())
            | {food.get_pos() for food in self.foods}
        )

        hx, hy = self.snake.get_head()

        free = [
            (x, y)
            for x in range(COLS)
            for y in range(ROWS)
            if (x, y) not in taken
            and abs(x - hx) + abs(y - hy) >= 5
        ]

        if free:
            self.foods.append(cls(random.choice(free)))

    def eat(self, food):
        self.foods.remove(food)

        delta = food.apply_effect(self.snake)
        self.score = max(0, self.score + delta)

        self.stats[food.NAME] += 1

        x, y = center_of(food.get_pos())

        self.effects.extend(
            Particle(x, y, food.COLOR)
            for _ in range(8)
        )

        self.effects.append(
            FloatText(
                x, y, f"{delta:+d}",
                THEMES[self.theme_idx]["ink"]
            )
        )

        self.sound.play(food.SOUND)

        self.snake.set_base_speed(
            self.mode.speed + (self.score // 100) * 0.6
        )

    def key(self, key):
        if key == pygame.K_n:
            self.sound.enabled = not self.sound.enabled

        elif key == pygame.K_b:
            self.sound.toggle_music()

        elif key == pygame.K_t:
            self.theme_idx = (
                self.theme_idx + 1
            ) % len(THEMES)

        elif self.state == "MENU":
            if key in (pygame.K_LEFT, pygame.K_a):
                self.mode_idx = (
                    self.mode_idx - 1
                ) % len(MODES)

            elif key in (pygame.K_RIGHT, pygame.K_d):
                self.mode_idx = (
                    self.mode_idx + 1
                ) % len(MODES)

            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start()

        elif self.state == "PLAYING":
            if key in self.DIRS:
                self.snake.turn(self.DIRS[key])

            elif key in (pygame.K_p, pygame.K_ESCAPE):
                self.state = "PAUSED"

        elif key == pygame.K_m:
            self.state = "MENU"

        elif self.state == "PAUSED":
            if key in (pygame.K_p, pygame.K_ESCAPE):
                self.state = "PLAYING"
                self.ready = 1.5

        elif self.state == "OVER":
            if key == pygame.K_r:
                self.start()

    def click(self, pos):
        if self.state != "MENU":
            return

        for index, rect in enumerate(MODE_RECTS):
            if rect.collidepoint(pos):
                self.mode_idx = index

        if pygame.Rect(220, 464, 280, 52).collidepoint(pos):
            self.start()

    def update(self, dt):
        if self.state != "PAUSED":
            self.effects = [
                effect
                for effect in self.effects
                if effect.update()
            ]

        if self.state != "PLAYING":
            return

        if self.ready > 0:
            self.ready = max(0, self.ready - dt)
            return

        self.snake.tick(dt)

        self.foods = [
            food
            for food in self.foods
            if food.update(dt)
        ]

        self.timer -= dt

        if self.timer <= 0:
            self.timer = random.uniform(4, 8)

            if len(self.foods) < 3:
                self.spawn(random.choice(FOODS[1:]))

        self.acc += min(dt, 0.1)

        while (
            self.state == "PLAYING"
            and self.acc >= 1 / self.snake.get_speed()
        ):
            self.acc -= 1 / self.snake.get_speed()

            if not self.snake.move(self.mode.wrap):
                self.sound.play("die")
                self.board.add_score(
                    self.mode.name, self.score
                )
                self.state = "OVER"
                break

            for food in list(self.foods):
                if food.get_pos() == self.snake.get_head():
                    self.eat(food)

            if not any(
                isinstance(food, NormalFood)
                for food in self.foods
            ):
                self.spawn(NormalFood)

    # ===== 8.5 MENU =====
    def draw_menu(self):
        screen = self.screen
        theme = THEMES[self.theme_idx]

        def card(rect, fill, border, radius):
            draw_card(
                screen, rect, fill, border,
                theme["shadow"], radius
            )

        draw_text(
            screen, "snake evolved",
            TITLE_FONT, theme["ink"], (CX, 62)
        )

        draw_text(
            screen,
            "edisi cozy minimalist • uas pbo",
            SMALL, theme["sub_ink"], (CX, 96)
        )

        card(
            (120, 124, 480, 174),
            theme["card"], theme["border"], 20
        )

        for index, food_class in enumerate(FOODS):
            food_class((0, 0)).draw_at(
                screen, (175, 158 + index * 52)
            )

            draw_text(
                screen,
                food_class.DESC,
                MID,
                theme["ink"],
                (CX + 28, 158 + index * 52)
            )

        accents = (SAGE, APRICOT, CORAL)

        for index, (mode, rect, accent) in enumerate(
            zip(MODES, MODE_RECTS, accents)
        ):
            selected = index == self.mode_idx

            card(
                rect,
                accent if selected else theme["card"],
                accent if selected else theme["border"],
                16
            )

            draw_text(
                screen,
                mode.name,
                MID,
                WHITE if selected else theme["ink"],
                (rect.centerx, rect.y + 23)
            )

            draw_text(
                screen,
                "tembus dinding" if mode.wrap else "dinding batas",
                SMALL,
                WHITE if selected else theme["sub_ink"],
                (rect.centerx, rect.y + 46)
            )

        mode_name = MODES[self.mode_idx].name

        top_scores = ", ".join(
            map(str, self.board.get_scores(mode_name))
        )

        top_scores = top_scores or "belum ada rekor"

        draw_text(
            screen,
            f"Top 5 ({mode_name}): {top_scores}",
            SMALL,
            theme["sub_ink"],
            (CX, 434)
        )

        card(
            (220, 464, 280, 50),
            SAGE, SAGE_DARK, 25
        )

        draw_text(
            screen,
            "Mulai Bermain  [Enter]",
            MID,
            WHITE,
            (CX, 489)
        )

        bgm = "on" if self.sound.music_on else "off"
        sfx = "on" if self.sound.enabled else "off"

        draw_text(
            screen,
            f"[T] Tema: {theme['name']}   •   "
            f"[B] Musik: {bgm}   •   [N] Suara: {sfx}",
            SMALL,
            theme["ink"],
            (CX, 546)
        )

        draw_text(
            screen,
            "Panah / WASD: gerak   •   P: jeda",
            SMALL,
            theme["sub_ink"],
            (CX, 574)
        )

    # ===== 8.6 LAYAR PERMAINAN =====
    def draw(self):
        screen = self.screen
        theme = THEMES[self.theme_idx]

        for y in range(0, HEIGHT, 4):
            color = [
                a + (b - a) * y // HEIGHT
                for a, b in zip(
                    theme["bg_top"],
                    theme["bg_bot"]
                )
            ]

            pygame.draw.rect(
                screen, color, (0, y, WIDTH, 4)
            )

        if self.state == "MENU":
            self.draw_menu()
            return

        for x in range(COLS):
            for y in range(ROWS):
                pygame.draw.rect(
                    screen,
                    theme["grid_b"]
                    if (x + y) % 2
                    else theme["grid_a"],
                    (x * CELL, TOP + y * CELL, CELL, CELL)
                )

        pygame.draw.rect(
            screen,
            SKY if self.mode.wrap else CORAL,
            (0, TOP, COLS * CELL, ROWS * CELL),
            3
        )

        for food in self.foods:
            food.draw_at(
                screen, center_of(food.get_pos())
            )

        self.snake.draw(screen)

        for effect in self.effects:
            effect.draw(screen)

        best_scores = self.board.get_scores(self.mode.name)
        best = max([self.score] + best_scores[:1])

        labels = (
            f"Skor: {self.score}",
            f"Best: {best}",
            f"Panjang: {self.snake.get_length()}",
            self.mode.name,
        )

        for index, (label, accent) in enumerate(
            zip(labels, (APRICOT, HONEY, SAGE, SKY))
        ):
            draw_card(
                screen,
                (14 + index * 176, 16, 164, 46),
                theme["card"],
                accent,
                theme["shadow"],
                14
            )

            draw_text(
                screen,
                label,
                MID,
                theme["ink"],
                (96 + index * 176, 39)
            )

        if self.state == "PLAYING" and self.ready > 0:
            draw_card(
                screen,
                (CX - 42, 230, 84, 72),
                theme["card"],
                SAGE,
                theme["shadow"],
                20
            )

            draw_text(
                screen,
                str(math.ceil(self.ready / 0.5)),
                BIG,
                theme["ink"],
                (CX, 266)
            )

        if self.state in ("PAUSED", "OVER"):
            game_over = self.state == "OVER"
            accent = CORAL if game_over else SKY

            draw_card(
                screen,
                (120, 225, 480, 195),
                theme["card"],
                accent,
                theme["shadow"],
                22
            )

            draw_text(
                screen,
                "Permainan Selesai"
                if game_over
                else "Permainan Dijeda",
                BIG,
                accent,
                (CX, 270)
            )

            stats_text = "   •   ".join(
                f"{name}: {count}"
                for name, count in self.stats.items()
            )

            draw_text(
                screen,
                stats_text,
                MID,
                theme["ink"],
                (CX, 326)
            )

            draw_text(
                screen,
                "[R] Main Lagi   •   [M] Menu Utama"
                if game_over
                else "[P] Lanjut   •   [M] Menu Utama",
                MID,
                SAGE_DARK,
                (CX, 380)
            )

    # ===== 8.7 LOOP UTAMA =====
    def run(self):
        clock = pygame.time.Clock()
        running = True

        while running:
            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    self.key(event.key)

                elif (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                ):
                    self.click(event.pos)

                elif (
                    hasattr(pygame, "WINDOWFOCUSLOST")
                    and event.type == pygame.WINDOWFOCUSLOST
                    and self.state == "PLAYING"
                ):
                    self.state = "PAUSED"

            self.update(clock.tick(FPS) / 1000.0)
            self.draw()
            pygame.display.flip()

        pygame.quit()


# ===== 9. MENJALANKAN PROGRAM =====
if __name__ == "__main__":
    try:
        Game().run()
    except Exception:
        pygame.quit()
        raise
