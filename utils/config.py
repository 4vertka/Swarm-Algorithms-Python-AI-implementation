"""
Configuration and constants for the Swarm Intelligence Simulator.
"""
from dataclasses import dataclass, field
from typing import Tuple
import os

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET_DIR = os.path.join(BASE_DIR, "assets")

# ─── Display ──────────────────────────────────────────────────────────────────
WINDOW_TITLE = "Swarm Intelligence Simulator v2.0"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 800
CANVAS_WIDTH = 980
CANVAS_HEIGHT = 740
SIDEBAR_WIDTH = 280
FPS_TARGET = 60
TICK_MS = 16  # ~60fps

# ─── Colors (dark UI theme) ───────────────────────────────────────────────────
COLOR_BG = "#0a0e1a"
COLOR_SIDEBAR = "#0d1224"
COLOR_PANEL = "#111827"
COLOR_BORDER = "#1e3a5f"
COLOR_ACCENT = "#00c8ff"
COLOR_ACCENT2 = "#7c3aed"
COLOR_SUCCESS = "#10b981"
COLOR_WARNING = "#f59e0b"
COLOR_DANGER = "#ef4444"
COLOR_TEXT = "#e2e8f0"
COLOR_TEXT_DIM = "#64748b"
COLOR_TEXT_BRIGHT = "#f8fafc"

# Algorithm accent colors
ALGO_COLORS = {
    "wolf":     {"primary": "#a855f7", "secondary": "#7c3aed", "trail": "#6b21a8"},
    "bee":      {"primary": "#f59e0b", "secondary": "#d97706", "trail": "#92400e"},
    "firefly":  {"primary": "#84cc16", "secondary": "#65a30d", "trail": "#3f6212"},
    "particle": {"primary": "#06b6d4", "secondary": "#0891b2", "trail": "#164e63"},
}

# ─── Algorithm Defaults ───────────────────────────────────────────────────────
@dataclass
class WolfConfig:
    population: int = 30
    alpha_count: int = 1
    beta_count: int = 3
    a_decay: float = 0.02          # 'a' parameter decays 0→2 over iterations
    iterations: int = 500
    speed: float = 8.0
    name: str = "Grey Wolf Optimizer"
    description: str = (
        "GWO mimics the hunting hierarchy of grey wolves. "
        "Alpha leads, Beta and Delta guide, Omega explores."
    )

@dataclass
class BeeConfig:
    employed_bees: int = 20
    onlooker_bees: int = 20
    scout_bees: int = 5
    limit: int = 50                # abandon limit
    iterations: int = 500
    speed: float = 7.0
    name: str = "Artificial Bee Colony"
    description: str = (
        "ABC splits bees into employed, onlooker, and scout roles "
        "to balance exploitation and exploration."
    )

@dataclass
class FireflyConfig:
    population: int = 35
    alpha: float = 0.2             # randomness
    beta0: float = 1.0             # attractiveness
    gamma: float = 1.0             # light absorption
    iterations: int = 500
    speed: float = 6.0
    name: str = "Firefly Algorithm"
    description: str = (
        "Fireflies are attracted to brighter peers. "
        "Brightness represents fitness; distance reduces attraction."
    )

@dataclass
class ParticleConfig:
    population: int = 30
    w: float = 0.7                 # inertia
    c1: float = 1.5                # cognitive
    c2: float = 1.5                # social
    v_max: float = 12.0
    iterations: int = 500
    speed: float = 10.0
    name: str = "Particle Swarm Optimization"
    description: str = (
        "Particles fly through the search space guided by their own "
        "best position and the swarm's global best."
    )

# ─── Simulation ───────────────────────────────────────────────────────────────
OBJECTIVE_COUNT = 3          # Number of objective targets on map
OBSTACLE_COUNT = 12          # Static obstacles
TRAIL_LENGTH = 60            # Steps to keep in trail history
STATS_HISTORY = 200          # Iterations of stats to chart
