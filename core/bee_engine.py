"""
Artificial Bee Colony (ABC) simulation engine.
Implements employed bees, onlooker bees, and scout bees.
"""
import math
import random
from typing import List, Tuple, Optional
from .agent import Agent
from utils.config import BeeConfig, CANVAS_WIDTH, CANVAS_HEIGHT
from utils.stats import SimStats


class ABCEngine:
    """
    ABC algorithm simulation engine.

    Phase 1 - Employed bees: exploit known food sources
    Phase 2 - Onlooker bees: select sources via roulette, exploit
    Phase 3 - Scout bees: abandon exhausted sources, explore randomly
    """

    def __init__(self, targets: List[Tuple[float, float]],
                 obstacles: List[Tuple[float, float, float]],
                 config: Optional[BeeConfig] = None):
        self.config = config or BeeConfig()
        self.targets = targets
        self.obstacles = obstacles
        self.bounds = (30.0, 30.0, float(CANVAS_WIDTH - 30), float(CANVAS_HEIGHT - 30))
        self.stats = SimStats()
        self.iteration = 0
        self.running = False
        self.agents: List[Agent] = []
        self.food_sources: List[Tuple[float, float, float, int]] = []  # x,y,fitness,trial
        self._init_agents()

    def _fitness(self, x: float, y: float) -> float:
        if not self.targets:
            return 0.0
        min_d = min(math.sqrt((x - tx) ** 2 + (y - ty) ** 2)
                    for tx, ty in self.targets)
        penalty = 0.0
        for ox, oy, r in self.obstacles:
            d = math.sqrt((x - ox) ** 2 + (y - oy) ** 2)
            if d < r:
                penalty += (r - d) * 5.0
        return min_d + penalty

    def _init_agents(self):
        self.agents.clear()
        self.food_sources.clear()
        x0, y0, x1, y1 = self.bounds
        total = self.config.employed_bees + self.config.onlooker_bees + self.config.scout_bees
        n_emp = self.config.employed_bees

        for i in range(total):
            x = random.uniform(x0, x1)
            y = random.uniform(y0, y1)
            a = Agent(i, x, y, self.bounds)
            if i < n_emp:
                a.role = "employed"
                fx, fy = x, y
                self.food_sources.append([fx, fy, self._fitness(fx, fy), 0])
            elif i < n_emp + self.config.onlooker_bees:
                a.role = "onlooker"
            else:
                a.role = "scout"
            self.agents.append(a)

    def step(self) -> bool:
        if self.iteration >= self.config.iterations:
            self.running = False
            return False

        x0, y0, x1, y1 = self.bounds
        n_emp = self.config.employed_bees
        employed = [a for a in self.agents if a.role == "employed"]
        onlookers = [a for a in self.agents if a.role == "onlooker"]
        scouts = [a for a in self.agents if a.role == "scout"]

        # ── Phase 1: Employed bees exploit food sources ──────────────────────
        for i, bee in enumerate(employed):
            if i >= len(self.food_sources):
                break
            fs = self.food_sources[i]
            # Generate neighbour solution
            j = random.randint(0, n_emp - 1)
            while j == i:
                j = random.randint(0, n_emp - 1)
            phi_x = random.uniform(-1, 1)
            phi_y = random.uniform(-1, 1)
            new_x = fs[0] + phi_x * (fs[0] - self.food_sources[j][0])
            new_y = fs[1] + phi_y * (fs[1] - self.food_sources[j][1])
            new_x = max(x0, min(x1, new_x))
            new_y = max(y0, min(y1, new_y))
            new_fit = self._fitness(new_x, new_y)

            if new_fit < fs[2]:
                fs[0], fs[1], fs[2], fs[3] = new_x, new_y, new_fit, 0
            else:
                fs[3] += 1

            # Animate toward food source smoothly
            bee.prev_x, bee.prev_y = bee.x, bee.y
            spd = self.config.speed
            dx, dy = fs[0] - bee.x, fs[1] - bee.y
            dist = math.sqrt(dx * dx + dy * dy) + 1e-9
            move = min(spd, dist)
            bee.x += (dx / dist) * move
            bee.y += (dy / dist) * move
            bee.clamp()
            bee.record_trail()
            bee.fitness = fs[2]

        # ── Phase 2: Onlooker bees select sources via roulette ────────────────
        total_fit = sum(1.0 / (1.0 + fs[2]) for fs in self.food_sources)
        probs = [(1.0 / (1.0 + fs[2])) / (total_fit + 1e-9) for fs in self.food_sources]

        for bee in onlookers:
            # Roulette selection
            r = random.random()
            cumulative = 0
            sel_idx = 0
            for idx, p in enumerate(probs):
                cumulative += p
                if r <= cumulative:
                    sel_idx = idx
                    break
            if sel_idx >= len(self.food_sources):
                sel_idx = 0
            fs = self.food_sources[sel_idx]

            j = random.randint(0, n_emp - 1)
            phi_x = random.uniform(-1, 1)
            phi_y = random.uniform(-1, 1)
            new_x = max(x0, min(x1, fs[0] + phi_x * (fs[0] - self.food_sources[j][0])))
            new_y = max(y0, min(y1, fs[1] + phi_y * (fs[1] - self.food_sources[j][1])))
            new_fit = self._fitness(new_x, new_y)
            if new_fit < fs[2]:
                fs[0], fs[1], fs[2], fs[3] = new_x, new_y, new_fit, 0

            # Move toward chosen food source
            bee.prev_x, bee.prev_y = bee.x, bee.y
            dx, dy = fs[0] - bee.x, fs[1] - bee.y
            dist = math.sqrt(dx * dx + dy * dy) + 1e-9
            move = min(self.config.speed * 0.8, dist)
            bee.x += (dx / dist) * move
            bee.y += (dy / dist) * move
            bee.clamp()
            bee.record_trail()
            bee.fitness = fs[2]

        # ── Phase 3: Scouts abandon & explore ────────────────────────────────
        exhausted = [i for i, fs in enumerate(self.food_sources)
                     if fs[3] > self.config.limit]
        for idx in exhausted:
            new_x = random.uniform(x0, x1)
            new_y = random.uniform(y0, y1)
            self.food_sources[idx] = [new_x, new_y, self._fitness(new_x, new_y), 0]

        for i, bee in enumerate(scouts):
            # Scouts roam randomly with slight bias toward unexplored regions
            bee.prev_x, bee.prev_y = bee.x, bee.y
            bee.x += random.gauss(0, self.config.speed * 1.5)
            bee.y += random.gauss(0, self.config.speed * 1.5)
            bee.clamp()
            bee.record_trail()
            bee.fitness = self._fitness(bee.x, bee.y)

        # Hive location = best food source
        all_fitnesses = [a.fitness for a in self.agents]
        all_pos = [(a.x, a.y) for a in self.agents]
        best = min(self.agents, key=lambda a: a.fitness)
        self.stats.update(all_pos, all_fitnesses, (best.x, best.y), best.fitness)

        self.iteration += 1
        return True

    def reset(self):
        self.iteration = 0
        self.running = False
        self.stats.reset()
        self._init_agents()

    @property
    def best_food_source(self) -> Optional[List]:
        if not self.food_sources:
            return None
        return min(self.food_sources, key=lambda fs: fs[2])

    @property
    def best_fitness(self) -> float:
        if not self.food_sources:
            return float("inf")
        return min(fs[2] for fs in self.food_sources)
