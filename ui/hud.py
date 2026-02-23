"""
HUD Sidebar Panel - Real-time statistics, controls, and mini-chart.
"""
import tkinter as tk
from tkinter import ttk
import math
from typing import List, Optional
from utils.config import (
    SIDEBAR_WIDTH, CANVAS_HEIGHT, COLOR_BG, COLOR_SIDEBAR, COLOR_PANEL,
    COLOR_BORDER, COLOR_ACCENT, COLOR_TEXT, COLOR_TEXT_DIM, COLOR_TEXT_BRIGHT,
    COLOR_SUCCESS, COLOR_WARNING, COLOR_DANGER, ALGO_COLORS, CANVAS_WIDTH
)
from utils.stats import SimStats


class HUDPanel:
    """
    Right-side HUD panel showing:
    - Algorithm info & iteration counter
    - Real-time convergence chart
    - Agent statistics
    - Parameter display
    - Control buttons
    """

    def __init__(self, parent: tk.Widget, algo: str,
                 on_pause, on_reset, on_menu, on_add_target, on_speed_change):
        self.parent = parent
        self.algo = algo
        self.on_pause = on_pause
        self.on_reset = on_reset
        self.on_menu = on_menu
        self.on_add_target = on_add_target
        self.on_speed_change = on_speed_change

        self.color = ALGO_COLORS.get(algo, {}).get("primary", COLOR_ACCENT)
        self._paused = False

        self.frame = tk.Frame(parent, bg=COLOR_SIDEBAR, width=SIDEBAR_WIDTH,
                               highlightbackground=COLOR_BORDER, highlightthickness=1)
        self.frame.pack(side="right", fill="y")
        self.frame.pack_propagate(False)

        self._build()

    def _section(self, title: str) -> tk.Frame:
        """Create a labeled section."""
        header = tk.Label(self.frame, text=f"  {title}",
                          font=("Courier", 9, "bold"),
                          bg=COLOR_BORDER, fg=self.color,
                          anchor="w", pady=3)
        header.pack(fill="x", pady=(8, 0))
        body = tk.Frame(self.frame, bg=COLOR_PANEL,
                         highlightbackground=COLOR_BORDER, highlightthickness=1)
        body.pack(fill="x", padx=4, pady=(0, 4))
        return body

    def _stat_row(self, parent, label: str, default: str = "—",
                  color=None) -> tk.Label:
        row = tk.Frame(parent, bg=COLOR_PANEL)
        row.pack(fill="x", padx=6, pady=1)
        tk.Label(row, text=f"{label}:", font=("Courier", 9),
                 bg=COLOR_PANEL, fg=COLOR_TEXT_DIM, anchor="w",
                 width=14).pack(side="left")
        val = tk.Label(row, text=default, font=("Courier", 9, "bold"),
                        bg=COLOR_PANEL, fg=color or COLOR_TEXT_BRIGHT,
                        anchor="e")
        val.pack(side="right")
        return val

    def _build(self):
        # ── Title ──────────────────────────────────────────────────────────
        tk.Label(self.frame, text="SWARM SIMULATOR",
                 font=("Courier", 11, "bold"),
                 bg=COLOR_SIDEBAR, fg=self.color).pack(pady=(12, 0))

        ALGO_NAMES = {
            "wolf": "Grey Wolf Optimizer",
            "bee": "Artificial Bee Colony",
            "firefly": "Firefly Algorithm",
            "particle": "Particle Swarm Opt.",
        }
        tk.Label(self.frame, text=ALGO_NAMES.get(self.algo, self.algo),
                 font=("Courier", 8),
                 bg=COLOR_SIDEBAR, fg=COLOR_TEXT_DIM).pack()

        sep = tk.Frame(self.frame, bg=COLOR_BORDER, height=1)
        sep.pack(fill="x", pady=6)

        # ── Convergence chart ──────────────────────────────────────────────
        chart_section = self._section("CONVERGENCE CHART")
        self._chart = tk.Canvas(chart_section, width=SIDEBAR_WIDTH - 20,
                                 height=100, bg=COLOR_BG, highlightthickness=0)
        self._chart.pack(padx=4, pady=4)
        self._chart_data: List[float] = []
        self._draw_empty_chart()

        # ── Live stats ─────────────────────────────────────────────────────
        stats_section = self._section("LIVE STATISTICS")
        self._v_iter = self._stat_row(stats_section, "Iteration", "0", self.color)
        self._v_best = self._stat_row(stats_section, "Best Fitness", "∞")
        self._v_avg = self._stat_row(stats_section, "Avg Fitness", "∞")
        self._v_conv = self._stat_row(stats_section, "Convergence", "0%", COLOR_SUCCESS)
        self._v_div = self._stat_row(stats_section, "Diversity", "—")
        self._v_fps = self._stat_row(stats_section, "Sim FPS", "—")
        self._v_time = self._stat_row(stats_section, "Elapsed", "00:00")

        # ── Convergence bar ────────────────────────────────────────────────
        bar_section = self._section("CONVERGENCE PROGRESS")
        bar_frame = tk.Frame(bar_section, bg=COLOR_PANEL)
        bar_frame.pack(fill="x", padx=6, pady=4)
        self._progress_bg = tk.Canvas(bar_frame, height=16,
                                       bg=COLOR_BG, highlightthickness=0)
        self._progress_bg.pack(fill="x")
        self._progress_bar_id = None

        # ── Speed control ──────────────────────────────────────────────────
        spd_section = self._section("SIMULATION SPEED")
        spd_frame = tk.Frame(spd_section, bg=COLOR_PANEL)
        spd_frame.pack(fill="x", padx=6, pady=4)
        self.speed_var = tk.IntVar(value=5)
        spd_scale = tk.Scale(spd_frame, from_=1, to=20, orient="horizontal",
                              variable=self.speed_var,
                              bg=COLOR_PANEL, fg=COLOR_TEXT,
                              troughcolor=COLOR_BORDER,
                              activebackground=self.color,
                              highlightthickness=0, length=SIDEBAR_WIDTH - 40,
                              command=lambda v: self.on_speed_change(int(v)))
        spd_scale.pack()

        # ── Buttons ────────────────────────────────────────────────────────
        btn_section = self._section("CONTROLS")
        btn_frame = tk.Frame(btn_section, bg=COLOR_PANEL)
        btn_frame.pack(fill="x", padx=6, pady=6)

        btn_cfg = dict(font=("Courier", 9, "bold"), relief="flat",
                       cursor="hand2", pady=5, padx=8)

        self._pause_btn = tk.Button(
            btn_frame, text="⏸  PAUSE",
            bg=COLOR_WARNING, fg=COLOR_BG,
            activebackground="#d97706", activeforeground=COLOR_BG,
            command=self._toggle_pause, **btn_cfg)
        self._pause_btn.pack(fill="x", pady=2)

        tk.Button(btn_frame, text="↺  RESET",
                  bg=COLOR_ACCENT, fg=COLOR_BG,
                  activebackground="#0891b2", activeforeground=COLOR_BG,
                  command=self.on_reset, **btn_cfg).pack(fill="x", pady=2)

        tk.Button(btn_frame, text="＋  ADD TARGET",
                  bg=COLOR_SUCCESS, fg=COLOR_BG,
                  activebackground="#059669", activeforeground=COLOR_BG,
                  command=self.on_add_target, **btn_cfg).pack(fill="x", pady=2)

        tk.Button(btn_frame, text="⬅  MAIN MENU",
                  bg=COLOR_PANEL, fg=COLOR_TEXT,
                  activebackground=COLOR_BORDER, activeforeground=COLOR_TEXT,
                  command=self.on_menu, **btn_cfg).pack(fill="x", pady=2)

        # ── Legend ─────────────────────────────────────────────────────────
        legend_section = self._section("LEGEND")
        self._build_legend(legend_section)

        # ── Hotkeys ────────────────────────────────────────────────────────
        help_section = self._section("HOTKEYS")
        help_frame = tk.Frame(help_section, bg=COLOR_PANEL)
        help_frame.pack(fill="x", padx=6, pady=4)
        hotkeys = [("Space", "Pause/Resume"), ("R", "Reset"),
                   ("T", "Add Target"), ("ESC", "Main Menu")]
        for key, desc in hotkeys:
            row = tk.Frame(help_frame, bg=COLOR_PANEL)
            row.pack(fill="x")
            tk.Label(row, text=f"[{key}]", font=("Courier", 8, "bold"),
                     bg=COLOR_PANEL, fg=self.color, width=7, anchor="w").pack(side="left")
            tk.Label(row, text=desc, font=("Courier", 8),
                     bg=COLOR_PANEL, fg=COLOR_TEXT_DIM).pack(side="left")

    def _build_legend(self, parent):
        frame = tk.Frame(parent, bg=COLOR_PANEL)
        frame.pack(fill="x", padx=6, pady=4)

        entries = []
        if self.algo == "wolf":
            entries = [
                ("●", "#f59e0b", "Alpha (leader)"),
                ("●", "#a78bfa", "Beta / Delta"),
                ("●", ALGO_COLORS["wolf"]["primary"], "Omega"),
                ("✦", "#ef4444", "Target"),
            ]
        elif self.algo == "bee":
            entries = [
                ("●", "#10b981", "Employed bee"),
                ("●", ALGO_COLORS["bee"]["primary"], "Onlooker bee"),
                ("●", "#f87171", "Scout bee"),
                ("⬡", "#fbbf24", "Food source / Hive"),
            ]
        elif self.algo == "firefly":
            entries = [
                ("●", "#bef264", "Bright (high fitness)"),
                ("●", "#4d7c0f", "Dim (low fitness)"),
                ("✦", "#ef4444", "Target"),
            ]
        elif self.algo == "particle":
            entries = [
                ("●", ALGO_COLORS["particle"]["primary"], "Particle"),
                ("★", "#f59e0b", "Global best"),
                ("→", "#64748b", "Velocity trail"),
                ("✦", "#ef4444", "Target"),
            ]

        for sym, col, label in entries:
            row = tk.Frame(frame, bg=COLOR_PANEL)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=sym, font=("Arial", 10),
                     bg=COLOR_PANEL, fg=col, width=3).pack(side="left")
            tk.Label(row, text=label, font=("Courier", 8),
                     bg=COLOR_PANEL, fg=COLOR_TEXT_DIM).pack(side="left")

    def _draw_empty_chart(self):
        c = self._chart
        w = SIDEBAR_WIDTH - 20
        h = 100
        # Grid
        for i in range(5):
            y = h - (i / 4) * (h - 10) - 5
            c.create_line(5, y, w - 5, y, fill=COLOR_BORDER, dash=(2, 4), tags="grid")
        c.create_text(w // 2, h // 2, text="Waiting for data...",
                      fill=COLOR_TEXT_DIM, font=("Courier", 8), tags="empty")

    def update(self, stats: SimStats, paused: bool = False):
        """Update all HUD elements with latest stats."""
        self._paused = paused

        # Text stats
        self._v_iter.config(text=str(stats.iteration))

        if stats.best_fitness_history:
            bf = list(stats.best_fitness_history)[-1]
            self._v_best.config(text=f"{bf:.1f}")

        if stats.avg_fitness_history:
            af = list(stats.avg_fitness_history)[-1]
            self._v_avg.config(text=f"{af:.1f}")

        conv = stats.get_convergence_rate()
        self._v_conv.config(
            text=f"{conv * 100:.0f}%",
            fg=COLOR_SUCCESS if conv > 0.8 else COLOR_WARNING if conv > 0.4 else COLOR_DANGER
        )

        if stats.diversity_history:
            div = list(stats.diversity_history)[-1]
            self._v_div.config(text=f"{div:.0f}px")

        self._v_fps.config(text=f"{stats.fps:.0f}")
        self._v_time.config(text=stats.format_time())

        # Progress bar
        self._update_progress_bar(conv)

        # Chart
        if stats.best_fitness_history:
            self._update_chart(list(stats.best_fitness_history))

    def _update_progress_bar(self, progress: float):
        c = self._progress_bg
        c.delete("bar")
        w = c.winfo_width() or SIDEBAR_WIDTH - 20
        h = 16
        # Background
        c.create_rectangle(0, 0, w, h, fill=COLOR_BG, outline="", tags="bar")
        # Fill
        fill_w = int(w * progress)
        if fill_w > 0:
            col = COLOR_SUCCESS if progress > 0.8 else COLOR_WARNING if progress > 0.4 else COLOR_DANGER
            c.create_rectangle(0, 0, fill_w, h, fill=col, outline="", tags="bar")
        # Text
        c.create_text(w // 2, h // 2, text=f"{progress * 100:.0f}%",
                       fill=COLOR_BG if progress > 0.1 else COLOR_TEXT,
                       font=("Courier", 8, "bold"), tags="bar")

    def _update_chart(self, data: List[float]):
        c = self._chart
        c.delete("all")
        w = SIDEBAR_WIDTH - 20
        h = 100
        pad = 8

        if len(data) < 2:
            self._draw_empty_chart()
            return

        # Grid lines
        for i in range(5):
            y = h - pad - (i / 4) * (h - 2 * pad)
            c.create_line(pad, y, w - pad, y, fill=COLOR_BORDER, dash=(2, 4))

        # Axis labels
        max_v = max(data) if max(data) > 0 else 1
        min_v = min(data)
        c.create_text(3, h - pad, text=f"{min_v:.0f}", fill=COLOR_TEXT_DIM,
                       font=("Courier", 6), anchor="sw")
        c.create_text(3, pad, text=f"{max_v:.0f}", fill=COLOR_TEXT_DIM,
                       font=("Courier", 6), anchor="nw")

        # Data line
        n = len(data)
        span = max_v - min_v + 1e-9
        points = []
        for i, v in enumerate(data):
            x = pad + (i / (n - 1)) * (w - 2 * pad)
            y = h - pad - ((v - min_v) / span) * (h - 2 * pad)
            points.extend([x, y])

        if len(points) >= 4:
            # Gradient-ish fill
            c.create_line(*points, fill=self.color, width=2, smooth=True)

            # Shade under the line
            fill_pts = [pad, h - pad] + points + [w - pad, h - pad]
            c.create_polygon(fill_pts, fill="", outline="")

        # Current marker
        if points:
            lx, ly = points[-2], points[-1]
            c.create_oval(lx - 3, ly - 3, lx + 3, ly + 3,
                           fill=self.color, outline="white")

    def _toggle_pause(self):
        self._paused = not self._paused
        if self._paused:
            self._pause_btn.config(text="▶  RESUME", bg=COLOR_SUCCESS)
        else:
            self._pause_btn.config(text="⏸  PAUSE", bg=COLOR_WARNING)
        self.on_pause(self._paused)
