"""Render explainer video frames for MiMo Chat."""

from PIL import Image, ImageDraw, ImageFont
import os

OUT = "/home/ubuntu/mimo-chat/video/frames"
os.makedirs(OUT, exist_ok=True)

W, H = 1920, 1080
BG = (13, 13, 26)
SURFACE = (22, 22, 54)
PANEL = (28, 28, 66)
BORDER = (42, 42, 85)
ACCENT = (108, 99, 255)
CYAN = (0, 188, 212)
GREEN = (76, 175, 80)
RED = (255, 95, 87)
WHITE = (232, 232, 240)
DIM = (120, 120, 160)

font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
font_subtitle = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
font_body = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
font_mono = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 22)
font_big_num = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80)
font_label = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)


def center_text(draw, text, y, font, color=WHITE):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) // 2, y), text, font=font, fill=color)


def draw_rounded_rect(draw, xy, radius, fill=None, outline=None, width=1):
    x1, y1, x2, y2 = xy
    r = radius
    if fill:
        draw.rectangle([x1 + r, y1, x2 - r, y2], fill=fill)
        draw.rectangle([x1, y1 + r, x2, y2 - r], fill=fill)
        draw.pieslice([x1, y1, x1 + 2 * r, y1 + 2 * r], 180, 270, fill=fill)
        draw.pieslice([x2 - 2 * r, y1, x2, y1 + 2 * r], 270, 360, fill=fill)
        draw.pieslice([x1, y2 - 2 * r, x1 + 2 * r, y2], 90, 180, fill=fill)
        draw.pieslice([x2 - 2 * r, y2 - 2 * r, x2, y2], 0, 90, fill=fill)
    if outline:
        draw.arc([x1, y1, x1 + 2 * r, y1 + 2 * r], 180, 270, fill=outline, width=width)
        draw.arc([x2 - 2 * r, y1, x2, y1 + 2 * r], 270, 360, fill=outline, width=width)
        draw.arc([x1, y2 - 2 * r, x1 + 2 * r, y2], 90, 180, fill=outline, width=width)
        draw.arc([x2 - 2 * r, y2 - 2 * r, x2, y2], 0, 90, fill=outline, width=width)
        draw.line([x1 + r, y1, x2 - r, y1], fill=outline, width=width)
        draw.line([x1 + r, y2, x2 - r, y2], fill=outline, width=width)
        draw.line([x1, y1 + r, x1, y2 - r], fill=outline, width=width)
        draw.line([x2, y1 + r, x2, y2 - r], fill=outline, width=width)


def draw_bullet(draw, x, y, text, bullet_color=ACCENT, color=WHITE, font=None):
    if font is None:
        font = font_body
    draw.ellipse([x, y + 10, x + 16, y + 26], fill=bullet_color)
    draw.text((x + 28, y), text, font=font, fill=color)


def draw_progress(draw, scene, total=8):
    bar_y = H - 40
    bar_x = 100
    bar_w = W - 200
    bar_h = 6
    draw.rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], fill=PANEL)
    fill_w = int(bar_w * scene / total)
    draw.rectangle([bar_x, bar_y, bar_x + fill_w, bar_y + bar_h], fill=ACCENT)
    draw.ellipse([bar_x + fill_w - 6, bar_y - 3, bar_x + fill_w + 6, bar_y + bar_h + 3], fill=ACCENT)


