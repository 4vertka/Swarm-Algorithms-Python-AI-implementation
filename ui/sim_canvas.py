"""
Simulation Canvas - Renders the swarm simulation with terrain, agents, trails, effects.
"""
import tkinter as tk
import math
import random
import os
from typing import List, Tuple, Optional, Dict
from PIL import Image, ImageTk, ImageDraw, ImageFilter
from core.agent import Agent
from utils.config import (
    CANVAS_WIDTH, CANVAS_HEIGHT, COLOR_BG, COLOR_ACCENT, COLOR_DANGER,
    COLOR_WARNING, COLOR_SUCCESS, COLOR_TEXT, COLOR_TEXT_DIM, COLOR_BORDER,
    ALGO_COLORS, ASSET_DIR, TRAIL_LENGTH
)
from utils.logger import get_logger

log = get_logger("SimCanvas")


class ParticleEffect:
    """A short-lived visual explosion particle."""
    def __init__(self, x, y, color, vx=0, vy=0, life=20):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.color = color
        self.life = life
        self.max_life = life

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.92
        self.vy *= 0.92
        self.life -= 1

    @property
    def alive(self):
        return self.life > 0

    @property
    def alpha_ratio(self):
        return self.life / self.max_life


class SimCanvas:
    """
    Main rendering canvas for the simulation.
    Handles drawing agents, terrain, trails, targets, obstacles, and effects.
    """

    def __init__(self, parent: tk.Widget, algo: str, width: int = CANVAS_WIDTH,
                 height: int = CANVAS_HEIGHT):
        self.parent = parent
        self.algo = algo
        self.width = width
        self.height = height
        self.color = ALGO_COLORS.get(algo, {}).get("primary", COLOR_ACCENT)
        self.trail_color = ALGO_COLORS.get(algo, {}).get("trail", "#333333")

        self._effects: List[ParticleEffect] = []
        self._target_pulse = 0.0
        self._frame_count = 0
        self._grid_visible = True
        self._trails_visible = True
        self._labels_visible = True
        self._show_influence = False

        self.canvas = tk.Canvas(
            parent, width=width, height=height,
            bg=COLOR_BG, highlightthickness=0,
            cursor="crosshair"
        )
        self.canvas.pack(side="left", fill="both", expand=True)

        self._terrain_img: Optional[ImageTk.PhotoImage] = None
        self._terrain_id = None
        self._agent_imgs: Dict[str, ImageTk.PhotoImage] = {}
        self._hive_img: Optional[ImageTk.PhotoImage] = None
        self._target_img: Optional[ImageTk.PhotoImage] = None

        self._load_assets()

    def _load_assets(self):
        """Load all pre-generated assets."""
        asset_map = {
            "wolf": "wolf.png",
            "alpha_wolf": "alpha_wolf.png",
            "bee": "bee.png",
            "firefly": "firefly.png",
            "particle": "particle.png",
        }
        for key, fname in asset_map.items():
            path = os.path.join(ASSET_DIR, fname)
            try:
                img = Image.open(path).convert("RGBA")
                self._agent_imgs[key] = ImageTk.PhotoImage(img)
            except Exception as e:
                log.warning(f"Could not load {fname}: {e}")

        try:
            t_path = os.path.join(ASSET_DIR, "terrain.png")
            raw = Image.open(t_path).convert("RGBA").resize((self.width, self.height))
            self._terrain_img = ImageTk.PhotoImage(raw)
        except Exception as e:
            log.warning(f"Terrain load failed: {e}")

        try:
            self._hive_img = ImageTk.PhotoImage(
                Image.open(os.path.join(ASSET_DIR, "hive.png")).convert("RGBA"))
            self._target_img = ImageTk.PhotoImage(
                Image.open(os.path.join(ASSET_DIR, "target.png")).convert("RGBA"))
        except Exception as e:
            log.warning(f"Icon load failed: {e}")

    def draw_frame(self, agents: List[Agent],
                   targets: List[Tuple[float, float]],
                   obstacles: List[Tuple[float, float, float]],
                   best_pos: Optional[Tuple[float, float]] = None,
                   gbest_pos: Optional[Tuple[float, float]] = None,
                   food_sources=None,
                   paused: bool = False):
        """Main draw call. Called every tick."""
        c = self.canvas
        c.delete("all")
        self._frame_count += 1
        self._target_pulse += 0.05

        # ── Background ─────────────────────────────────────────────────────
        if self._terrain_img:
            c.create_image(0, 0, image=self._terrain_img, anchor="nw",
                            tags="terrain")
        else:
            c.create_rectangle(0, 0, self.width, self.height, fill="#0a0e1a",
                                 outline="", tags="terrain")
            self._draw_fallback_bg(c)

        # ── Grid overlay ───────────────────────────────────────────────────
        if self._grid_visible:
            self._draw_grid(c)

        # ── Obstacles ──────────────────────────────────────────────────────
        for ox, oy, r in obstacles:
            self._draw_obstacle(c, ox, oy, r)

        # ── ABC food sources ───────────────────────────────────────────────
        if food_sources and self.algo == "bee":
            for fs in food_sources:
                fx, fy, fit, trial = fs
                intensity = max(0.2, 1.0 - trial / 50.0)
                self._draw_food_source(c, fx, fy, intensity)

        # ── Agent trails ───────────────────────────────────────────────────
        if self._trails_visible:
            for agent in agents:
                self._draw_trail(c, agent)

        # ── Best position line (GWO/PSO) ───────────────────────────────────
        if gbest_pos and self.algo == "particle":
            self._draw_gbest_beacon(c, gbest_pos[0], gbest_pos[1])

        if best_pos and self.algo == "wolf":
            self._draw_alpha_aura(c, best_pos[0], best_pos[1])

        # ── Influence circles (optional) ───────────────────────────────────
        if self._show_influence:
            self._draw_influence(c, agents)

        # ── Agents ─────────────────────────────────────────────────────────
        for i, agent in enumerate(agents):
            self._draw_agent(c, agent, i)

        # ── Targets ────────────────────────────────────────────────────────
        for tx, ty in targets:
            self._draw_target(c, tx, ty)

        # ── Particle effects ───────────────────────────────────────────────
        self._update_and_draw_effects(c)

        # ── PAUSED overlay ─────────────────────────────────────────────────
        if paused:
            c.create_rectangle(0, 0, self.width, self.height,
                                 fill="#111111", outline="", stipple="gray50")
            c.create_text(self.width // 2, self.height // 2,
                           text="⏸  PAUSED",
                           font=("Courier", 36, "bold"),
                           fill=COLOR_WARNING)
            c.create_text(self.width // 2, self.height // 2 + 50,
                           text="Press SPACE to resume",
                           font=("Courier", 14), fill=COLOR_TEXT_DIM)

        # ── Frame counter (top-left debug) ─────────────────────────────────
        c.create_text(8, 8, text=f"Frame {self._frame_count}",
                       font=("Courier", 7), fill=COLOR_TEXT_DIM, anchor="nw")

    def _draw_fallback_bg(self, c):
        """Draw a simple grid background if terrain image isn't available."""
        for x in range(0, self.width, 80):
            for y in range(0, self.height, 80):
                brightness = (math.sin(x * 0.02) * math.cos(y * 0.02) + 1) * 0.5
                gray = int(10 + brightness * 15)
                col = f"#{gray:02x}{gray + 2:02x}{gray + 5:02x}"
                c.create_rectangle(x, y, x + 80, y + 80, fill=col, outline="")

    def _draw_grid(self, c):
        """Subtle hex-like grid overlay."""
        step = 60
        for x in range(0, self.width + step, step):
            c.create_line(x, 0, x, self.height, fill="#1a1a2e", width=1)
        for y in range(0, self.height + step, step):
            c.create_line(0, y, self.width, y, fill="#1a1a2e", width=1)

    def _draw_obstacle(self, c, ox, oy, r):
        """Draw a rocky obstacle."""
        # Shadow
        c.create_oval(ox - r + 3, oy - r + 3, ox + r + 3, oy + r + 3,
                       fill="#0a0a0a", outline="")
        # Body
        c.create_oval(ox - r, oy - r, ox + r, oy + r,
                       fill="#2d3748", outline="#4a5568", width=2)
        # Highlight
        c.create_arc(ox - r + 4, oy - r + 4, ox + r - 4, oy + r - 4,
                      start=120, extent=80, style="arc",
                      outline="#718096", width=2)
        # Label
        c.create_text(ox, oy, text="⛰", font=("Arial", int(r * 0.8)))

    def _draw_food_source(self, c, fx, fy, intensity):
        """Draw a food source marker for ABC."""
        r = 10 + intensity * 8
        alpha_hex = format(int(intensity * 180), '02x')
        pulse_r = r + 4 * math.sin(self._target_pulse * 2)
        c.create_oval(fx - pulse_r, fy - pulse_r, fx + pulse_r, fy + pulse_r,
                       outline=f"#f59e0b", width=1, fill="")
        c.create_oval(fx - r, fy - r, fx + r, fy + r,
                       fill="#5c2a00", outline="#f59e0b", width=1)
        if intensity > 0.5:
            c.create_text(fx, fy - r - 8, text="🍯", font=("Arial", 8))

    def _draw_trail(self, c, agent: Agent):
        """Draw agent motion trail with fade."""
        trail = list(agent.trail)
        if len(trail) < 2:
            return
        n = len(trail)
        for i in range(1, n):
            ratio = i / n
            alpha = int(ratio * 100)
            width = max(1, int(ratio * 2.5))
            color_map = {
                "wolf": f"#{int(80 * ratio):02x}{int(20 * ratio):02x}{int(180 * ratio):02x}",
                "bee": f"#{int(200 * ratio):02x}{int(140 * ratio):02x}00",
                "firefly": f"#{int(60 * ratio):02x}{int(160 * ratio):02x}00",
                "particle": f"#00{int(130 * ratio):02x}{int(200 * ratio):02x}",
            }
            col = color_map.get(self.algo, "#444444")
            if i > 0:
                c.create_line(trail[i - 1][0], trail[i - 1][1],
                               trail[i][0], trail[i][1],
                               fill=col, width=width, smooth=True)

    def _draw_agent(self, c, agent: Agent, idx: int):
        """Draw a single agent with sprite or fallback."""
        x, y = agent.x, agent.y

        # Determine which sprite to use
        sprite_key = self.algo
        if self.algo == "wolf" and agent.role == "alpha":
            sprite_key = "alpha_wolf"

        img = self._agent_imgs.get(sprite_key)

        if img:
            c.create_image(int(x), int(y), image=img, anchor="center")
        else:
            self._draw_fallback_agent(c, agent, x, y)

        # Role indicator for wolf
        if self.algo == "wolf":
            role_colors = {
                "alpha": "#f59e0b", "beta": "#a78bfa",
                "delta": "#60a5fa", "omega": self.color
            }
            col = role_colors.get(agent.role, self.color)
            r = 5 if agent.role == "alpha" else 4
            c.create_oval(x - r, y - r, x + r, y + r,
                           fill=col, outline="white", width=1)

        elif self.algo == "bee":
            role_colors = {
                "employed": "#10b981", "onlooker": self.color, "scout": "#f87171"
            }
            col = role_colors.get(agent.role, self.color)
            r = 4
            c.create_oval(x - r, y - r, x + r, y + r,
                           fill=col, outline="white", width=1)

        elif self.algo == "firefly":
            # Glow effect using energy
            glow_r = int(8 + agent.energy * 12)
            col_intensity = int(100 + agent.energy * 155)
            glow_col = f"#{'%02x' % col_intensity}{'%02x' % col_intensity}00"
            c.create_oval(x - glow_r, y - glow_r, x + glow_r, y + glow_r,
                           fill="", outline=glow_col, width=2)
            r = 4
            dim = max(20, col_intensity // 4)
            inner_fill = f"#{'%02x' % dim}{'%02x' % dim}00"
            c.create_oval(x - r, y - r, x + r, y + r,
                           fill=inner_fill, outline=self.color, width=1)

        elif self.algo == "particle":
            # Velocity arrow
            spd = math.sqrt(agent.vx ** 2 + agent.vy ** 2)
            if spd > 0.5:
                scale = min(20, spd)
                ex = x + (agent.vx / spd) * scale
                ey = y + (agent.vy / spd) * scale
                c.create_line(x, y, ex, ey, fill="#06b6d4", width=2, arrow="last")
            r = 5
            energy_col = int(100 + agent.energy * 155)
            c.create_oval(x - r, y - r, x + r, y + r,
                           fill=f"#00{'%02x' % energy_col}ff",
                           outline="white", width=1)

        # Agent ID label
        if self._labels_visible and idx < 10:
            c.create_text(x + 8, y - 8, text=str(agent.id),
                           font=("Courier", 6), fill=COLOR_TEXT_DIM)

    def _draw_fallback_agent(self, c, agent: Agent, x, y):
        r = 6
        c.create_oval(x - r, y - r, x + r, y + r,
                       fill=self.color, outline="white", width=1)

    def _draw_target(self, c, tx, ty):
        """Draw an animated target marker."""
        pulse = math.sin(self._target_pulse) * 4
        if self._target_img:
            c.create_image(int(tx), int(ty), image=self._target_img, anchor="center")
        else:
            # Fallback animated rings
            for r, col in [(18 + pulse, "#7a1010"), (14, "#b01818"),
                            (9, "#d42020"), (4, "#ef4444")]:
                c.create_oval(tx - r, ty - r, tx + r, ty + r,
                               outline=col, width=2)
        c.create_text(tx, ty - 28, text="TARGET", font=("Courier", 7, "bold"),
                       fill=COLOR_DANGER)

    def _draw_gbest_beacon(self, c, gx, gy):
        """PSO global best position beacon."""
        pulse = abs(math.sin(self._target_pulse * 2))
        r = 15 + pulse * 10
        c.create_oval(gx - r, gy - r, gx + r, gy + r,
                       outline="#f59e0b", width=2, fill="")
        c.create_oval(gx - 6, gy - 6, gx + 6, gy + 6,
                       fill="#f59e0b", outline="white", width=1)
        c.create_text(gx, gy - 25, text="G-BEST", font=("Courier", 7, "bold"),
                       fill="#f59e0b")

    def _draw_alpha_aura(self, c, ax, ay):
        """GWO alpha wolf aura."""
        pulse = abs(math.sin(self._target_pulse * 1.5))
        for r, fill_col in [(30 + pulse * 8, "#3a2a00"), (20, "#5a3d00")]:
            c.create_oval(ax - r, ay - r, ax + r, ay + r,
                           fill=fill_col, outline="#7a5000")

    def _draw_influence(self, c, agents: List[Agent]):
        """Draw pairwise influence lines between nearby agents."""
        threshold = 150
        for i in range(len(agents)):
            for j in range(i + 1, len(agents)):
                dx = agents[i].x - agents[j].x
                dy = agents[i].y - agents[j].y
                d = math.sqrt(dx * dx + dy * dy)
                if d < threshold:
                    alpha = int((1 - d / threshold) * 40)
                    c.create_line(agents[i].x, agents[i].y,
                                   agents[j].x, agents[j].y,
                                   fill=self.color, width=1)

    def _update_and_draw_effects(self, c):
        """Update and draw short-lived particle effects."""
        alive = []
        for eff in self._effects:
            eff.update()
            if eff.alive:
                r = max(1, int(3 * eff.alpha_ratio))
                c.create_oval(eff.x - r, eff.y - r, eff.x + r, eff.y + r,
                               fill=eff.color, outline="")
                alive.append(eff)
        self._effects = alive

    def spawn_explosion(self, x: float, y: float, color: str = "#f59e0b",
                         count: int = 12):
        """Spawn burst of particles at location."""
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1, 4)
            self._effects.append(
                ParticleEffect(x, y, color,
                                vx=math.cos(angle) * speed,
                                vy=math.sin(angle) * speed,
                                life=random.randint(15, 30))
            )

    def toggle_grid(self):
        self._grid_visible = not self._grid_visible

    def toggle_trails(self):
        self._trails_visible = not self._trails_visible

    def toggle_labels(self):
        self._labels_visible = not self._labels_visible

    def toggle_influence(self):
        self._show_influence = not self._show_influence
