"""Base agent class shared by all swarm algorithms."""
import math
import random
from collections import deque
from typing import Tuple, Optional


class Agent:
    """Represents a single agent in the swarm."""

    def __init__(self, agent_id: int, x: float, y: float,
                 bounds: Tuple[float, float, float, float],
                 trail_len: int = 60):
        self.id = agent_id
        self.x = x
        self.y = y
        self.prev_x = x
        self.prev_y = y
        self.vx: float = 0.0
        self.vy: float = 0.0
        self.bounds = bounds          # (x_min, y_min, x_max, y_max)
        self.fitness: float = float("inf")
        self.best_fitness: float = float("inf")
        self.best_x: float = x
        self.best_y: float = y
        self.trail: deque = deque(maxlen=trail_len)
        self.role: str = "worker"     # e.g., alpha/beta/delta/omega, employed/onlooker/scout
        self.energy: float = 1.0      # 0-1, affects visual brightness
        self.is_active: bool = True
        self.target_idx: Optional[int] = None  # index of nearest target
        self.highlight: bool = False   # visual highlight flag

    def clamp(self):
        x0, y0, x1, y1 = self.bounds
        self.x = max(x0, min(x1, self.x))
        self.y = max(y0, min(y1, self.y))

    def record_trail(self):
        self.trail.append((self.x, self.y))

    def distance_to(self, other: "Agent") -> float:
        dx = self.x - other.x
        dy = self.y - other.y
        return math.sqrt(dx * dx + dy * dy)

    def distance_to_point(self, px: float, py: float) -> float:
        dx = self.x - px
        dy = self.y - py
        return math.sqrt(dx * dx + dy * dy)

    def move_toward(self, tx: float, ty: float, speed: float):
        dx = tx - self.x
        dy = ty - self.y
        dist = math.sqrt(dx * dx + dy * dy) + 1e-9
        self.vx = (dx / dist) * speed
        self.vy = (dy / dist) * speed
        self.prev_x, self.prev_y = self.x, self.y
        self.x += self.vx
        self.y += self.vy
        self.clamp()
        self.record_trail()