# ── Scene 1: Title ──
def scene_title():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Gradient orb
    for r in range(200, 0, -2):
        alpha = int(30 * (1 - r / 200))
        c = (ACCENT[0] * alpha // 255, ACCENT[1] * alpha // 255, ACCENT[2] * alpha // 255)
        draw.ellipse([W // 2 - r, 200 - r, W // 2 + r, 200 + r], fill=c)

    center_text(draw, "MiMo Chat", 280, font_title, WHITE)
    center_text(draw, "Full-Stack Chat Platform", 370, font_subtitle, ACCENT)
    center_text(draw, "Powered by Xiaomi MiMo v2.5 Pro", 430, font_body, DIM)

    # Tech badges
    badges = ["FastAPI", "WebSocket", "SQLite", "Reasoning AI"]
    start_x = W // 2 - 320
    for i, badge in enumerate(badges):
        bx = start_x + i * 170
        by = 540
        draw_rounded_rect(draw, (bx, by, bx + 150, by + 44), 22, fill=PANEL, outline=BORDER)
        bbox = draw.textbbox((0, 0), badge, font=font_small)
        tw = bbox[2] - bbox[0]
        draw.text((bx + (150 - tw) // 2, by + 10), badge, font=font_small, fill=CYAN)

    draw_progress(draw, 1)
    img.save(os.path.join(OUT, "scene_01_title.png"))


# ── Scene 2: Problem ──
def scene_problem():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    center_text(draw, "The Problem", 80, font_title, RED)

    problems = [
        "AI chat tools are closed-source or limited",
        "No visibility into how the model reasons",
        "Can't customize reasoning approach per task",
        "No conversation persistence or export",
        "Streaming responses require complex setup",
    ]
    y = 220
    for p in problems:
        draw.text((200, y), "X", font=font_subtitle, fill=RED)
        draw.text((260, y), p, font=font_body, fill=WHITE)
        y += 70

    center_text(draw, "Developers need an open, extensible chat platform", 650, font_subtitle, DIM)
    draw_progress(draw, 2)
    img.save(os.path.join(OUT, "scene_02_problem.png"))


# ── Scene 3: Solution ──
def scene_solution():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    center_text(draw, "MiMo Chat", 80, font_title, GREEN)
    center_text(draw, "The Complete Solution", 160, font_body, DIM)

    features = [
        "Real-time WebSocket streaming",
        "Reasoning trace visualization",
        "8 reasoning modes (Socratic, ELI5, Adversarial...)",
        "SQLite conversation persistence",
        "Export to Markdown and JSON",
        "Custom system prompts per chat",
        "Usage statistics dashboard",
        "REST API for programmatic access",
    ]
    y = 250
    for f in features:
        draw_bullet(draw, 250, y, f, GREEN, WHITE)
        y += 55

    draw_progress(draw, 3)
    img.save(os.path.join(OUT, "scene_03_solution.png"))


# ── Scene 4: Architecture ──
def scene_architecture():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    center_text(draw, "Architecture", 60, font_title, WHITE)

    # Boxes
    boxes = [
        (100, 350, 400, 550, "Frontend", "HTML/CSS/JS", CYAN),
        (700, 350, 1050, 550, "FastAPI", "REST + WS", ACCENT),
        (1350, 350, 1700, 550, "MiMo API", "Xiaomi v2.5", GREEN),
    ]
    for x1, y1, x2, y2, title, subtitle, color in boxes:
        draw_rounded_rect(draw, (x1, y1, x2, y2), 16, fill=PANEL, outline=color, width=2)
        center_x = (x1 + x2) // 2
        bbox = draw.textbbox((0, 0), title, font=font_subtitle)
        tw = bbox[2] - bbox[0]
        draw.text((center_x - tw // 2, y1 + 50), title, font=font_subtitle, fill=color)
        bbox2 = draw.textbbox((0, 0), subtitle, font=font_small)
        tw2 = bbox2[2] - bbox2[0]
        draw.text((center_x - tw2 // 2, y1 + 100), subtitle, font=font_small, fill=DIM)

    # Arrows
    draw.line([400, 450, 700, 450], fill=WHITE, width=3)
    draw.polygon([(700, 440), (700, 460), (720, 450)], fill=WHITE)
    draw.line([1050, 450, 1350, 450], fill=WHITE, width=3)
    draw.polygon([(1350, 440), (1350, 460), (1370, 450)], fill=WHITE)

    # DB box
    draw_rounded_rect(draw, (700, 620, 1050, 750), 16, fill=PANEL, outline=BORDER, width=2)
    bbox = draw.textbbox((0, 0), "SQLite", font=font_subtitle)
    tw = bbox[2] - bbox[0]
    draw.text(((700 + 1050) // 2 - tw // 2, 660), "SQLite", font=font_subtitle, fill=DIM)
    draw.line([875, 550, 875, 620], fill=BORDER, width=2)
    draw.polygon([(865, 620), (885, 620), (875, 640)], fill=BORDER)

    # Labels
    draw.text((450, 400), "WebSocket", font=font_small, fill=DIM)
    draw.text((1100, 400), "httpx async", font=font_small, fill=DIM)

    center_text(draw, "Clean separation: Frontend <-> API <-> Model", 850, font_body, DIM)
    draw_progress(draw, 4)
    img.save(os.path.join(OUT, "scene_04_architecture.png"))


# ── Scene 5: Reasoning Modes ──
def scene_reasoning():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    center_text(draw, "8 Reasoning Modes", 60, font_title, ACCENT)
    center_text(draw, "Choose how MiMo thinks about your problem", 140, font_body, DIM)

    modes = [
        ("Default", "Natural reasoning", ACCENT),
        ("Step-by-Step", "Sequential breakdown", CYAN),
        ("Socratic", "Self-questioning", GREEN),
        ("Adversarial", "Argue both sides", RED),
        ("ELI5", "Simple explanations", (255, 193, 7)),
        ("Academic", "Formal rigor", (156, 39, 176)),
        ("Creative", "Lateral thinking", (255, 152, 0)),
        ("Concise", "Direct, no filler", (33, 150, 243)),
    ]

    col_w = 400
    row_h = 120
    start_x = (W - col_w * 2 - 40) // 2
    start_y = 220

    for i, (name, desc, color) in enumerate(modes):
        col = i % 2
        row = i // 2
        x = start_x + col * (col_w + 40)
        y = start_y + row * row_h

        draw_rounded_rect(draw, (x, y, x + col_w, y + 100), 12, fill=PANEL, outline=color, width=2)
        draw.ellipse([x + 20, y + 35, x + 44, y + 59], fill=color)
        draw.text((x + 60, y + 20), name, font=font_subtitle, fill=color)
        draw.text((x + 60, y + 60), desc, font=font_small, fill=DIM)

    draw_progress(draw, 5)
    img.save(os.path.join(OUT, "scene_05_reasoning.png"))


# ── Scene 6: Demo ──
def scene_demo():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    center_text(draw, "Live Chat Demo", 50, font_title, WHITE)

    # Terminal window
    tx, ty = 150, 160
    tw_box, th_box = W - 300, H - 260
    draw_rounded_rect(draw, (tx, ty, tx + tw_box, ty + th_box), 16, fill=(10, 10, 20))

    # Title bar
    draw.rectangle([tx, ty, tx + tw_box, ty + 40], fill=PANEL)
    draw.ellipse([tx + 15, ty + 12, tx + 29, ty + 26], fill=RED)
    draw.ellipse([tx + 35, ty + 12, tx + 49, ty + 26], fill=(255, 193, 7))
    draw.ellipse([tx + 55, ty + 12, tx + 69, ty + 26], fill=GREEN)
    draw.text((tx + tw_box // 2 - 60, ty + 8), "MiMo Chat", font=font_small, fill=DIM)

    # Chat messages
    cy = ty + 70
    draw.text((tx + 40, cy), "You:", font=font_label, fill=ACCENT)
    draw.text((tx + 110, cy), "Explain quantum entanglement", font=font_body, fill=WHITE)
    cy += 50
    draw.text((tx + 40, cy), "MiMo:", font=font_label, fill=GREEN)
    draw.text((tx + 130, cy), "Thinking...", font=font_body, fill=DIM)
    cy += 40

    # Reasoning trace
    draw_rounded_rect(draw, (tx + 40, cy, tx + tw_box - 40, cy + 200), 8, fill=SURFACE, outline=CYAN, width=1)
    draw.text((tx + 60, cy + 10), "Reasoning Trace (expanded)", font=font_label, fill=CYAN)
    reasoning_lines = [
        "Quantum entanglement: two particles become correlated",
        "Measurement of one instantly determines the other",
        "Key insight: this happens regardless of distance",
        "Not faster-than-light communication — correlation only",
        "Bell's theorem proves no hidden variables exist",
    ]
    ry = cy + 45
    for line in reasoning_lines:
        draw.text((tx + 70, ry), "> " + line, font=font_small, fill=CYAN)
        ry += 30

    cy += 220
    draw.text((tx + 60, cy), "Quantum entanglement is when two particles share", font=font_body, fill=WHITE)
    draw.text((tx + 60, cy + 35), "a quantum state. Measuring one instantly reveals", font=font_body, fill=WHITE)
    draw.text((tx + 60, cy + 70), "information about the other, no matter the distance.", font=font_body, fill=WHITE)

    # Stats
    cy += 120
    draw.text((tx + 60, cy), "1.2s  |  847 tokens  |  312 reasoning", font=font_small, fill=DIM)

    draw_progress(draw, 6)
    img.save(os.path.join(OUT, "scene_06_demo.png"))


# ── Scene 7: Stats ──
def scene_stats():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    center_text(draw, "Project Highlights", 80, font_title, WHITE)

    cards = [
        ("14", "Files", ACCENT),
        ("2,032", "Lines of Code", CYAN),
        ("10", "Tests Passing", GREEN),
        ("8", "Reasoning Modes", (255, 193, 7)),
    ]

    card_w = 360
    gap = 40
    start_x = (W - (card_w * 4 + gap * 3)) // 2

    for i, (num, label, color) in enumerate(cards):
        x = start_x + i * (card_w + gap)
        y = 250
        draw_rounded_rect(draw, (x, y, x + card_w, y + 250), 16, fill=PANEL, outline=color, width=2)

        bbox = draw.textbbox((0, 0), num, font=font_big_num)
        tw = bbox[2] - bbox[0]
        draw.text((x + (card_w - tw) // 2, y + 50), num, font=font_big_num, fill=color)

        bbox2 = draw.textbbox((0, 0), label, font=font_subtitle)
        tw2 = bbox2[2] - bbox2[0]
        draw.text((x + (card_w - tw2) // 2, y + 165), label, font=font_subtitle, fill=DIM)

    # Tech stack row
    center_text(draw, "Tech Stack", 580, font_subtitle, DIM)
    techs = ["Python 3.11", "FastAPI", "SQLAlchemy", "httpx", "WebSocket", "Pillow"]
    start_x = (W - len(techs) * 180) // 2
    for i, tech in enumerate(techs):
        tx = start_x + i * 180
        draw_rounded_rect(draw, (tx, 640, tx + 160, 685), 22, fill=SURFACE, outline=BORDER)
        bbox = draw.textbbox((0, 0), tech, font=font_small)
        tw = bbox[2] - bbox[0]
        draw.text((tx + (160 - tw) // 2, 652), tech, font=font_small, fill=WHITE)

    center_text(draw, "All tests passing  |  Fully documented  |  MIT Licensed", 750, font_body, GREEN)
    draw_progress(draw, 7)
    img.save(os.path.join(OUT, "scene_07_stats.png"))


# ── Scene 8: CTA ──
def scene_cta():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Gradient orb
    for r in range(250, 0, -2):
        alpha = int(25 * (1 - r / 250))
        c = (ACCENT[0] * alpha // 255, ACCENT[1] * alpha // 255, ACCENT[2] * alpha // 255)
        draw.ellipse([W // 2 - r, 300 - r, W // 2 + r, 300 + r], fill=c)

    center_text(draw, "Get Started", 200, font_title, WHITE)
    center_text(draw, "MiMo Chat is open source and ready to use", 290, font_body, DIM)

    # Repo
    draw_rounded_rect(draw, (460, 380, 1460, 440), 12, fill=PANEL, outline=ACCENT, width=2)
    center_text(draw, "github.com/ernasudilo-cli/mimo-chat", 393, font_mono, ACCENT)

    # Install
    draw_rounded_rect(draw, (460, 480, 1460, 540), 12, fill=PANEL, outline=GREEN, width=2)
    center_text(draw, "pip install -r requirements.txt && uvicorn backend.app:app", 493, font_mono, GREEN)

    # Deploy
    center_text(draw, "mimo-chat-sigma.vercel.app", 610, font_body, CYAN)

    center_text(draw, "Star the repo if you find it useful!", 720, font_subtitle, DIM)

    draw_progress(draw, 8)
    img.save(os.path.join(OUT, "scene_08_cta.png"))


# ── Render all ──
if __name__ == "__main__":
    scene_title()
    scene_problem()
    scene_solution()
    scene_architecture()
    scene_reasoning()
    scene_demo()
    scene_stats()
    scene_cta()
    print("All 8 frames rendered.")
