"""
Particle Swarm Optimization (PSO) simulation engine.
Classic PSO with inertia weight, cognitive and social components.
"""
import math
import random
from typing import List, Tuple, Optional
from .agent import Agent
from utils.config import ParticleConfig, CANVAS_WIDTH, CANVAS_HEIGHT
from utils.stats import SimStats


class PSOEngine:
    """
    PSO simulation engine.

    Velocity update: v(t+1) = w*v(t) + c1*r1*(pbest - x) + c2*r2*(gbest - x)
    Position update: x(t+1) = x(t) + v(t+1)
    """

    def __init__(self, targets: List[Tuple[float, float]],
                 obstacles: List[Tuple[float, float, float]],
                 config: Optional[ParticleConfig] = None):
        self.config = config or ParticleConfig()
        self.targets = targets
        self.obstacles = obstacles
        self.bounds = (30.0, 30.0, float(CANVAS_WIDTH - 30), float(CANVAS_HEIGHT - 30))
        self.stats = SimStats()
        self.iteration = 0
        self.running = False
        self.agents: List[Agent] = []
        self.gbest_x: float = 0.0
        self.gbest_y: float = 0.0
        self.gbest_fitness: float = float("inf")
        self._velocity_trails: List[Tuple[float, float]] = []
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
        self._velocity_trails.clear()
        x0, y0, x1, y1 = self.bounds
        v_max = self.config.v_max

        self.gbest_fitness = float("inf")

        for i in range(self.config.population):
            x = random.uniform(x0, x1)
            y = random.uniform(y0, y1)
            a = Agent(i, x, y, self.bounds)
            a.role = "particle"
            a.vx = random.uniform(-v_max, v_max)
            a.vy = random.uniform(-v_max, v_max)
            a.fitness = self._fitness(x, y)
            a.best_fitness = a.fitness
            a.best_x, a.best_y = x, y

            if a.fitness < self.gbest_fitness:
                self.gbest_fitness = a.fitness
                self.gbest_x, self.gbest_y = x, y

            self.agents.append(a)
            self._velocity_trails.append((a.vx, a.vy))

    def step(self) -> bool:
        if self.iteration >= self.config.iterations:
            self.running = False
            return False

        w = self.config.w
        c1 = self.config.c1
        c2 = self.config.c2
        v_max = self.config.v_max
        x0, y0, x1, y1 = self.bounds

        for i, particle in enumerate(self.agents):
            r1_x, r1_y = random.random(), random.random()
            r2_x, r2_y = random.random(), random.random()

            # Velocity update
            cog_x = c1 * r1_x * (particle.best_x - particle.x)
            cog_y = c1 * r1_y * (particle.best_y - particle.y)
            soc_x = c2 * r2_x * (self.gbest_x - particle.x)
            soc_y = c2 * r2_y * (self.gbest_y - particle.y)

            particle.vx = w * particle.vx + cog_x + soc_x
            particle.vy = w * particle.vy + cog_y + soc_y

            # Clamp velocity
            v_mag = math.sqrt(particle.vx ** 2 + particle.vy ** 2)
            if v_mag > v_max:
                particle.vx = (particle.vx / v_mag) * v_max
                particle.vy = (particle.vy / v_mag) * v_max

            # Position update
            particle.prev_x, particle.prev_y = particle.x, particle.y
            particle.x += particle.vx
            particle.y += particle.vy

            # Boundary handling (reflecting)
            if particle.x < x0:
                particle.x = x0
                particle.vx *= -0.5
            if particle.x > x1:
                particle.x = x1
                particle.vx *= -0.5
            if particle.y < y0:
                particle.y = y0
                particle.vy *= -0.5
            if particle.y > y1:
                particle.y = y1
                particle.vy *= -0.5

            particle.record_trail()
            particle.fitness = self._fitness(particle.x, particle.y)

            # Update personal best
            if particle.fitness < particle.best_fitness:
                particle.best_fitness = particle.fitness
                particle.best_x, particle.best_y = particle.x, particle.y

            # Update global best
            if particle.fitness < self.gbest_fitness:
                self.gbest_fitness = particle.fitness
                self.gbest_x, self.gbest_y = particle.x, particle.y
                particle.highlight = True
            else:
                particle.highlight = False

            # Visual: energy based on velocity magnitude
            particle.energy = min(1.0, v_mag / v_max)
            self._velocity_trails[i] = (particle.vx, particle.vy)

        fitnesses = [a.fitness for a in self.agents]
        self.stats.update([(a.x, a.y) for a in self.agents],
                          fitnesses, (self.gbest_x, self.gbest_y), self.gbest_fitness)
        self.iteration += 1
        return True

    def reset(self):
        self.iteration = 0
        self.running = False
        self.stats.reset()
        self._init_agents()

    def get_velocity(self, idx: int) -> Tuple[float, float]:
        if idx < len(self._velocity_trails):
            return self._velocity_trails[idx]
        return (0.0, 0.0)

    @property
    def best_particle(self) -> Optional[Agent]:
        if not self.agents:
            return None
        return min(self.agents, key=lambda a: a.fitness)

    @property
    def best_fitness(self) -> float:
        return self.gbest_fitness
