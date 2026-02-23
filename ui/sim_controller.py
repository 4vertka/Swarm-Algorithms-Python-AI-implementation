"""
SimController - Orchestrates the simulation: ticks the engine, updates canvas, HUD.
"""
import tkinter as tk
import random
import math
from typing import List, Tuple, Optional, Callable

from core.wolf_engine import GWOEngine
from core.bee_engine import ABCEngine
from core.firefly_engine import FireflyEngine
from core.pso_engine import PSOEngine
from ui.sim_canvas import SimCanvas
from ui.hud import HUDPanel
from utils.config import (
    CANVAS_WIDTH, CANVAS_HEIGHT, WINDOW_WIDTH, WINDOW_HEIGHT,
    COLOR_BG, COLOR_SIDEBAR, OBSTACLE_COUNT, TICK_MS,
    WolfConfig, BeeConfig, FireflyConfig, ParticleConfig
)
from utils.logger import get_logger

log = get_logger("SimController")


def _rand_targets(n: int) -> List[Tuple[float, float]]:
    margin = 80
    return [(random.uniform(margin, CANVAS_WIDTH - margin),
             random.uniform(margin, CANVAS_HEIGHT - margin)) for _ in range(n)]


def _rand_obstacles(n: int, targets: List) -> List[Tuple[float, float, float]]:
    obs = []
    margin = 60
    for _ in range(n):
        for _ in range(20):  # try to avoid targets
            x = random.uniform(margin, CANVAS_WIDTH - margin)
            y = random.uniform(margin, CANVAS_HEIGHT - margin)
            r = random.uniform(20, 45)
            too_close = any(math.sqrt((x - tx) ** 2 + (y - ty) ** 2) < r + 60
                            for tx, ty in targets)
            if not too_close:
                obs.append((x, y, r))
                break
    return obs


