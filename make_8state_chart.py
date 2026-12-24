import ast
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_DIR = Path("/home/peter/Desktop/kryptografie")
POLLER_PY = REPO_DIR / "poller_v2.py"
OUT_PNG = Path("~/Videos/quantum_mood_ring_8states.png").expanduser()

def get_font(size: int, mono: bool = False):
    paths = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        ]
        if mono
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
    )
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def load_presets() -> dict:
    source = POLLER_PY.read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "PRESETS":
                    return ast.literal_eval(node.value)
    raise RuntimeError("Could not find PRESETS dictionary in poller_v2.py")

def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))

def lerp_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))

def draw_3d_orb(draw: ImageDraw.ImageDraw, cx: int, cy: int, cfg: dict):
    ring_rgb  = hex_to_rgb(cfg["ring_color"])
    light_rgb = hex_to_rgb(cfg["sphere_light"])
    mid_rgb   = hex_to_rgb(cfg["sphere_mid"])
    dark_rgb  = hex_to_rgb(cfg["sphere_dark"])
    rim_rgb   = hex_to_rgb(cfg["sphere_rim"])

    # Outer ambient halo + metallic ring bezel
    draw.ellipse([cx - 86, cy - 86, cx + 86, cy + 86], fill=(*ring_rgb, 32))
    draw.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(*ring_rgb, 80))
    draw.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], outline=(*rim_rgb, 255), width=4)

    # Shaded 3D sphere core (concentric offset gradient from top-left highlight to dark core)
    steps = 28
    max_r = 56
    for i in range(steps):
        frac = i / (steps - 1)
        r = int(max_r * (1.0 - frac * 0.85))
        ox = int(-14 * frac)
        oy = int(-14 * frac)
        if frac < 0.5:
            col = lerp_color(dark_rgb, mid_rgb, frac * 2.0)
        else:
            col = lerp_color(mid_rgb, light_rgb, (frac - 0.5) * 2.0)
        draw.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r], fill=(*col, 255))

def draw_emblem(draw: ImageDraw.ImageDraw, cx: int, cy: int, key: str):
    white = (255, 255, 255, 245)
    dark  = (18, 22, 32, 230)

    if key == "secure":  # Padlock
        draw.arc([cx - 12, cy - 22, cx + 12, cy + 2], start=180, end=360, fill=white, width=4)
        draw.rounded_rectangle([cx - 16, cy - 8, cx + 16, cy + 18], radius=5, fill=white)
        draw.ellipse([cx - 3, cy + 1, cx + 3, cy + 7], fill=dark)
    elif key == "conflict":  # Split opposing arrows / clash
        draw.line([cx - 18, cy - 10, cx + 8, cy - 10], fill=white, width=4)
        draw.polygon([(cx + 16, cy - 10), (cx + 6, cy - 17), (cx + 6, cy - 3)], fill=white)
        draw.line([cx + 18, cy + 10, cx - 8, cy + 10], fill=white, width=4)
        draw.polygon([(cx - 16, cy + 10), (cx - 6, cy + 3), (cx - 6, cy + 17)], fill=white)
    elif key == "anxious":  # Lightning bolt
        pts = [(cx + 4, cy - 22), (cx - 12, cy + 2), (cx - 1, cy + 2), (cx - 6, cy + 22), (cx + 14, cy - 3), (cx + 2, cy - 3)]
        draw.polygon(pts, fill=white)
    elif key == "fortified":  # Crystal / Diamond shield
        pts = [(cx, cy - 22), (cx + 18, cy - 4), (cx, cy + 22), (cx - 18, cy - 4)]
        draw.polygon(pts, outline=white, width=4)
        draw.line([cx - 18, cy - 4, cx + 18, cy - 4], fill=white, width=3)
    elif key == "vigilant":  # Nazar / All-seeing eye
        draw.arc([cx - 22, cy - 14, cx + 22, cy + 14], start=195, end=345, fill=white, width=4)
        draw.arc([cx - 22, cy - 14, cx + 22, cy + 14], start=15, end=165, fill=white, width=4)
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=white)
        draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=dark)
    elif key == "neutral":  # Balanced equilibrium nodes
        draw.line([cx - 16, cy, cx + 16, cy], fill=white, width=4)
        draw.ellipse([cx - 20, cy - 6, cx - 8, cy + 6], fill=white)
        draw.ellipse([cx + 8, cy - 6, cx + 20, cy + 6], fill=white)
    elif key == "blackout":  # Eclipse crescent
        draw.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=white)
        draw.ellipse([cx - 9, cy - 18, cx + 19, cy + 10], fill=dark)
    elif key == "breach":  # Alert siren / warning triangle
        pts = [(cx, cy - 21), (cx + 21, cy + 16), (cx - 21, cy + 16)]
        draw.polygon(pts, outline=white, width=4)
        draw.line([cx, cy - 8, cx, cy + 4], fill=white, width=4)
        draw.ellipse([cx - 2, cy + 8, cx + 2, cy + 12], fill=white)

