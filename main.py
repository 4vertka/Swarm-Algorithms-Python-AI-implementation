#!/usr/bin/env python3
"""
Swarm Intelligence Simulator v2.0
==================================
A professional simulation game featuring four swarm intelligence algorithms:
  - Grey Wolf Optimizer (GWO)
  - Artificial Bee Colony (ABC)
  - Firefly Algorithm (FA)
  - Particle Swarm Optimization (PSO)

Author: Swarm Intelligence Simulator
Usage: python main.py
"""
import sys
import os
import tkinter as tk

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.logger import get_logger
from utils.config import WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE, COLOR_BG

log = get_logger("Main")


def main():
    log.info("Starting Swarm Intelligence Simulator v2.0")

    # ── Generate assets first ──────────────────────────────────────────────
    log.info("Generating visual assets...")
    try:
        from assets.asset_generator import generate_all_assets
        paths = generate_all_assets()
        log.info(f"Generated {len(paths)} assets")
    except Exception as e:
        log.warning(f"Asset generation partial failure: {e}")

    # ── Create main window ─────────────────────────────────────────────────
    root = tk.Tk()
    root.title(WINDOW_TITLE)
    root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
    root.resizable(False, False)
    root.configure(bg=COLOR_BG)

    # Center on screen
    root.update_idletasks()
    x = (root.winfo_screenwidth() - WINDOW_WIDTH) // 2
    y = (root.winfo_screenheight() - WINDOW_HEIGHT) // 2
    root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{x}+{y}")

    # ── App controller ─────────────────────────────────────────────────────
    app = App(root)
    root.protocol("WM_DELETE_WINDOW", app.quit)
    root.mainloop()


class App:
    """Top-level application controller managing menu ↔ simulation transitions."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self._show_menu()

    def _show_menu(self):
        from ui.menu import MainMenu
        self._menu = MainMenu(self.root, on_start_callback=self._start_simulation)

    def _start_simulation(self, algo: str, speed: int,
                           num_agents: int, num_targets: int):
        log.info(f"Starting simulation: {algo=}, {speed=}, {num_agents=}, {num_targets=}")
        from ui.sim_controller import SimController
        self._sim = SimController(
            self.root, algo,
            speed=speed,
            num_agents=num_agents,
            num_targets=num_targets,
            on_back_to_menu=self._show_menu
        )

    def quit(self):
        log.info("Quitting application")
        self.root.destroy()


if __name__ == "__main__":
    main()
