"""Real-time statistics tracker for swarm simulations."""
from collections import deque
from typing import List, Optional
import time
import math


class SimStats:
    """Tracks performance metrics for a running simulation."""

    def __init__(self, history_len: int = 200):
        self.history_len = history_len
        self.reset()

    def reset(self):
        self.iteration = 0
        self.best_fitness_history: deque = deque(maxlen=self.history_len)
        self.avg_fitness_history: deque = deque(maxlen=self.history_len)
        self.diversity_history: deque = deque(maxlen=self.history_len)
        self.best_fitness: float = float("inf")
        self.best_position: Optional[tuple] = None
        self.targets_found: int = 0
        self.total_distance: float = 0.0
        self.start_time: float = time.time()
        self.elapsed_time: float = 0.0
        self.fps: float = 0.0
        self._frame_times: deque = deque(maxlen=30)
        self._last_frame: float = time.time()

    def update(self, positions: list, fitnesses: list, best_pos: tuple, best_fit: float):
        self.iteration += 1
        self.elapsed_time = time.time() - self.start_time

        # FPS tracking
        now = time.time()
        self._frame_times.append(now - self._last_frame)
        self._last_frame = now
        if self._frame_times:
            self.fps = 1.0 / (sum(self._frame_times) / len(self._frame_times) + 1e-9)

        self.best_fitness = best_fit
        self.best_position = best_pos
        self.best_fitness_history.append(best_fit)

        if fitnesses:
            avg = sum(fitnesses) / len(fitnesses)
            self.avg_fitness_history.append(avg)

            # Diversity: mean pairwise distance (sampled)
            n = len(positions)
            if n > 1:
                sample = positions[:min(n, 15)]
                dists = []
                for i in range(len(sample)):
                    for j in range(i + 1, len(sample)):
                        dx = sample[i][0] - sample[j][0]
                        dy = sample[i][1] - sample[j][1]
                        dists.append(math.sqrt(dx * dx + dy * dy))
                self.diversity_history.append(sum(dists) / len(dists) if dists else 0)

    def get_convergence_rate(self) -> float:
        """Returns 0-1 convergence (1=converged)."""
        h = list(self.best_fitness_history)
        if len(h) < 10:
            return 0.0
        recent = h[-10:]
        spread = max(recent) - min(recent)
        return max(0.0, 1.0 - min(spread / (abs(h[0]) + 1e-9), 1.0))

    def format_time(self) -> str:
        s = int(self.elapsed_time)
        return f"{s // 60:02d}:{s % 60:02d}"
