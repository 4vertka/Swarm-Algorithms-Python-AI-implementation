# 🐺🐝✨⚡ Swarm Intelligence Simulator v2.0

A production-quality interactive simulation game featuring four classic swarm intelligence algorithms rendered in real-time using Python + Tkinter.

---

## Algorithms

| Icon | Algorithm | Acronym | Key Idea |
|------|-----------|---------|----------|
| 🐺 | Grey Wolf Optimizer | GWO | Mimics wolf pack hierarchy (α/β/δ/ω) |
| 🐝 | Artificial Bee Colony | ABC | Employed, onlooker & scout bee roles |
| ✨ | Firefly Algorithm | FA | Brightness-based attraction between fireflies |
| ⚡ | Particle Swarm Optimization | PSO | Inertia + cognitive + social velocity |

---

## Project Structure

```
swarm_game/
├── main.py                  # Entry point
├── requirements.txt
├── core/
│   ├── agent.py             # Base agent class
│   ├── wolf_engine.py       # GWO engine
│   ├── bee_engine.py        # ABC engine
│   ├── firefly_engine.py    # Firefly engine
│   └── pso_engine.py        # PSO engine
├── ui/
│   ├── menu.py              # Animated main menu
│   ├── hud.py               # Sidebar HUD + live chart
│   ├── sim_canvas.py        # Rendering canvas
│   └── sim_controller.py    # Simulation orchestrator
├── assets/
│   └── asset_generator.py   # Procedural asset generator
├── utils/
│   ├── config.py            # Constants & configs
│   ├── logger.py            # Logging utility
│   └── stats.py             # Statistics tracker
└── logs/                    # Auto-created log directory
```

---

## Installation & Running

```bash
# Install dependencies
pip install -r requirements.txt

# Run the simulator
python main.py
```

---

## Controls

| Key / Action | Effect |
|-------------|--------|
| `Space` | Pause / Resume |
| `R` | Reset simulation |
| `T` | Add random target |
| `G` | Toggle grid |
| `L` | Toggle agent labels |
| `I` | Toggle influence lines |
| `Esc` | Return to main menu |
| Right-click | Add/remove target at cursor |

---

## Features

- **Animated main menu** with background particle system
- **Procedurally generated terrain** map (elevation-based coloring)
- **Real-time convergence chart** in HUD sidebar
- **Motion trails** with color-coded fade
- **Role indicators**: α/β/δ/ω for wolves, employed/onlooker/scout for bees
- **Firefly glow effects** based on brightness (fitness)
- **PSO velocity arrows** showing particle momentum
- **Particle explosion effects** when targets are reached
- **Live statistics**: FPS, iteration, best/avg fitness, convergence %, diversity
- **Obstacle avoidance** with penalty-based fitness function
- **Configurable**: speed, agent count, target count from menu
