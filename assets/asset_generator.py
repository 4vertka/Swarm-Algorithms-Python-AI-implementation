"""
Asset Generator - Creates all game assets programmatically using PIL.
Generates terrain maps, agent sprites, UI elements, and particle effects.
"""
import math
import random
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np


ASSET_DIR = os.path.dirname(os.path.abspath(__file__))


def _save(img: Image.Image, name: str) -> str:
    path = os.path.join(ASSET_DIR, name)
    img.save(path)
    return path


def generate_terrain_map(width: int = 1200, height: int = 800, seed: int = 42) -> str:
    """Generate a beautiful terrain map with mountains, forests, and water."""
    rng = random.Random(seed)
    np.random.seed(seed)

    img = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)

    # Base gradient sky-to-ground
    for y in range(height):
        ratio = y / height
        r = int(10 + ratio * 20)
        g = int(15 + ratio * 30)
        b = int(30 + ratio * 20)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    # Generate noise-based terrain using numpy
    def perlin_like(w, h, scale=0.005, octaves=6):
        result = np.zeros((h, w))
        amplitude = 1.0
        frequency = scale
        for _ in range(octaves):
            x = np.linspace(0, w * frequency, w)
            y = np.linspace(0, h * frequency, h)
            xx, yy = np.meshgrid(x, y)
            noise = np.sin(xx * 2.3 + 1.1) * np.cos(yy * 1.7 + 0.9)
            noise += np.sin(xx * 5.1 + 2.3) * np.cos(yy * 3.9 + 1.1)
            result += noise * amplitude
            amplitude *= 0.5
            frequency *= 2.0
        mn, mx = result.min(), result.max()
        return (result - mn) / (mx - mn)

    terrain = perlin_like(width, height)

    # Color map based on elevation
    terrain_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pixels = terrain_img.load()

    for y in range(height):
        for x in range(width):
            v = terrain[y, x]
            if v < 0.25:  # Deep water
                c = (20 + int(v * 80), 40 + int(v * 100), 120 + int(v * 80), 200)
            elif v < 0.35:  # Shallow water / beach
                c = (180 + int(v * 50), 160 + int(v * 40), 80 + int(v * 20), 220)
            elif v < 0.55:  # Grassland
                c = (30 + int(v * 60), 80 + int(v * 60), 20 + int(v * 30), 230)
            elif v < 0.70:  # Forest
                c = (20 + int(v * 30), 60 + int(v * 40), 15 + int(v * 20), 235)
            elif v < 0.82:  # Mountain base
                c = (100 + int(v * 80), 90 + int(v * 70), 80 + int(v * 50), 240)
            else:  # Snow peaks
                sv = int(200 + v * 55)
                c = (sv, sv, sv, 245)
            pixels[x, y] = c

    # Blur terrain slightly for natural look
    terrain_img = terrain_img.filter(ImageFilter.GaussianBlur(radius=1.5))
    img = Image.alpha_composite(img.convert("RGBA"), terrain_img)

    # Add grid overlay (subtle)
    draw = ImageDraw.Draw(img)
    for x in range(0, width, 60):
        draw.line([(x, 0), (x, height)], fill=(255, 255, 255, 10), width=1)
    for y in range(0, height, 60):
        draw.line([(0, y), (width, y)], fill=(255, 255, 255, 10), width=1)

    # Add vignette
    vignette = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vignette)
    for i in range(80):
        alpha = int(i * 2.0)
        vd.rectangle([i, i, width - i, height - i],
                     outline=(0, 0, 0, max(0, 60 - alpha)))

    img = Image.alpha_composite(img, vignette)

    return _save(img, "terrain.png")


