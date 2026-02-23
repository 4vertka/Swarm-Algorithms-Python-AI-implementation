"""
Grey Wolf Optimizer (GWO) simulation engine.
Implements the full GWO algorithm with alpha/beta/delta/omega hierarchy.
"""
import math
import random
from typing import List, Tuple, Optional
from .agent import Agent
from utils.config import WolfConfig, CANVAS_WIDTH, CANVAS_HEIGHT
from utils.stats import SimStats


class GWOEngine:
    """
    Grey Wolf Optimizer engine for interactive simulation.

    Hierarchy:
        Alpha  - best solution (leads the hunt)
        Beta   - second best (assists alpha)
        Delta  - third best (guides omegas)
        Omega  - remaining wolves (explore/follow)
    """

    def __init__(self, targets: List[Tuple[float, float]],
                 obstacles: List[Tuple[float, float, float]],
                 config: Optional[WolfConfig] = None):
        self.config = config or WolfConfig()
        self.targets = targets
        self.obstacles = obstacles
        self.bounds = (30.0, 30.0, float(CANVAS_WIDTH - 30), float(CANVAS_HEIGHT - 30))
        self.stats = SimStats()
        self.iteration = 0
        self.running = False
        self.agents: List[Agent] = []
        self._init_agents()

    def _init_agents(self):
        self.agents.clear()
        x0, y0, x1, y1 = self.bounds
        n = self.config.population
        for i in range(n):
            x = random.uniform(x0, x1)
            y = random.uniform(y0, y1)
            a = Agent(i, x, y, self.bounds)
            a.role = "omega"
            self.agents.append(a)
        self._evaluate_all()
        self._update_hierarchy()

    def _fitness(self, x: float, y: float) -> float:
        """Fitness = distance to nearest target (minimise)."""
        if not self.targets:
            return 0.0
        min_d = min(math.sqrt((x - tx) ** 2 + (y - ty) ** 2)
                    for tx, ty in self.targets)
        # Obstacle penalty
        penalty = 0.0
        for ox, oy, r in self.obstacles:
            d = math.sqrt((x - ox) ** 2 + (y - oy) ** 2)
            if d < r:
                penalty += (r - d) * 5.0
        return min_d + penalty

    def _evaluate_all(self):
        for a in self.agents:
            a.fitness = self._fitness(a.x, a.y)
            if a.fitness < a.best_fitness:
                a.best_fitness = a.fitness
                a.best_x, a.best_y = a.x, a.y

    def _update_hierarchy(self):
        sorted_agents = sorted(self.agents, key=lambda a: a.fitness)
        for i, a in enumerate(sorted_agents):
            if i == 0:
                a.role = "alpha"
                a.highlight = True
            elif i < 1 + self.config.beta_count:
                a.role = "beta"
                a.highlight = False
            elif i < 1 + self.config.beta_count + 3:
                a.role = "delta"
                a.highlight = False
            else:
                a.role = "omega"
                a.highlight = False
        return sorted_agents[0]  # alpha

    def step(self) -> bool:
        """Advance one GWO iteration. Returns False when done."""
        if self.iteration >= self.config.iterations:
            self.running = False
            return False

        max_iter = self.config.iterations
        a_param = 2.0 - self.iteration * (2.0 / max_iter)  # linearly decreases 2→0

        sorted_agents = sorted(self.agents, key=lambda ag: ag.fitness)
        alpha = sorted_agents[0]
        beta = sorted_agents[1] if len(sorted_agents) > 1 else alpha
        delta = sorted_agents[2] if len(sorted_agents) > 2 else beta

        for wolf in self.agents:
            if wolf.role in ("alpha",):
                # Alpha still nudges toward best target
                tx, ty = self._best_target_for(wolf)
                wolf.move_toward(tx, ty, self.config.speed * 0.4)
                continue

            # GWO position update equations
            new_x, new_y = self._gwo_update(wolf, alpha, beta, delta, a_param)
            wolf.prev_x, wolf.prev_y = wolf.x, wolf.y
            wolf.x, wolf.y = new_x, new_y
            wolf.clamp()
            wolf.record_trail()

            # Evaluate
            wolf.fitness = self._fitness(wolf.x, wolf.y)
            if wolf.fitness < wolf.best_fitness:
                wolf.best_fitness = wolf.fitness
                wolf.best_x, wolf.best_y = wolf.x, wolf.y

        self._update_hierarchy()

        # Stats
        fitnesses = [a.fitness for a in self.agents]
        best = sorted_agents[0]
        self.stats.update([(a.x, a.y) for a in self.agents],
                          fitnesses, (best.x, best.y), best.fitness)

        self.iteration += 1
        return True

    def _gwo_update(self, wolf: Agent, alpha: Agent, beta: Agent,
                    delta: Agent, a: float) -> Tuple[float, float]:
        def component(leader_x, wolf_x):
            r1, r2 = random.random(), random.random()
            A = 2 * a * r1 - a
            C = 2 * r2
            D = abs(C * leader_x - wolf_x)
            return leader_x - A * D

        x1 = component(alpha.x, wolf.x)
        y1 = component(alpha.y, wolf.y)
        x2 = component(beta.x, wolf.x)
        y2 = component(beta.y, wolf.y)
        x3 = component(delta.x, wolf.x)
        y3 = component(delta.y, wolf.y)

        new_x = (x1 + x2 + x3) / 3.0
        new_y = (y1 + y2 + y3) / 3.0
        return new_x, new_y

    def _best_target_for(self, agent: Agent) -> Tuple[float, float]:
        if not self.targets:
            return agent.x, agent.y
        return min(self.targets, key=lambda t: math.sqrt(
            (agent.x - t[0]) ** 2 + (agent.y - t[1]) ** 2))

    def reset(self):
        self.iteration = 0
        self.running = False
        self.stats.reset()
        self._init_agents()

    @property
    def alpha_agent(self) -> Optional[Agent]:
        for a in self.agents:
            if a.role == "alpha":
                return a
        return None

    @property
    def best_fitness(self) -> float:
        return min((a.fitness for a in self.agents), default=float("inf"))
