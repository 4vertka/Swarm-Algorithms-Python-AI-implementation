"""
Main menu screen for the Swarm Intelligence Simulator.
Displays algorithm selection, animated preview, and settings.
"""
import tkinter as tk
from tkinter import ttk
import math
import random
import os
from PIL import Image, ImageTk
from utils.config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, COLOR_BG, COLOR_SIDEBAR, COLOR_PANEL,
    COLOR_BORDER, COLOR_ACCENT, COLOR_ACCENT2, COLOR_SUCCESS, COLOR_WARNING,
    COLOR_TEXT, COLOR_TEXT_DIM, COLOR_TEXT_BRIGHT, ALGO_COLORS, ASSET_DIR
)
from utils.logger import get_logger

log = get_logger("MainMenu")

ALGO_INFO = {
    "wolf": {
        "name": "Grey Wolf Optimizer",
        "tag": "GWO",
        "color": ALGO_COLORS["wolf"]["primary"],
        "icon": "🐺",
        "desc": (
            "Mimics the social hierarchy and hunting strategy of grey wolves.\n"
            "Alpha leads, Beta & Delta guide, Omega wolves explore the space.\n"
            "Excellent balance of exploitation and exploration."
        ),
        "stats": {"Population": "30", "Hierarchy": "α/β/δ/ω", "Convergence": "Fast"},
    },
    "bee": {
        "name": "Artificial Bee Colony",
        "tag": "ABC",
        "color": ALGO_COLORS["bee"]["primary"],
        "icon": "🐝",
        "desc": (
            "Models the foraging behavior of a honey bee swarm.\n"
            "Employed bees exploit food sources, onlookers select\n"
            "quality sources, scouts discover new regions."
        ),
        "stats": {"Population": "45", "Roles": "3 types", "Convergence": "Moderate"},
    },
    "firefly": {
        "name": "Firefly Algorithm",
        "tag": "FA",
        "color": ALGO_COLORS["firefly"]["primary"],
        "icon": "✨",
        "desc": (
            "Inspired by the bioluminescent flashing of fireflies.\n"
            "Brighter (fitter) fireflies attract dimmer ones.\n"
            "Attractiveness decreases with distance squared."
        ),
        "stats": {"Population": "35", "Attraction": "β₀e^(-γr²)", "Convergence": "Smooth"},
    },
    "particle": {
        "name": "Particle Swarm Optimization",
        "tag": "PSO",
        "color": ALGO_COLORS["particle"]["primary"],
        "icon": "⚡",
        "desc": (
            "Particles fly through space guided by personal best\n"
            "and the global best found by the swarm.\n"
            "Fast convergence with inertia-based momentum."
        ),
        "stats": {"Population": "30", "Memory": "Personal+Global", "Convergence": "Very Fast"},
    },
}


class AnimatedParticle:
    """Background animation particle for menu screen."""
    def __init__(self, w: int, h: int, color: str):
        self.x = random.uniform(0, w)
        self.y = random.uniform(0, h)
        self.vx = random.uniform(-0.5, 0.5)
        self.vy = random.uniform(-0.5, 0.5)
        self.size = random.uniform(1, 3)
        self.alpha = random.uniform(0.3, 0.9)
        self.color = color
        self.w = w
        self.h = h

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.x %= self.w
        self.y %= self.h


