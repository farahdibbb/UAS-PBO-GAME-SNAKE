class Snake

# ===== CLASS ULAR =====
from collections import deque

class Snake:
    def __init__(self, speed):
        start_x = 15
        start_y = 11

        self._body = deque([
            (start_x, start_y),
            (start_x - 1, start_y),
            (start_x - 2, start_y)
        ])

        self._direction = (1, 0)
        self._next_direction = (1, 0)
        self._base_speed = float(speed)
        self._speed_bonus = 0
        self._bonus_time = 0
        self._grow_next = False

    def get_body(self):
        return list(self._body)

    def get_head(self):
        return self._body[0]

    def get_length(self):
        return len(self._body)

    def get_speed(self):
        return max(3, self._base_speed + self._speed_bonus)

    def set_base_speed(self, speed):
        self._base_speed = float(speed)

    def boost_speed(self, amount=3, duration=5):
        self._speed_bonus = amount
        self._bonus_time = duration

    def tick(self, dt):
        if self._bonus_time > 0:
            self._bonus_time -= dt
            if self._bonus_time <= 0:
                self._speed_bonus = 0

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

        if new_head in list(self._body)[:-1]:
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

            pygame.draw.rect(
                surf,
                color,
                rect,
                border_radius=7
            )

            if index == 0:
                cx = x * CELL + CELL // 2
                cy = TOP + y * CELL + CELL // 2

                pygame.draw.circle(
                    surf, WHITE, (cx - 4, cy - 3), 2
                )
                pygame.draw.circle(
                    surf, WHITE, (cx + 4, cy - 3), 2
                )