def build_chart():
    presets = load_presets()
    items = list(presets.items())[:8]

    W, H = 1600, 1080
    img = Image.new("RGB", (W, H), (14, 16, 22))  # Sleek dark gallery slate so glowing spheres pop
    draw = ImageDraw.Draw(img, "RGBA")

    font_title = get_font(42)
    font_sub   = get_font(21, mono=True)
    font_hex   = get_font(20, mono=True)
    font_state = get_font(28)
    font_mode  = get_font(16, mono=True)

    # Header
    draw.text((64, 44), "QUANTUM MOOD RINGS ($KRYPT)", font=font_title, fill=(245, 247, 252))
    draw.text(
        (64, 98),
        "8 LIVE CRYPTOGRAPHIC & GLOBAL SENTIMENT STATES  •  SHIFTS EVERY 5 MIN ON BASE",
        font=font_sub,
        fill=(148, 163, 184),
    )

    cols, rows = 4, 2
    margin_x, margin_y = 64, 155
    gap_x, gap_y = 28, 28
    card_w = (W - margin_x * 2 - gap_x * (cols - 1)) // cols
    card_h = (H - margin_y - 82 - gap_y * (rows - 1)) // rows

    for idx, (key, cfg) in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = margin_x + c * (card_w + gap_x)
        y0 = margin_y + r * (card_h + gap_y)
        x1 = x0 + card_w
        y1 = y0 + card_h

        ring_rgb = hex_to_rgb(cfg["ring_color"])
        state_label = cfg["state"].upper()
        hex_tag = cfg["hex_tag"]
        mode_tag = cfg["mode"].upper()

        # Dark glass card with subtle colored border accent
        draw.rounded_rectangle(
            [x0, y0, x1, y1],
            radius=24,
            fill=(24, 28, 38, 255),
            outline=(*ring_rgb, 110),
            width=2,
        )

        cx = x0 + card_w // 2
        cy = y0 + 142
        draw_3d_orb(draw, cx, cy, cfg)
        draw_emblem(draw, cx, cy, key)

        # State title
        sb = draw.textbbox((0, 0), state_label, font=font_state)
        sw = sb[2] - sb[0]
        draw.text((cx - sw // 2, y0 + 245), state_label, font=font_state, fill=(248, 250, 252))

        # Exact 0x... hex signature
        hb = draw.textbbox((0, 0), hex_tag, font=font_hex)
        hw = hb[2] - hb[0]
        draw.text((cx - hw // 2, y0 + 286), hex_tag, font=font_hex, fill=ring_rgb)

        # Kinetic mode badge if active
        mode_text = f"MODE: {mode_tag}" if mode_tag != "NONE" else "MODE: STEADY"
        mb = draw.textbbox((0, 0), mode_text, font=font_mode)
        mw = mb[2] - mb[0]
        draw.text((cx - mw // 2, y0 + 322), mode_text, font=font_mode, fill=(148, 163, 184))

    # Footer
    draw.text(
        (64, H - 52),
        "GALLERY ART MACHINE  •  iAI PRODUCTIONS  •  WHICH STATE IS YOUR TIMELINE IN TODAY?",
        font=font_sub,
        fill=(148, 163, 184),
    )

    img.save(OUT_PNG)
    print(f"Saved upgraded 8-State Quantum Mood Ring chart to: {OUT_PNG}")

if __name__ == "__main__":
    build_chart()