def generate_wolf_sprite(size: int = 32) -> str:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Body
    draw.ellipse([cx - 10, cy - 6, cx + 10, cy + 8], fill=(150, 150, 180, 255))
    # Head
    draw.ellipse([cx - 6, cy - 14, cx + 6, cy - 2], fill=(170, 170, 200, 255))
    # Ears
    draw.polygon([(cx - 6, cy - 13), (cx - 10, cy - 20), (cx - 2, cy - 13)],
                 fill=(200, 180, 200, 255))
    draw.polygon([(cx + 6, cy - 13), (cx + 10, cy - 20), (cx + 2, cy - 13)],
                 fill=(200, 180, 200, 255))
    # Eyes
    draw.ellipse([cx - 4, cy - 11, cx - 1, cy - 8], fill=(50, 200, 50, 255))
    draw.ellipse([cx + 1, cy - 11, cx + 4, cy - 8], fill=(50, 200, 50, 255))
    # Tail
    draw.arc([cx + 6, cy - 4, cx + 16, cy + 8], start=30, end=200,
             fill=(140, 140, 170, 255), width=3)

    img = img.filter(ImageFilter.SMOOTH)
    return _save(img, "wolf.png")


def generate_bee_sprite(size: int = 28) -> str:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Body stripes
    for i, col in enumerate([(255, 200, 0, 240), (40, 40, 40, 240),
                               (255, 200, 0, 240), (40, 40, 40, 240)]):
        draw.ellipse([cx - 7, cy - 8 + i * 4, cx + 7, cy - 2 + i * 4], fill=col)
    # Head
    draw.ellipse([cx - 5, cy - 14, cx + 5, cy - 6], fill=(255, 220, 30, 255))
    # Wings
    draw.ellipse([cx - 14, cy - 12, cx - 2, cy - 2], fill=(200, 230, 255, 160))
    draw.ellipse([cx + 2, cy - 12, cx + 14, cy - 2], fill=(200, 230, 255, 160))
    # Antennae
    draw.line([(cx - 3, cy - 14), (cx - 8, cy - 20)], fill=(40, 40, 40, 255), width=1)
    draw.line([(cx + 3, cy - 14), (cx + 8, cy - 20)], fill=(40, 40, 40, 255), width=1)
    draw.ellipse([cx - 10, cy - 22, cx - 6, cy - 18], fill=(255, 100, 100, 255))
    draw.ellipse([cx + 6, cy - 22, cx + 10, cy - 18], fill=(255, 100, 100, 255))

    img = img.filter(ImageFilter.SMOOTH)
    return _save(img, "bee.png")


def generate_firefly_sprite(size: int = 24) -> str:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Glow effect (multiple layers)
    for r, alpha in [(10, 40), (7, 80), (5, 140), (3, 200)]:
        yellow = (255, 255, 100, alpha)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=yellow)
    # Body
    draw.ellipse([cx - 3, cy - 5, cx + 3, cy + 5], fill=(50, 180, 50, 255))
    # Wings
    draw.ellipse([cx - 9, cy - 5, cx - 1, cy + 1], fill=(180, 220, 180, 120))
    draw.ellipse([cx + 1, cy - 5, cx + 9, cy + 1], fill=(180, 220, 180, 120))
    # Core glow
    draw.ellipse([cx - 2, cy + 1, cx + 2, cy + 5], fill=(255, 255, 150, 255))

    return _save(img, "firefly.png")


def generate_particle_sprite(size: int = 26) -> str:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Energy core
    for r, col in [(11, (0, 100, 255, 50)), (8, (0, 150, 255, 100)),
                   (5, (100, 200, 255, 180)), (3, (200, 230, 255, 255))]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    # Orbit ring
    draw.arc([cx - 10, cy - 10, cx + 10, cy + 10], start=0, end=360,
             fill=(0, 180, 255, 200), width=1)
    # Particle dot
    draw.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=(255, 255, 255, 255))

    return _save(img, "particle.png")


def generate_target_sprite(size: int = 36) -> str:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Pulsing target rings
    for r, col in [(16, (255, 50, 50, 80)), (12, (255, 100, 50, 130)),
                   (8, (255, 150, 0, 180)), (4, (255, 220, 0, 230))]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=2)
    # Center
    draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(255, 255, 0, 255))
    # Cross hairs
    draw.line([(cx - 16, cy), (cx + 16, cy)], fill=(255, 50, 50, 150), width=1)
    draw.line([(cx, cy - 16), (cx, cy + 16)], fill=(255, 50, 50, 150), width=1)

    return _save(img, "target.png")


