"""
Firefly Algorithm (FA) simulation engine.
Fireflies attract each other based on brightness (fitness).
"""
import math
import random
from typing import List, Tuple, Optional
from .agent import Agent
from utils.config import FireflyConfig, CANVAS_WIDTH, CANVAS_HEIGHT
from utils.stats import SimStats


class FireflyEngine:
    """
    Firefly Algorithm simulation engine.

    Each firefly moves toward brighter fireflies.
    Brightness I(r) = I0 * exp(-gamma * r^2)
    Movement: xi += beta * exp(-gamma * r^2) * (xj - xi) + alpha * epsilon
    """

    def __init__(self, targets: List[Tuple[float, float]],
                 obstacles: List[Tuple[float, float, float]],
                 config: Optional[FireflyConfig] = None):
        self.config = config or FireflyConfig()
        self.targets = targets
        self.obstacles = obstacles
        self.bounds = (30.0, 30.0, float(CANVAS_WIDTH - 30), float(CANVAS_HEIGHT - 30))
        self.stats = SimStats()
        self.iteration = 0
        self.running = False
        self.agents: List[Agent] = []
        self._glow_timers: List[float] = []
        self._init_agents()

    def _fitness(self, x: float, y: float) -> float:
        """Lower = better (distance to nearest target)."""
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

    def _brightness(self, fitness: float) -> float:
        """Convert fitness to brightness (higher = brighter = better)."""
        return 1.0 / (1.0 + fitness)

    def _init_agents(self):
        self.agents.clear()
        self._glow_timers.clear()
        x0, y0, x1, y1 = self.bounds
        for i in range(self.config.population):
            x = random.uniform(x0, x1)
            y = random.uniform(y0, y1)
            a = Agent(i, x, y, self.bounds)
            a.role = "firefly"
            a.fitness = self._fitness(x, y)
            a.energy = self._brightness(a.fitness)
            self.agents.append(a)
            self._glow_timers.append(random.uniform(0, math.pi * 2))

    def step(self) -> bool:
        if self.iteration >= self.config.iterations:
            self.running = False
            return False

        alpha = self.config.alpha
        beta0 = self.config.beta0
        gamma = self.config.gamma

        # Normalise glow scale to canvas size
        canvas_diag = math.sqrt(CANVAS_WIDTH ** 2 + CANVAS_HEIGHT ** 2)
        gamma_scaled = gamma / (canvas_diag * 0.01) ** 2

        n = len(self.agents)
        new_positions = [(a.x, a.y) for a in self.agents]

        for i in range(n):
            fi = self.agents[i]
            I_i = self._brightness(fi.fitness)
            nx, ny = fi.x, fi.y

            for j in range(n):
                if i == j:
                    continue
                fj = self.agents[j]
                I_j = self._brightness(fj.fitness)

                if I_j > I_i:  # j is brighter, i moves toward j
                    r2 = (fi.x - fj.x) ** 2 + (fi.y - fj.y) ** 2
                    beta = beta0 * math.exp(-gamma_scaled * r2)
                    noise_x = alpha * (random.random() - 0.5) * CANVAS_WIDTH * 0.05
                    noise_y = alpha * (random.random() - 0.5) * CANVAS_HEIGHT * 0.05
                    # Clamp movement speed
                    spd = self.config.speed
                    move_x = beta * (fj.x - fi.x) + noise_x
                    move_y = beta * (fj.y - fi.y) + noise_y
                    move_len = math.sqrt(move_x ** 2 + move_y ** 2) + 1e-9
                    if move_len > spd:
                        move_x = (move_x / move_len) * spd
                        move_y = (move_y / move_len) * spd
                    nx += move_x
                    ny += move_y

            new_positions[i] = (nx, ny)

        # Apply positions
        for i, agent in enumerate(self.agents):
            nx, ny = new_positions[i]
            agent.prev_x, agent.prev_y = agent.x, agent.y
            agent.x, agent.y = nx, ny
            agent.clamp()
            agent.record_trail()
            agent.fitness = self._fitness(agent.x, agent.y)
            agent.energy = self._brightness(agent.fitness)

            # Update glow animation timer
            self._glow_timers[i] += 0.15

        # Rank for visual highlight
        sorted_ff = sorted(self.agents, key=lambda a: a.fitness)
        for i, a in enumerate(sorted_ff):
            a.highlight = (i == 0)

        fitnesses = [a.fitness for a in self.agents]
        best = sorted_ff[0]
        self.stats.update([(a.x, a.y) for a in self.agents],
                          fitnesses, (best.x, best.y), best.fitness)
        self.iteration += 1
        return True

    def get_glow_intensity(self, idx: int) -> float:
        """Returns pulsing glow 0-1 for firefly at index."""
        t = self._glow_timers[idx] if idx < len(self._glow_timers) else 0
        base = self.agents[idx].energy if idx < len(self.agents) else 0.5
        return base * (0.7 + 0.3 * math.sin(t))

    def reset(self):
        self.iteration = 0
        self.running = False
        self.stats.reset()
        self._init_agents()

    @property
    def brightest_agent(self) -> Optional[Agent]:
        if not self.agents:
            return None
        return min(self.agents, key=lambda a: a.fitness)

    @property
    def best_fitness(self) -> float:
        return min((a.fitness for a in self.agents), default=float("inf"))