class SimController:
    """
    Main simulation controller.
    Created when the user launches a simulation from the menu.
    """

    def __init__(self, root: tk.Tk, algo: str, speed: int = 5,
                 num_agents: int = 30, num_targets: int = 3,
                 on_back_to_menu: Optional[Callable] = None):
        self.root = root
        self.algo = algo
        self.speed_multiplier = speed
        self.on_back_to_menu = on_back_to_menu
        self._paused = False
        self._tick_id = None
        self._running = True

        # ── Main frame ──────────────────────────────────────────────────────
        self.frame = tk.Frame(root, bg=COLOR_BG)
        self.frame.pack(fill="both", expand=True)

        # ── Toolbar placeholder (packed first so it appears on top) ────────
        self._toolbar_placeholder = tk.Frame(self.frame, bg="#0d1224", height=28)
        self._toolbar_placeholder.pack(fill="x")
        self._toolbar_placeholder.pack_propagate(False)

        # ── Content (canvas + HUD) ──────────────────────────────────────────
        content = tk.Frame(self.frame, bg=COLOR_BG)
        content.pack(fill="both", expand=True)

        self.sim_canvas = SimCanvas(content, algo,
                                     width=CANVAS_WIDTH, height=CANVAS_HEIGHT)

        # ── Toolbar: now sim_canvas exists, fill in the placeholder ─────────
        self._build_toolbar()

        self.hud = HUDPanel(
            content, algo,
            on_pause=self._on_pause,
            on_reset=self._on_reset,
            on_menu=self._on_menu,
            on_add_target=self._add_target,
            on_speed_change=self._on_speed_change
        )
        self.hud.speed_var.set(speed)

        # ── Simulation world ────────────────────────────────────────────────
        self.targets: List[Tuple[float, float]] = _rand_targets(num_targets)
        self.obstacles: List[Tuple[float, float, float]] = \
            _rand_obstacles(OBSTACLE_COUNT, self.targets)

        # ── Engine ──────────────────────────────────────────────────────────
        self.engine = self._create_engine(algo, num_agents)

        # ── Key bindings ────────────────────────────────────────────────────
        self._bind_keys()

        # ── Canvas click to add target ──────────────────────────────────────
        self.sim_canvas.canvas.bind("<Button-1>", self._canvas_click)
        self.sim_canvas.canvas.bind("<Button-3>", self._canvas_right_click)

        # ── Start loop ──────────────────────────────────────────────────────
        self.engine.running = True
        self._tick()

        log.info(f"SimController started: algo={algo}, agents={num_agents}, "
                 f"targets={num_targets}")

    def _build_toolbar(self):
        """Top info bar - fills the pre-packed placeholder frame."""
        bar = self._toolbar_placeholder

        algo_labels = {
            "wolf": "🐺 GREY WOLF OPTIMIZER",
            "bee": "🐝 ARTIFICIAL BEE COLONY",
            "firefly": "✨ FIREFLY ALGORITHM",
            "particle": "⚡ PARTICLE SWARM OPTIMIZATION",
        }

        tk.Label(bar, text=algo_labels.get(self.algo, self.algo),
                 font=("Courier", 10, "bold"),
                 bg="#0d1224", fg="#00c8ff").pack(side="left", padx=12)

        # Toggle buttons
        toggles = [
            ("Grid", self.sim_canvas.toggle_grid),
            ("Trails", self.sim_canvas.toggle_trails),
            ("Labels", self.sim_canvas.toggle_labels),
            ("Influence", self.sim_canvas.toggle_influence),
        ]
        for label, cmd in toggles:
            tk.Button(bar, text=label, font=("Courier", 7),
                       bg="#1e3a5f", fg="#94a3b8",
                       activebackground="#2d4f7c", activeforeground="white",
                       relief="flat", padx=6, pady=2, cursor="hand2",
                       command=cmd).pack(side="right", padx=2, pady=2)

        tk.Label(bar, text="Right-click to add/remove target",
                 font=("Courier", 7), bg="#0d1224", fg="#475569").pack(
            side="right", padx=16)

    def _create_engine(self, algo: str, num_agents: int):
        cfg_map = {
            "wolf": (GWOEngine, WolfConfig(population=num_agents)),
            "bee": (ABCEngine, BeeConfig(
                employed_bees=max(5, num_agents // 2),
                onlooker_bees=max(5, num_agents // 3),
                scout_bees=max(2, num_agents // 6)
            )),
            "firefly": (FireflyEngine, FireflyConfig(population=num_agents)),
            "particle": (PSOEngine, ParticleConfig(population=num_agents)),
        }
        EngineClass, config = cfg_map.get(algo, (PSOEngine, ParticleConfig()))
        return EngineClass(self.targets, self.obstacles, config)

    def _bind_keys(self):
        self.root.bind("<space>", lambda e: self._toggle_pause())
        self.root.bind("<r>", lambda e: self._on_reset())
        self.root.bind("<R>", lambda e: self._on_reset())
        self.root.bind("<t>", lambda e: self._add_target())
        self.root.bind("<T>", lambda e: self._add_target())
        self.root.bind("<Escape>", lambda e: self._on_menu())
        self.root.bind("<g>", lambda e: self.sim_canvas.toggle_grid())
        self.root.bind("<l>", lambda e: self.sim_canvas.toggle_labels())
        self.root.bind("<i>", lambda e: self.sim_canvas.toggle_influence())

    def _tick(self):
        if not self._running:
            return

        if not self._paused:
            # Run multiple steps per frame based on speed
            steps = max(1, self.speed_multiplier // 2)
            for _ in range(steps):
                if not self.engine.step():
                    self.engine.running = False
                    break

        # Always render (even when paused)
        self._render()

        # Schedule next tick
        self._tick_id = self.root.after(TICK_MS, self._tick)

    def _render(self):
        agents = self.engine.agents
        stats = self.engine.stats

        # Get algo-specific extras
        best_pos = None
        gbest_pos = None
        food_sources = None

        if self.algo == "wolf":
            alpha = self.engine.alpha_agent
            best_pos = (alpha.x, alpha.y) if alpha else None
        elif self.algo == "particle":
            gbest_pos = (self.engine.gbest_x, self.engine.gbest_y)
        elif self.algo == "bee":
            food_sources = self.engine.food_sources

        self.sim_canvas.draw_frame(
            agents=agents,
            targets=self.targets,
            obstacles=self.obstacles,
            best_pos=best_pos,
            gbest_pos=gbest_pos,
            food_sources=food_sources,
            paused=self._paused
        )

        # Check if any agent reached a target (spawn effect)
        for agent in agents:
            for tx, ty in self.targets:
                if math.sqrt((agent.x - tx) ** 2 + (agent.y - ty) ** 2) < 20:
                    if random.random() < 0.02:  # occasional effect
                        self.sim_canvas.spawn_explosion(tx, ty, "#ef4444")

        # Update HUD
        self.hud.update(stats, self._paused)

    def _toggle_pause(self):
        self._paused = not self._paused

    def _on_pause(self, paused: bool):
        self._paused = paused

    def _on_reset(self):
        self.targets = _rand_targets(len(self.targets))
        self.obstacles = _rand_obstacles(OBSTACLE_COUNT, self.targets)
        self.engine.targets = self.targets
        self.engine.obstacles = self.obstacles
        self.engine.reset()
        self.engine.running = True
        self._paused = False
        log.info("Simulation reset")

    def _on_menu(self):
        self._running = False
        if self._tick_id:
            self.root.after_cancel(self._tick_id)
        self._unbind_keys()
        self.frame.destroy()
        if self.on_back_to_menu:
            self.on_back_to_menu()

    def _on_speed_change(self, speed: int):
        self.speed_multiplier = speed

    def _add_target(self):
        margin = 80
        tx = random.uniform(margin, CANVAS_WIDTH - margin)
        ty = random.uniform(margin, CANVAS_HEIGHT - margin)
        self.targets.append((tx, ty))
        self.engine.targets = self.targets
        self.sim_canvas.spawn_explosion(tx, ty, "#ef4444", count=8)
        log.info(f"Added target at ({tx:.0f}, {ty:.0f})")

    def _canvas_click(self, event):
        """Left click: show info at click position."""
        pass  # Could add click-to-place target here

    def _canvas_right_click(self, event):
        """Right click: add target at cursor."""
        x, y = event.x, event.y
        # Check if clicking on existing target to remove it
        for i, (tx, ty) in enumerate(self.targets):
            if math.sqrt((x - tx) ** 2 + (y - ty) ** 2) < 25:
                if len(self.targets) > 1:
                    self.targets.pop(i)
                    self.engine.targets = self.targets
                    log.info(f"Removed target at ({tx:.0f}, {ty:.0f})")
                return
        # Otherwise add new target
        self.targets.append((float(x), float(y)))
        self.engine.targets = self.targets
        self.sim_canvas.spawn_explosion(x, y, "#ef4444", count=10)
        log.info(f"Added target at ({x}, {y})")

    def _unbind_keys(self):
        for key in ["<space>", "<r>", "<R>", "<t>", "<T>",
                    "<Escape>", "<g>", "<l>", "<i>"]:
            try:
                self.root.unbind(key)
            except Exception:
                pass