def generate_alpha_wolf_sprite(size: int = 36) -> str:
    """Larger, highlighted alpha wolf."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Glow
    draw.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(255, 200, 0, 40))
    draw.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(255, 200, 0, 60))

    # Body
    draw.ellipse([cx - 11, cy - 7, cx + 11, cy + 9], fill=(220, 180, 80, 255))
    # Head
    draw.ellipse([cx - 7, cy - 16, cx + 7, cy - 3], fill=(240, 200, 100, 255))
    # Ears
    draw.polygon([(cx - 7, cy - 14), (cx - 12, cy - 22), (cx - 2, cy - 14)],
                 fill=(255, 220, 130, 255))
    draw.polygon([(cx + 7, cy - 14), (cx + 12, cy - 22), (cx + 2, cy - 14)],
                 fill=(255, 220, 130, 255))
    # Eyes (bright)
    draw.ellipse([cx - 5, cy - 12, cx - 1, cy - 8], fill=(255, 100, 0, 255))
    draw.ellipse([cx + 1, cy - 12, cx + 5, cy - 8], fill=(255, 100, 0, 255))
    # Crown indicator
    draw.polygon([(cx - 5, cy - 22), (cx, cy - 28), (cx + 5, cy - 22)],
                 fill=(255, 220, 0, 255))

    img = img.filter(ImageFilter.SMOOTH)
    return _save(img, "alpha_wolf.png")


def generate_hive_sprite(size: int = 48) -> str:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Glow
    draw.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(255, 180, 0, 30))
    # Hive body (hexagonal shape)
    pts = [(cx + int(20 * math.cos(math.radians(60 * i - 30))),
            cy + int(20 * math.sin(math.radians(60 * i - 30)))) for i in range(6)]
    draw.polygon(pts, fill=(180, 120, 20, 220), outline=(255, 180, 0, 255))
    # Inner hex
    pts2 = [(cx + int(12 * math.cos(math.radians(60 * i - 30))),
             cy + int(12 * math.sin(math.radians(60 * i - 30)))) for i in range(6)]
    draw.polygon(pts2, fill=(220, 160, 40, 220), outline=(255, 200, 50, 200))
    # Center
    draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(255, 220, 0, 255))
    # H label
    draw.text((cx - 4, cy - 6), "H", fill=(80, 40, 0, 255))

    return _save(img, "hive.png")


def generate_logo(width: int = 600, height: int = 120) -> str:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background
    for x in range(width):
        ratio = x / width
        r = int(10 + ratio * 20)
        g = int(5 + ratio * 15)
        b = int(40 + ratio * 60)
        draw.line([(x, 0), (x, height)], fill=(r, g, b, 200))

    # Border
    draw.rectangle([0, 0, width - 1, height - 1], outline=(0, 200, 255, 180), width=2)
    draw.rectangle([3, 3, width - 4, height - 4], outline=(0, 100, 200, 100), width=1)

    # Title text (drawn with basic shapes since no guaranteed font)
    title = "SWARM INTELLIGENCE SIMULATOR"
    subtitle = "Wolf  •  Bee  •  Firefly  •  Particle"
    # Use default font
    try:
        draw.text((width // 2, 35), title, fill=(0, 220, 255, 255), anchor="mm")
        draw.text((width // 2, 75), subtitle, fill=(180, 200, 255, 200), anchor="mm")
        draw.text((width // 2, 100), "v2.0  —  Swarm AI Engine", 
                  fill=(100, 150, 200, 160), anchor="mm")
    except Exception:
        draw.text((20, 30), title, fill=(0, 220, 255, 255))
        draw.text((20, 70), subtitle, fill=(180, 200, 255, 200))

    return _save(img, "logo.png")


def generate_all_assets():
    """Generate all assets and return their paths."""
    paths = {}
    paths["terrain"] = generate_terrain_map()
    paths["wolf"] = generate_wolf_sprite()
    paths["alpha_wolf"] = generate_alpha_wolf_sprite()
    paths["bee"] = generate_bee_sprite()
    paths["firefly"] = generate_firefly_sprite()
    paths["particle"] = generate_particle_sprite()
    paths["target"] = generate_target_sprite()
    paths["hive"] = generate_hive_sprite()
    paths["logo"] = generate_logo()
    return paths


if __name__ == "__main__":
    paths = generate_all_assets()
    for k, v in paths.items():
        print(f"Generated {k}: {v}")