class MainMenu:
    """Full-screen animated main menu."""

    def __init__(self, root: tk.Tk, on_start_callback):
        self.root = root
        self.on_start = on_start_callback
        self.selected_algo = tk.StringVar(value="wolf")
        self.frame = tk.Frame(root, bg=COLOR_BG, width=WINDOW_WIDTH, height=WINDOW_HEIGHT)
        self.frame.pack(fill="both", expand=True)
        self.frame.pack_propagate(False)

        self._bg_particles = []
        self._bg_canvas = None
        self._anim_id = None
        self._card_frames = {}
        self._pulse = 0.0

        self._load_assets()
        self._build_ui()
        self._init_particles()
        self._animate()
        log.info("Main menu initialised")

    def _load_assets(self):
        logo_path = os.path.join(ASSET_DIR, "logo.png")
        try:
            self._logo_img = ImageTk.PhotoImage(Image.open(logo_path))
        except Exception:
            self._logo_img = None

    def _build_ui(self):
        W, H = WINDOW_WIDTH, WINDOW_HEIGHT

        # Animated background canvas
        self._bg_canvas = tk.Canvas(self.frame, width=W, height=H,
                                    bg=COLOR_BG, highlightthickness=0)
        self._bg_canvas.place(x=0, y=0)

        # Overlay frame for UI
        self._ui = tk.Frame(self.frame, bg="", highlightthickness=0)
        self._ui.place(x=0, y=0, width=W, height=H)

        # ── Logo / title ───────────────────────────────────────────────────
        title_frame = tk.Frame(self._ui, bg=COLOR_BG)
        title_frame.pack(pady=(50, 10))

        if self._logo_img:
            tk.Label(title_frame, image=self._logo_img, bg=COLOR_BG).pack()
        else:
            tk.Label(title_frame, text="SWARM INTELLIGENCE SIMULATOR",
                     font=("Courier", 28, "bold"), bg=COLOR_BG,
                     fg=COLOR_ACCENT).pack()
            tk.Label(title_frame, text="v2.0  |  Wolf  •  Bee  •  Firefly  •  Particle",
                     font=("Courier", 12), bg=COLOR_BG, fg=COLOR_TEXT_DIM).pack(pady=4)

        # ── Algorithm cards ────────────────────────────────────────────────
        cards_frame = tk.Frame(self._ui, bg=COLOR_BG)
        cards_frame.pack(pady=20)

        for algo_key, info in ALGO_INFO.items():
            self._build_card(cards_frame, algo_key, info)

        # ── Bottom controls ────────────────────────────────────────────────
        ctrl = tk.Frame(self._ui, bg=COLOR_BG)
        ctrl.pack(pady=30)

        # Settings row
        settings_frame = tk.Frame(ctrl, bg=COLOR_BG)
        settings_frame.pack(pady=(0, 20))

        tk.Label(settings_frame, text="Speed:", font=("Courier", 11),
                 bg=COLOR_BG, fg=COLOR_TEXT_DIM).pack(side="left", padx=8)
        self.speed_var = tk.IntVar(value=5)
        speed_scale = tk.Scale(settings_frame, from_=1, to=10,
                                orient="horizontal", variable=self.speed_var,
                                bg=COLOR_PANEL, fg=COLOR_TEXT, troughcolor=COLOR_BORDER,
                                activebackground=COLOR_ACCENT, highlightthickness=0,
                                length=120, showvalue=True, font=("Courier", 9))
        speed_scale.pack(side="left", padx=4)

        tk.Label(settings_frame, text="Agents:", font=("Courier", 11),
                 bg=COLOR_BG, fg=COLOR_TEXT_DIM).pack(side="left", padx=8)
        self.agents_var = tk.IntVar(value=30)
        agents_scale = tk.Scale(settings_frame, from_=10, to=80,
                                 orient="horizontal", variable=self.agents_var,
                                 bg=COLOR_PANEL, fg=COLOR_TEXT, troughcolor=COLOR_BORDER,
                                 activebackground=COLOR_ACCENT, highlightthickness=0,
                                 length=120, showvalue=True, font=("Courier", 9))
        agents_scale.pack(side="left", padx=4)

        tk.Label(settings_frame, text="Targets:", font=("Courier", 11),
                 bg=COLOR_BG, fg=COLOR_TEXT_DIM).pack(side="left", padx=8)
        self.targets_var = tk.IntVar(value=3)
        targets_scale = tk.Scale(settings_frame, from_=1, to=6,
                                  orient="horizontal", variable=self.targets_var,
                                  bg=COLOR_PANEL, fg=COLOR_TEXT, troughcolor=COLOR_BORDER,
                                  activebackground=COLOR_ACCENT, highlightthickness=0,
                                  length=120, showvalue=True, font=("Courier", 9))
        targets_scale.pack(side="left", padx=4)

        # Launch button
        self._launch_btn = tk.Button(
            ctrl, text="  ▶  LAUNCH SIMULATION  ",
            font=("Courier", 16, "bold"),
            bg=COLOR_ACCENT, fg=COLOR_BG,
            activebackground=COLOR_ACCENT2, activeforeground="white",
            relief="flat", cursor="hand2",
            padx=30, pady=12,
            command=self._launch
        )
        self._launch_btn.pack()

        # Footer
        tk.Label(self._ui, text="Press ESC to quit  |  Space to pause  |  R to reset",
                 font=("Courier", 9), bg=COLOR_BG,
                 fg=COLOR_TEXT_DIM).pack(side="bottom", pady=10)

    def _build_card(self, parent, algo_key: str, info: dict):
        color = info["color"]
        is_selected = (self.selected_algo.get() == algo_key)

        card = tk.Frame(
            parent,
            bg=COLOR_PANEL if not is_selected else COLOR_BORDER,
            highlightbackground=color if is_selected else COLOR_BORDER,
            highlightthickness=2,
            relief="flat",
            width=260,
            height=280,
            cursor="hand2"
        )
        card.pack(side="left", padx=12)
        card.pack_propagate(False)

        self._card_frames[algo_key] = card

        # Click to select
        def select(event, k=algo_key):
            self.selected_algo.set(k)
            self._refresh_cards()

        card.bind("<Button-1>", select)
        for child in card.winfo_children():
            child.bind("<Button-1>", select)

        # Tag
        tag_bg = color
        tag_label = tk.Label(card, text=f" {info['tag']} ", font=("Courier", 11, "bold"),
                              bg=tag_bg, fg=COLOR_BG, padx=6)
        tag_label.pack(anchor="ne", padx=8, pady=(8, 0))
        tag_label.bind("<Button-1>", select)

        # Icon + name
        icon_label = tk.Label(card, text=info["icon"], font=("Arial", 28),
                               bg=COLOR_PANEL if not is_selected else COLOR_BORDER)
        icon_label.pack(pady=(4, 0))
        icon_label.bind("<Button-1>", select)

        name_label = tk.Label(card, text=info["name"], font=("Courier", 11, "bold"),
                               bg=COLOR_PANEL if not is_selected else COLOR_BORDER,
                               fg=color, wraplength=240, justify="center")
        name_label.pack(pady=(2, 4))
        name_label.bind("<Button-1>", select)

        # Description
        desc_label = tk.Label(card, text=info["desc"], font=("Courier", 8),
                               bg=COLOR_PANEL if not is_selected else COLOR_BORDER,
                               fg=COLOR_TEXT_DIM, wraplength=240, justify="left")
        desc_label.pack(padx=10, pady=2)
        desc_label.bind("<Button-1>", select)

        # Stats
        stats_frame = tk.Frame(card,
                                bg=COLOR_PANEL if not is_selected else COLOR_BORDER)
        stats_frame.pack(pady=8, padx=10, fill="x")
        stats_frame.bind("<Button-1>", select)

        for k, v in info["stats"].items():
            row = tk.Frame(stats_frame,
                           bg=COLOR_PANEL if not is_selected else COLOR_BORDER)
            row.pack(fill="x")
            tk.Label(row, text=f"{k}:", font=("Courier", 8),
                     bg=row["bg"], fg=COLOR_TEXT_DIM, anchor="w").pack(side="left")
            tk.Label(row, text=v, font=("Courier", 8, "bold"),
                     bg=row["bg"], fg=color, anchor="e").pack(side="right")

        if is_selected:
            sel_label = tk.Label(card, text="✓ SELECTED", font=("Courier", 9, "bold"),
                                  bg=COLOR_PANEL if not is_selected else COLOR_BORDER,
                                  fg=color)
            sel_label.pack(pady=4)

    def _refresh_cards(self):
        """Rebuild cards to reflect new selection."""
        for w in self._card_frames.values():
            w.destroy()
        self._card_frames.clear()
        cards_frame = None
        for child in self._ui.winfo_children():
            for grandchild in child.winfo_children():
                if isinstance(grandchild, tk.Frame):
                    cards_frame = grandchild
                    break
            if cards_frame:
                break
        # Easier: just rebuild entire UI
        for w in self._ui.winfo_children():
            w.destroy()
        self._build_ui()

    def _init_particles(self):
        colors = ["#001a22", "#0d0722", "#0d1a06", "#221500"]
        for _ in range(80):
            p = AnimatedParticle(WINDOW_WIDTH, WINDOW_HEIGHT,
                                  random.choice(colors))
            self._bg_particles.append(p)

    def _animate(self):
        if self._bg_canvas and self._bg_canvas.winfo_exists():
            c = self._bg_canvas
            c.delete("particle")
            self._pulse += 0.02
            for p in self._bg_particles:
                p.update()
                r = p.size
                c.create_oval(p.x - r, p.y - r, p.x + r, p.y + r,
                               fill=p.color, outline="", tags="particle")

            # Connection lines between nearby particles
            pts = [(p.x, p.y) for p in self._bg_particles]
            for i in range(0, len(pts) - 1, 3):
                for j in range(i + 1, min(i + 6, len(pts))):
                    dx = pts[i][0] - pts[j][0]
                    dy = pts[i][1] - pts[j][1]
                    if dx * dx + dy * dy < 8000:
                        c.create_line(pts[i][0], pts[i][1], pts[j][0], pts[j][1],
                                       fill="#0a1a22", tags="particle")

        self._anim_id = self.root.after(33, self._animate)

    def _launch(self):
        if self._anim_id:
            self.root.after_cancel(self._anim_id)
        self.frame.destroy()
        self.on_start(
            algo=self.selected_algo.get(),
            speed=self.speed_var.get(),
            num_agents=self.agents_var.get(),
            num_targets=self.targets_var.get()
        )

    def destroy(self):
        if self._anim_id:
            self.root.after_cancel(self._anim_id)
        if self.frame.winfo_exists():
            self.frame.destroy()
