import csv
import json
import math
import os
import random
import sqlite3
import sys
import time
from array import array
from pathlib import Path
from types import SimpleNamespace

import pygame

WIDTH, HEIGHT = 1040, 700
FPS = 60
BG = (17, 28, 49)
PANEL = (30, 46, 72)
INK = (241, 246, 255)
MUTED = (174, 192, 217)
GOLD = (255, 203, 86)
MINT = (90, 224, 173)
CORAL = (255, 119, 112)
BLUE = (104, 173, 255)

STAGES = [
    {"name": "Number Forest", "topic": "BODMAS & number skills", "crystal": "🌿", "color": (74, 174, 128)},
    {"name": "Fraction Falls", "topic": "Fractions & sharing", "crystal": "💧", "color": (76, 164, 224)},
    {"name": "Algebra Peaks", "topic": "Patterns & early algebra", "crystal": "🔷", "color": (165, 127, 226)},
    {"name": "Shape Sun Temple", "topic": "Shapes & everyday maths", "crystal": "☀", "color": (230, 163, 72)},
]

FIXED = {
    (0, 0): ("6 + 3 × 4", 18, "Do multiplication before addition: 3 × 4, then add 6."),
    (0, 1): ("24 ÷ 6 + 5", 9, "Divide first: 24 ÷ 6 = 4, then add 5."),
    (0, 2): ("(8 + 4) ÷ 3", 4, "Brackets first: 8 + 4 = 12. Then divide by 3."),
    (0, 3): ("30 − 2 × 7", 16, "Multiply first: 2 × 7 = 14. Then subtract from 30."),
    (0, 4): ("18 ÷ 3 × 2", 12, "Division and multiplication go left to right."),
    (1, 0): ("½ of 18 mangoes", 9, "Half means split into 2 equal groups."),
    (1, 1): ("¼ of 20 ladoos", 5, "One quarter means divide by 4."),
    (1, 2): ("½ + ¼ = how many quarters?", 3, "One half is the same as two quarters."),
    (1, 3): ("3/5 of 20 beads", 12, "Find one fifth (20 ÷ 5), then take 3 groups."),
    (1, 4): ("A 10 rupee snack costs 7. Change?", 3, "Subtract the cost from 10."),
    (2, 0): ("□ + 5 = 12. What is □?", 7, "Undo +5 by subtracting 5 from both sides."),
    (2, 1): ("3 × □ = 21", 7, "What number multiplied by 3 makes 21?"),
    (2, 2): ("x − 4 = 9. Find x.", 13, "Undo −4 by adding 4."),
    (2, 3): ("2 × x = 16. Find x.", 8, "Divide 16 into 2 equal groups."),
    (2, 4): ("A pattern goes 4, 7, 10, __", 13, "The pattern adds 3 each time."),
    (3, 0): ("A square has sides of 5 cm. Perimeter?", 20, "A square has 4 equal sides."),
    (3, 1): ("How many sides has a triangle?", 3, "Tri means three."),
    (3, 2): ("2 rows of 6 seeds. How many seeds?", 12, "Add 6 + 6 or multiply 2 × 6."),
    (3, 3): ("A bus has 24 seats. 6 are empty. How many are used?", 18, "Subtract the empty seats."),
    (3, 4): ("One notebook costs 8 rupees. Cost of 3?", 24, "Add 8 three times or multiply 8 × 3."),
}


def question_for(stage, level):
    if (stage, level) in FIXED:
        return FIXED[(stage, level)]
    return FIXED[(stage, level)]


# ======================================================================
# ENDLESS MUSHROOM KINGDOM ADVENTURE — additions (classic trails above are kept)
# ======================================================================
GROUND_Y = 560
TILE = 40
PW, PH = 34, 54              # Mario's collision box
GRAVITY = 0.65
JUMP_SPEED = -13.2
SKY_TOP, SKY_BOTTOM = (88, 152, 252), (176, 220, 255)

OUTFITS = [
    {"id": "classic", "name": "Classic Red", "price": 0, "cap": (224, 36, 36), "shirt": (224, 36, 36), "overall": (40, 80, 200)},
    {"id": "green", "name": "Green Hero", "price": 60, "cap": (40, 170, 70), "shirt": (40, 170, 70), "overall": (40, 60, 170)},
    {"id": "fire", "name": "Fire Suit", "price": 100, "cap": (250, 250, 250), "shirt": (250, 250, 250), "overall": (230, 60, 30)},
    {"id": "sky", "name": "Sky Blue", "price": 140, "cap": (60, 150, 240), "shirt": (60, 150, 240), "overall": (250, 200, 50)},
    {"id": "gold", "name": "Golden Hero", "price": 220, "cap": (250, 200, 40), "shirt": (250, 214, 80), "overall": (170, 100, 20)},
    {"id": "star", "name": "Star Suit", "price": 320, "cap": (150, 70, 220), "shirt": (190, 120, 250), "overall": (250, 210, 60)},
]
POWERUPS = [
    {"id": "shield", "name": "Shield Flower", "price": 30, "key": "Z", "desc": "Blocks the next hit or fall."},
    {"id": "fifty", "name": "50:50 Star", "price": 20, "key": "F", "desc": "Removes 2 wrong answers in a battle."},
    {"id": "magnet", "name": "Coin Magnet", "price": 40, "key": "X", "desc": "Pulls in coins for 30 seconds."},
    {"id": "double", "name": "Double Coins", "price": 60, "key": "C", "desc": "Coins count twice for 60 seconds."},
    {"id": "mushroom", "name": "Heart Mushroom", "price": 45, "key": "V", "desc": "Restore one lost heart (maximum 3)."},
]
ACHIEVEMENTS = [
    ("first_steps", "First Steps", "Run 100 metres in one adventure.", 5, lambda s: s["best_distance"] >= 100),
    ("marathon", "Kingdom Marathon", "Run 1000 metres in one adventure.", 30, lambda s: s["best_distance"] >= 1000),
    ("horizon", "Beyond the Horizon", "Run 3000 metres in one adventure.", 80, lambda s: s["best_distance"] >= 3000),
    ("coins50", "Coin Collector", "Collect 50 coins in total.", 10, lambda s: s["coins_total"] >= 50),
    ("coins500", "Treasure Hunter", "Collect 500 coins in total.", 60, lambda s: s["coins_total"] >= 500),
    ("first_win", "First Victory", "Beat your first enemy with maths.", 10, lambda s: s["goomba"] + s["koopa"] + s["piranha"] + s["boss"] >= 1),
    ("goomba5", "Goomba Buster", "Beat 5 Goombas.", 15, lambda s: s["goomba"] >= 5),
    ("koopa5", "Koopa Trooper", "Beat 5 Koopas.", 20, lambda s: s["koopa"] >= 5),
    ("plant3", "Plant Pal", "Beat 3 Piranha Plants.", 20, lambda s: s["piranha"] >= 3),
    ("boss1", "Boss Buster", "Beat a boss.", 50, lambda s: s["boss"] >= 1),
    ("streak5", "Hot Streak", "Get 5 answers right in a row.", 20, lambda s: s["best_streak"] >= 5),
    ("streak15", "Maths Master", "Get 15 answers right in a row.", 60, lambda s: s["best_streak"] >= 15),
    ("allops", "Four Operations", "Answer right with +, −, × and ÷.", 25, lambda s: len(set(s["ops"])) >= 4),
    ("correct50", "Brain Power", "Answer 50 questions correctly.", 40, lambda s: s["correct"] >= 50),
    ("fashion", "Fashion Star", "Own 3 outfits.", 30, lambda s: s["outfits"] >= 3),
    ("shopper", "Happy Shopper", "Buy something in the shop.", 10, lambda s: s["purchases"] >= 1),
]
DEFAULT_EXTRA = {
    "stats": {"best_distance": 0, "high_score": 0, "coins_total": 0, "correct": 0, "wrong": 0, "goomba": 0, "koopa": 0,
              "piranha": 0, "boss": 0, "best_streak": 0, "current_streak": 0, "ops": [], "purchases": 0, "runs": 0, "outfits": 1},
    "inventory": {"shield": 0, "fifty": 0, "magnet": 0, "double": 0, "mushroom": 0},
    "owned": ["classic"], "equipped": "classic", "achievements": [], "skill": 0.5,
    "learning": {"science_enabled": False, "mode": "Maths Only", "difficulty": "Adaptive"},
}
OP_SYMBOL = {"add": "+", "sub": "−", "mul": "×", "div": "÷"}
OP_NAME = {"add": "Addition", "sub": "Subtraction", "mul": "Multiplication", "div": "Division"}
ENEMY_INFO = {
    "goomba": {"name": "Goomba", "ops": ["add", "sub"], "coins": 3, "xp": 5, "score": 100},
    "koopa": {"name": "Koopa", "ops": ["mul", "div"], "coins": 4, "xp": 6, "score": 150},
    "piranha": {"name": "Piranha Plant", "ops": ["add", "sub", "mul", "div"], "coins": 5, "xp": 8, "score": 200},
    "boss": {"name": "Boss", "ops": ["add", "sub", "mul", "div"], "coins": 25, "xp": 30, "score": 1000},
}
BOSS_NAMES = ["King Koopa", "Giant Goomba", "Piranha King"]
STORIES = {
    "add": ["{n} hides {a} coins in one bush and {b} in another. How many coins?",
            "Mario picks {a} mushrooms, then {b} more. How many mushrooms?"],
    "sub": ["Mario had {a} coins and spent {b} at the shop. How many are left?",
            "There are {a} bricks. {b} are smashed. How many are left?"],
    "mul": ["{b} pipes hide {a} coins each. How many coins in all?",
            "{b} bags hold {a} stars each. How many stars?"],
    "div": ["Share {a} mushrooms equally with {b} friends. How many each?",
            "{a} coins go into {b} equal boxes. How many in each box?"],
}

SCIENCE_QUESTIONS = [
    ("Physics", "What force pulls a dropped mango toward the ground?", ["Gravity", "Magnetism", "Friction", "Sound"], "Gravity", "Earth's gravity pulls objects toward the ground."),
    ("Physics", "What is the unit used to measure force?", ["Newton", "Litre", "Metre", "Watt"], "Newton", "Force is measured in newtons (N)."),
    ("Physics", "Which material is a good electrical conductor?", ["Copper", "Rubber", "Dry wood", "Plastic"], "Copper", "Copper lets electric current pass through it."),
    ("Physics", "Sound is made when an object…", ["vibrates", "freezes", "melts", "shines"], "vibrates", "A vibrating object makes sound waves."),
    ("Physics", "A smooth mirror mostly…", ["reflects light", "makes light", "uses up light", "stops gravity"], "reflects light", "Light bounces off a smooth mirror."),
    ("Physics", "Which simple machine helps lift a bucket from a well?", ["Pulley", "Thermometer", "Compass", "Battery"], "Pulley", "A pulley changes the direction of a pulling force."),
    ("Physics", "Which change can make a bicycle slow down?", ["Friction from brakes", "More sunlight", "A louder bell", "A bigger shadow"], "Friction from brakes", "Brake pads create friction against the wheel."),
    ("Physics", "Which travels faster through air?", ["Light", "Sound", "Both at the same speed", "Neither"], "Light", "We see lightning before we hear its thunder."),
    ("Chemistry", "What is the chemical formula for water?", ["H₂O", "CO₂", "O₂", "NaCl"], "H₂O", "A water molecule contains hydrogen and oxygen: H₂O."),
    ("Chemistry", "Ice changing into liquid water is called…", ["melting", "freezing", "rusting", "condensing"], "melting", "When a solid warms into a liquid, it melts."),
    ("Chemistry", "What does clean blue litmus paper do in an acid?", ["Turn red", "Turn green", "Turn yellow", "Stay blue always"], "Turn red", "Acids turn blue litmus paper red."),
    ("Chemistry", "Dissolving salt in water makes a…", ["solution", "metal", "gas", "new planet"], "solution", "A solution forms when a substance dissolves in a liquid."),
    ("Chemistry", "Iron rusts when it reacts with oxygen and…", ["water", "sugar", "sand", "chalk"], "water", "Rusting needs oxygen and water (moisture)."),
    ("Chemistry", "Which is a gas at room temperature?", ["Oxygen", "Stone", "Ice", "Copper wire"], "Oxygen", "Oxygen is a gas in the air around us."),
    ("Chemistry", "Heating water until it becomes water vapour is…", ["evaporation", "freezing", "rusting", "crushing"], "evaporation", "Heat changes liquid water into water vapour."),
    ("Chemistry", "Which kitchen ingredient is commonly acidic?", ["Lemon juice", "Clean water", "Cooking oil", "Sugar"], "Lemon juice", "Lemon juice contains citric acid."),
    ("Biology", "Which part of a plant usually absorbs water from soil?", ["Roots", "Petals", "Fruit", "Seeds"], "Roots", "Roots take up water and minerals from the soil."),
    ("Biology", "Which gas do green plants take in for photosynthesis?", ["Carbon dioxide", "Oxygen", "Helium", "Hydrogen"], "Carbon dioxide", "Plants use carbon dioxide, water and sunlight to make food."),
    ("Biology", "Which organ pumps blood around your body?", ["Heart", "Lung", "Stomach", "Kidney"], "Heart", "The heart pumps blood through blood vessels."),
    ("Biology", "Which organs help us breathe?", ["Lungs", "Ears", "Teeth", "Bones"], "Lungs", "The lungs take oxygen from the air into the body."),
    ("Biology", "Animals that eat only plants are called…", ["Herbivores", "Carnivores", "Decomposers", "Machines"], "Herbivores", "Herbivores get their food from plants."),
    ("Biology", "What is the basic building block of living things?", ["Cell", "Brick", "Cloud", "Seed coat"], "Cell", "All living things are made of one or more cells."),
    ("Biology", "Which teeth are mainly used for cutting food?", ["Incisors", "Molars", "Wisdom teeth", "Canines only"], "Incisors", "The flat front teeth called incisors cut food."),
    ("Biology", "A baby frog is first called a…", ["tadpole", "caterpillar", "chick", "calf"], "tadpole", "A frog hatches as a tadpole and changes as it grows."),
    ("Environment", "Which is a renewable source of energy?", ["Sunlight", "Coal", "Petrol", "Diesel"], "Sunlight", "Sunlight is naturally replenished every day."),
    ("Environment", "Which action helps reduce waste?", ["Reuse a water bottle", "Throw litter in a stream", "Burn plastic", "Use a new bag each time"], "Reuse a water bottle", "Using an item again means less rubbish is made."),
    ("Environment", "What should we do with a dripping tap?", ["Close or repair it", "Leave it running", "Pour oil on it", "Add soap"], "Close or repair it", "Fixing leaks saves clean water."),
    ("Environment", "Which item can usually break down naturally?", ["Banana peel", "Plastic bottle", "Glass jar", "Aluminium can"], "Banana peel", "A banana peel is biodegradable and decomposes naturally."),
    ("Environment", "Smoke from burning rubbish can make the…", ["air dirty", "soil sweeter", "water cleaner", "sun colder"], "air dirty", "Smoke adds harmful particles and gases to the air."),
    ("Environment", "In a simple food chain, green plants are…", ["producers", "predators only", "rocks", "pollution"], "producers", "Plants produce their own food using sunlight."),
    ("Environment", "Planting trees can help because trees…", ["take in carbon dioxide", "make plastic", "remove all rain", "create petrol"], "take in carbon dioxide", "Trees absorb carbon dioxide as they grow."),
    ("General Science", "Which tool measures temperature?", ["Thermometer", "Ruler", "Compass", "Balance"], "Thermometer", "A thermometer measures how hot or cold something is."),
]


def make_question(op, skill):
    """Make one maths question for the given skill level (0 = easiest, 7 = hardest)."""
    t = max(0, min(7, int(skill)))
    hi = [9, 20, 50, 99, 250, 600, 999, 2999][t]
    am = [5, 6, 9, 10, 12, 15, 20, 25][t]
    bm = [3, 5, 5, 9, 10, 12, 12, 15][t]
    if op == "add":
        a, b = random.randint(max(2, hi // 3), hi), random.randint(2, hi)
        ans = a + b
        near = [a - b if a > b else b - a, ans + 10, ans - 10]
        hint = f"Add the ones first, then the tens. {a} + {b}."
    elif op == "sub":
        a = random.randint(max(5, hi // 2), hi + 5)
        b = random.randint(1, a - 1)
        ans = a - b
        near = [a + b, ans + 10, ans - 10]
        hint = f"Count up from {b} to {a}, or think: {b} + ? = {a}."
    elif op == "mul":
        a, b = random.randint(2, am), random.randint(2, bm)
        ans = a * b
        near = [a * (b + 1), a * (b - 1), (a + 1) * b, a + b]
        hint = f"{a} × {b} means {b} equal groups of {a}. Add {a} again and again."
    else:
        q, b = random.randint(2, am), random.randint(2, bm)
        a, ans = q * b, q
        near = [q + 1, q - 1, a - b]
        hint = f"Think: {b} × ? = {a}. Which number fits?"
    return {"op": op, "tier": t, "a": a, "b": b, "text": f"{a} {OP_SYMBOL[op]} {b}", "answer": ans,
            "near": near, "hint": hint, "subject": "Maths", "topic": OP_NAME[op]}


def make_science_question(skill=2):
    easy={0,1,2,3,4,5,8,9,11,13,14,16,17,18,19,23,24,25,26,27,31}
    challenging={6,7,10,12,15,20,21,22,28,29,30}
    if skill < 2: bank=[SCIENCE_QUESTIONS[i] for i in sorted(easy)]
    elif skill >= 4: bank=[SCIENCE_QUESTIONS[i] for i in sorted(challenging)]
    else: bank=SCIENCE_QUESTIONS
    category, prompt, options, answer, hint = random.choice(bank)
    return {"op": "science", "tier": max(0, min(7, int(skill))), "text": prompt,
            "answer": answer, "near": [], "hint": hint, "subject": "Science", "topic": category,
            "science_options": list(options)}


def science_options(q):
    values = list(q["science_options"])
    random.shuffle(values)
    return values


def build_options(answer, near):
    """Four shuffled options: the answer plus three believable wrong ones."""
    near = [c for c in dict.fromkeys(near) if c >= 0 and c != answer]
    close = [answer + d for d in (1, -1, 2, -2, 3, -3, 5, -5, 10, -10)]
    close = [c for c in close if c >= 0 and c != answer and c not in near]
    random.shuffle(near)
    wrong = near[:2]
    for c in close:
        if len(wrong) >= 3:
            break
        if c not in wrong:
            wrong.append(c)
    extra = 11
    while len(wrong) < 3:
        if answer + extra not in wrong:
            wrong.append(answer + extra)
        extra += 1
    opts = [answer] + wrong[:3]
    random.shuffle(opts)
    return opts


def default_extra():
    return json.loads(json.dumps(DEFAULT_EXTRA))


def load_extra(con, email):
    data = default_extra()
    row = con.execute("SELECT extra FROM players WHERE email=?", (email,)).fetchone()
    try:
        saved = json.loads(row[0]) if row and row[0] else {}
    except (ValueError, TypeError):
        saved = {}
    for key, value in saved.items():
        if key in ("stats", "inventory", "learning") and isinstance(value, dict):
            data[key].update(value)
        elif key in data:
            data[key] = value
    if "classic" not in data["owned"]:
        data["owned"].insert(0, "classic")
    return data


def save_extra(con, email, extra):
    con.execute("UPDATE players SET extra=? WHERE email=?", (json.dumps(extra), email))
    con.commit()


def wrap_text(font, text, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if font.size(trial)[0] <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


ENDLESS_SCREENS = ("endless", "battle", "pause", "shop", "achievements")


def db_path():
    root = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "MathQuest"
    root.mkdir(parents=True, exist_ok=True)
    return root / "mathquest.sqlite3"


def connect_db():
    con = sqlite3.connect(db_path())
    con.execute("""CREATE TABLE IF NOT EXISTS players(
        email TEXT PRIMARY KEY, display_name TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        unlocked_stage INTEGER NOT NULL DEFAULT 0, xp INTEGER NOT NULL DEFAULT 0, coins INTEGER NOT NULL DEFAULT 0,
        completed_levels TEXT NOT NULL DEFAULT '')""")
    con.execute("""CREATE TABLE IF NOT EXISTS answers(
        id INTEGER PRIMARY KEY, email TEXT NOT NULL, stage INTEGER NOT NULL, level INTEGER NOT NULL,
        topic TEXT NOT NULL, question TEXT NOT NULL, expected_answer TEXT NOT NULL,
        submitted_answer TEXT NOT NULL, correct INTEGER NOT NULL, response_ms INTEGER NOT NULL,
        attempt_number INTEGER NOT NULL, hint_used INTEGER NOT NULL, answered_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    con.execute("""CREATE TABLE IF NOT EXISTS game_sessions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL, started_at TEXT DEFAULT CURRENT_TIMESTAMP,
        ended_at TEXT, mode TEXT NOT NULL, difficulty TEXT NOT NULL, score INTEGER NOT NULL DEFAULT 0,
        coins INTEGER NOT NULL DEFAULT 0, distance INTEGER NOT NULL DEFAULT 0, answers INTEGER NOT NULL DEFAULT 0,
        correct INTEGER NOT NULL DEFAULT 0, end_reason TEXT NOT NULL DEFAULT '')""")
    cols = {row[1] for row in con.execute("PRAGMA table_info(players)")}
    if "extra" not in cols:
        con.execute("ALTER TABLE players ADD COLUMN extra TEXT NOT NULL DEFAULT '{}'")
    con.commit()
    return con


def get_player(con, email):
    return con.execute("SELECT email,display_name,unlocked_stage,xp,coins,completed_levels FROM players WHERE email=?", (email,)).fetchone()


def parse_completed(value):
    return {tuple(map(int, x.split("-"))) for x in value.split(",") if x}


def save_completed(con, email, done):
    val = ",".join(f"{s}-{l}" for s, l in sorted(done))
    con.execute("UPDATE players SET completed_levels=? WHERE email=?", (val, email))
    con.commit()


def export_csv(con, email):
    target = Path.home() / "Documents" / "MathQuest" / "exports"
    target.mkdir(parents=True, exist_ok=True)
    name = "math_quest_answers.csv"
    path = target / name
    rows = con.execute("SELECT answered_at,stage,level,topic,question,submitted_answer,expected_answer,correct,response_ms,attempt_number,hint_used FROM answers WHERE email=? ORDER BY id", (email,)).fetchall()
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["answered_at", "stage", "level", "topic", "question", "submitted_answer", "expected_answer", "correct", "response_ms", "attempt_number", "hint_used"])
        w.writerows(rows)
    return path


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Math Quest — The Adventure of Numbers")
        self.window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.fullscreen = False
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("segoeui,arial", 24)
        self.small = pygame.font.SysFont("segoeui,arial", 18)
        self.big = pygame.font.SysFont("segoeui,arial", 45, bold=True)
        self.title = pygame.font.SysFont("segoeui,arial", 32, bold=True)
        self.text_cache = {}
        self.db = connect_db()
        self.email, self.player = "", None
        self.screen_name = "login"
        self.email_input, self.name_input = "", ""
        self.focus = "email"
        self.stage, self.level = 0, 0
        self.done, self.attempts, self.hint_used = set(), 0, False
        self.feedback, self.feedback_color = "", MINT
        self.started = time.perf_counter()
        self.option_values = []
        self.rewards_shown = False
        self.init_endless_assets()
        # Start in an immersive laptop display; F11 or Settings returns to a window.
        self.set_fullscreen(True)

    def text(self, value, x, y, color=INK, font=None, center=False):
        f = font or self.font
        key = (str(value), tuple(color), id(f))
        surf = self.text_cache.get(key)
        if surf is None:
            if len(self.text_cache) > 400:
                self.text_cache.clear()
            surf = f.render(str(value), True, color)
            self.text_cache[key] = surf
        rect = surf.get_rect()
        if center:
            rect.center = (x, y)
        else:
            rect.topleft = (x, y)
        self.screen.blit(surf, rect)

    def panel(self, rect, color=PANEL, radius=18):
        pygame.draw.rect(self.screen, color, rect, border_radius=radius)

    def button(self, label, rect, color=BLUE, text_color=BG):
        rect = pygame.Rect(rect)
        pygame.draw.rect(self.screen, color, rect, border_radius=14)
        self.text(label, rect.centerx, rect.centery, text_color, self.font, True)

    def draw_header(self, subtitle=""):
        self.text("MATH QUEST", 34, 24, GOLD, self.title)
        self.text(subtitle, 36, 64, MUTED, self.small)
        if self.player:
            self.text(f"{self.player[1]}   ✦ {self.player[3]} XP   ● {self.player[4]} coins", 650, 35, INK, self.small)

    def draw_login(self):
        self.screen.fill(BG)
        self.text("A little maths. A big adventure.", WIDTH//2, 135, GOLD, self.big, True)
        self.text("Your progress stays on this computer. Play offline anytime.", WIDTH//2, 190, MUTED, self.font, True)
        self.panel((260, 245, 520, 300))
        self.text("PLAYER LOGIN", 300, 272, INK, self.title)
        self.text("Email ID", 300, 330, MUTED, self.small)
        self.panel((300, 354, 440, 48), (45, 64, 94), 10)
        self.text(self.email_input + ("▏" if self.focus == "email" else ""), 314, 365, INK, self.font)
        self.text("Player name", 300, 417, MUTED, self.small)
        self.panel((300, 441, 440, 48), (45, 64, 94), 10)
        self.text(self.name_input + ("▏" if self.focus == "name" else ""), 314, 452, INK, self.font)
        self.button("ENTER ADVENTURE   ↵", (370, 510, 300, 52), GOLD, BG)
        if self.feedback:
            self.text(self.feedback, WIDTH//2, 575, self.feedback_color, self.small, True)
        self.text("Click a box to type • Enter to continue • Email is saved only on this device", WIDTH//2, 635, MUTED, self.small, True)

    def login(self):
        email = self.email_input.strip().lower()
        name = self.name_input.strip() or (email.split("@")[0] if "@" in email else "Adventurer")
        if "@" not in email or "." not in email.split("@")[-1]:
            self.feedback, self.feedback_color = "Please enter a valid email address.", CORAL
            return
        old = get_player(self.db, email)
        if not old:
            self.db.execute("INSERT INTO players(email,display_name) VALUES (?,?)", (email, name))
            self.db.commit()
        else:
            self.db.execute("UPDATE players SET display_name=? WHERE email=?", (name, email))
            self.db.commit()
        self.email, self.player = email, get_player(self.db, email)
        self.done = parse_completed(self.player[5])
        self.extra = load_extra(self.db, email)
        self.pending_coins, self.pending_xp = 0, 0
        self.rs, self.battle = None, None
        self.screen_name = "home"

    def draw_home(self):
        self.screen.blit(self.sprites["sky"], (0, 0))
        # Painted skyline and a tiny running hero give the title map a living game-world frame.
        for i, mountain in enumerate(self.sprites["mountains"]):
            self.screen.blit(mountain, (i * 255 - 80, 35))
        self.screen.blit(self.sprites["castle"], (840, 4))
        self.screen.blit(self.sprites["clouds"][1], (35 + int(self.visual_time * 8) % 180, 26))
        self.draw_mario(self.screen, 955, 87 + int(math.sin(self.visual_time * 4) * 3), self.outfit(), self.visual_time * 8, True)
        pygame.draw.rect(self.screen, (65, 160, 72), (0, 685, WIDTH, 15))
        self.draw_header("Run the endless Mushroom Kingdom, beat enemies with maths and collect coins!")
        self.text("Classic trails: crystals", WIDTH//2, 118, MUTED, self.title, True)
        for i, s in enumerate(STAGES):
            x, y = 90 + i*235, 150
            unlocked = i <= self.player[2]
            self.panel((x, y, 205, 215), (35, 58, 77) if unlocked else (34, 39, 53))
            self.text(["I", "II", "III", "IV"][i], x+102, y+34, GOLD if unlocked else MUTED, self.title, True)
            self.text(s["name"], x+102, y+86, INK if unlocked else MUTED, self.small, True)
            self.text(s["topic"], x+102, y+121, MUTED, self.small, True)
            count = sum((i,l) in self.done for l in range(5))
            self.text(f"{count}/5 trails complete" if unlocked else "🔒 Finish the stage before", x+102, y+170, MINT if count == 5 else MUTED, self.small, True)
            if not unlocked:
                self.text("this one", x+102, y+194, MUTED, self.small, True)
            pygame.draw.rect(self.screen, s["color"], (x, y, 205, 9), border_radius=5)
        buttons = [("endless", "PLAY ENDLESS ADVENTURE", (250, 388, 540, 68), GOLD),
                   ("shop", "SHOP", (95, 474, 260, 50), MINT),
                   ("achievements", "ACHIEVEMENTS", (390, 474, 260, 50), (255, 170, 90)),
                   ("classic", "CLASSIC TRAILS", (685, 474, 260, 50), BLUE),
                   ("progress", "LEARNING DASHBOARD", (230, 540, 260, 50), BLUE),
                   ("how", "HOW TO PLAY", (550, 540, 250, 50), BLUE),
                   ("settings", "SETTINGS", (815, 540, 160, 50), (180, 190, 255))]
        self.home_rects = {}
        for name, label, rect, color in buttons:
            self.button(label, rect, color, BG)
            self.home_rects[name] = pygame.Rect(rect)
        st = self.extra["stats"]
        self.text(f"Best run {st['best_distance']} m   •   High score {st['high_score']}   •   Achievements {len(self.extra['achievements'])}/{len(ACHIEVEMENTS)}", WIDTH//2, 618, MUTED, self.small, True)
        self.text("Esc: return to title", 860, 662, MUTED, self.small)

    def new_level(self, stage, level):
        self.stage, self.level = stage, level
        self.attempts, self.hint_used, self.feedback = 0, False, ""
        self.started = time.perf_counter()
        self.world_width = 2360
        self.gate_x = 2240
        self.player_x, self.player_y, self.player_vy = 90.0, 0.0, 0.0
        self.player_w, self.player_h = 38, 54
        self.camera_x = 0
        self.grounded = False
        self.health = 3
        self.coins_in_level = [
            [180, 470], [270, 400], [370, 465], [620, 430], [760, 365],
            [910, 465], [1160, 430], [1330, 380], [1510, 465], [1770, 425],
            [1940, 365], [2100, 465],
        ]
        self.hazards = [350, 700, 930, 1240, 1530, 1810, 2050]
        self.platforms = [
            pygame.Rect(0, 560, 470, 180), pygame.Rect(560, 560, 440, 180),
            pygame.Rect(1080, 560, 500, 180), pygame.Rect(1660, 560, 700, 180),
            pygame.Rect(230, 475, 130, 18), pygame.Rect(615, 425, 150, 18),
            pygame.Rect(840, 475, 130, 18), pygame.Rect(1165, 425, 150, 18),
            pygame.Rect(1400, 475, 130, 18), pygame.Rect(1770, 425, 150, 18),
            pygame.Rect(1980, 475, 130, 18),
        ]
        self.make_options()
        self.screen_name = "platformer"

    def update_platformer(self):
        keys = pygame.key.get_pressed()
        speed = 5.2
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: self.player_x -= speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.player_x += speed
        self.player_x = max(0, min(self.player_x, self.world_width - self.player_w))

        old_bottom = self.player_y + self.player_h
        self.player_vy = min(self.player_vy + 0.65, 14)
        self.player_y += self.player_vy
        self.grounded = False
        player_rect = pygame.Rect(int(self.player_x), int(self.player_y), self.player_w, self.player_h)
        for platform in self.platforms:
            overlaps = player_rect.right > platform.left and player_rect.left < platform.right
            new_bottom = self.player_y + self.player_h
            if overlaps and self.player_vy >= 0 and old_bottom <= platform.top and new_bottom >= platform.top:
                self.player_y = platform.top - self.player_h
                self.player_vy = 0
                self.grounded = True
                player_rect.y = int(self.player_y)

        if self.player_y > HEIGHT + 90:
            self.hit_hazard()
            return

        for coin in self.coins_in_level[:]:
            coin_rect = pygame.Rect(coin[0]-10, coin[1]-10, 20, 20)
            if player_rect.colliderect(coin_rect):
                self.coins_in_level.remove(coin)
                self.db.execute("UPDATE players SET coins=coins+1 WHERE email=?", (self.email,))
                self.db.commit()
                self.player = get_player(self.db, self.email)

        for hx in self.hazards:
            hazard_rect = pygame.Rect(hx, 528, 42, 32)
            if player_rect.colliderect(hazard_rect):
                self.hit_hazard()
                return

        self.camera_x = max(0, min(int(self.player_x - WIDTH * 0.34), self.world_width - WIDTH))
        if self.player_x + self.player_w >= self.gate_x:
            self.started = time.perf_counter()
            self.make_options()
            self.screen_name = "question"

    def hit_hazard(self):
        self.health -= 1
        self.player_x, self.player_y, self.player_vy = 90.0, 506.0, 0.0
        self.camera_x = 0
        if self.health <= 0:
            self.health = 3
            self.feedback = "Checkpoint! Take a breath and try the trail again."

    def draw_platformer(self):
        stage = STAGES[self.stage]
        sky_colors = [(147, 212, 230), (246, 211, 145), (160, 197, 236), (250, 212, 123)]
        self.screen.fill(sky_colors[self.stage])
        # Distant scenery moves more slowly than the trail.
        for i in range(7):
            x = (i * 230 - int(self.camera_x * 0.24)) % (WIDTH + 260) - 130
            pygame.draw.ellipse(self.screen, (207, 226, 200), (x, 310 + (i%2)*36, 300, 170))
        for i in range(9):
            x = (i * 180 - int(self.camera_x * 0.5)) % (WIDTH + 220) - 110
            pygame.draw.ellipse(self.screen, stage["color"], (x, 425 + (i%3)*18, 240, 130))

        for platform in self.platforms:
            rect = pygame.Rect(platform.x-self.camera_x, platform.y, platform.width, platform.height)
            if platform.top >= 550:
                pygame.draw.rect(self.screen, (112, 78, 55), rect)
                pygame.draw.rect(self.screen, stage["color"], (rect.x, rect.y, rect.width, 14), border_radius=5)
                for tile_x in range(rect.x+10, rect.right, 46):
                    pygame.draw.line(self.screen, (136, 99, 67), (tile_x, rect.y+35), (tile_x, HEIGHT), 2)
            else:
                pygame.draw.rect(self.screen, (115, 83, 57), rect, border_radius=8)
                pygame.draw.rect(self.screen, stage["color"], (rect.x, rect.y, rect.width, 8), border_radius=4)

        for coin_x, coin_y in self.coins_in_level:
            sx = coin_x-self.camera_x
            if -30 < sx < WIDTH+30:
                pygame.draw.ellipse(self.screen, GOLD, (sx-10, coin_y-14, 20, 28))
                pygame.draw.ellipse(self.screen, (255, 235, 162), (sx-4, coin_y-9, 5, 18))

        for hx in self.hazards:
            sx = hx-self.camera_x
            if -60 < sx < WIDTH+60:
                pygame.draw.polygon(self.screen, CORAL, [(sx,560),(sx+21,524),(sx+42,560)])
                pygame.draw.polygon(self.screen, (255,188,145), [(sx+15,550),(sx+21,536),(sx+27,550)])

        gate_screen_x = self.gate_x-self.camera_x
        pygame.draw.rect(self.screen, (82, 58, 95), (gate_screen_x, 430, 52, 130), border_radius=14)
        pygame.draw.rect(self.screen, GOLD, (gate_screen_x+11, 445, 30, 115), border_radius=12)
        pygame.draw.circle(self.screen, INK, (gate_screen_x+26, 475), 7)

        sx, sy = int(self.player_x-self.camera_x), int(self.player_y)
        # Original little trail explorer: scarf, tunic, boots, and a round backpack.
        pygame.draw.ellipse(self.screen, (38,57,75), (sx-4, sy+self.player_h-3, 48, 12))
        pygame.draw.rect(self.screen, (31, 126, 132), (sx+5, sy+20, 29, 29), border_radius=9)
        pygame.draw.rect(self.screen, (244, 115, 87), (sx-2, sy+23, 13, 8), border_radius=4)
        pygame.draw.circle(self.screen, (196, 124, 82), (sx+20, sy+13), 14)
        pygame.draw.arc(self.screen, (57, 43, 39), (sx+7, sy+1, 28, 22), 3.14, 6.2, 5)
        pygame.draw.rect(self.screen, (71, 62, 97), (sx+3, sy+46, 14, 8), border_radius=4)
        pygame.draw.rect(self.screen, (71, 62, 97), (sx+23, sy+46, 14, 8), border_radius=4)
        pygame.draw.circle(self.screen, INK, (sx+24, sy+12), 2)

        self.panel((18, 14, WIDTH-36, 78), (24, 45, 66, 235), 15)
        self.text(f"{stage['name']}  •  Trail {self.level+1}/5", 38, 27, INK, self.title)
        self.text(f"Coins {self.player[4]}   ✦ {self.player[3]} XP   ♥ {max(self.health,0)}", 40, 63, GOLD, self.small)
        self.text("← → / A D move     SPACE / ↑ jump     reach the golden gate", 555, 45, INK, self.small)
        if self.feedback:
            self.text(self.feedback, WIDTH//2, 640, CORAL, self.font, True)

    def make_options(self):
        answer = question_for(self.stage, self.level)[1]
        vals = {answer}
        while len(vals) < 4:
            vals.add(max(0, answer + random.choice([-8, -5, -3, -2, -1, 1, 2, 3, 5, 8])))
        self.option_values = list(vals)
        random.shuffle(self.option_values)

    def draw_question(self):
        self.screen.fill(BG)
        s = STAGES[self.stage]
        self.draw_header(f"{s['name']}  /  Trail {self.level+1} of 5")
        self.panel((105, 132, 830, 480))
        self.text(f"TRAIL {self.level+1}   •   {s['topic']}", WIDTH//2, 183, s["color"], self.title, True)
        expression = question_for(self.stage, self.level)[0]
        self.text(expression, WIDTH//2, 265, INK, self.big, True)
        self.text("Choose an answer. Take your time — you can try again!", WIDTH//2, 314, MUTED, self.font, True)
        for i, value in enumerate(self.option_values):
            rect = pygame.Rect(270+(i%2)*260, 365+(i//2)*76, 230, 58)
            self.button(f"{i+1}     {value}", rect, (57, 87, 122), INK)
        self.text("Press 1, 2, 3 or 4 to answer", WIDTH//2, 535, MUTED, self.small, True)
        self.button("HINT", (240, 565, 160, 42), GOLD, BG)
        self.button("BACK TO TRAILS", (640, 565, 200, 42), BLUE, BG)
        if self.feedback:
            self.text(self.feedback, WIDTH//2, 625, self.feedback_color, self.small, True)

    def record(self, answer):
        question, expected, _ = question_for(self.stage, self.level)
        self.attempts += 1
        correct = int(str(answer).strip().lower() == str(expected).lower())
        elapsed = int((time.perf_counter() - self.started) * 1000)
        self.db.execute("INSERT INTO answers(email,stage,level,topic,question,expected_answer,submitted_answer,correct,response_ms,attempt_number,hint_used) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (self.email, self.stage+1, self.level+1, STAGES[self.stage]["topic"], question, str(expected), str(answer), correct, elapsed, self.attempts, int(self.hint_used)))
        if correct:
            if (self.stage, self.level) not in self.done:
                bonus = max(5, 20 - self.attempts*3) + (5 if not self.hint_used else 0)
                self.done.add((self.stage, self.level))
                unlocked = self.player[2]
                new_unlocked = min(3, self.stage + 1) if self.level == 4 else unlocked
                self.db.execute("UPDATE players SET xp=xp+?, coins=coins+?, unlocked_stage=? WHERE email=?", (bonus, 5, max(unlocked, new_unlocked), self.email))
                save_completed(self.db, self.email, self.done)
            self.db.commit()
            self.player = get_player(self.db, self.email)
            self.feedback = "Brilliant! The path is open. ✨"
            self.feedback_color = MINT
            self.screen_name = "success"
        else:
            self.db.commit()
            self.feedback = "Nearly! Try once more. Use HINT if you need a clue."
            self.feedback_color = GOLD
            self.started = time.perf_counter()

    def draw_success(self):
        self.screen.fill(BG)
        self.draw_header("A trail cleared!")
        self.panel((180, 150, 680, 430))
        self.text("GREAT WORK!", WIDTH//2, 220, GOLD, self.big, True)
        self.text(f"Trail {self.level+1} is complete", WIDTH//2, 288, INK, self.title, True)
        self.text("+5 coins    •    XP added    •    Keep your crystal glowing!", WIDTH//2, 342, MINT, self.font, True)
        next_level = self.level + 1
        if next_level < 5:
            self.button("NEXT TRAIL   →", (370, 410, 300, 58), GOLD, BG)
        else:
            self.text(f"All five trails of {STAGES[self.stage]['name']} are complete!", WIDTH//2, 415, GOLD, self.font, True)
            self.text("You earned the stage crystal!", WIDTH//2, 451, MINT, self.font, True)
            if self.stage < 3:
                self.button("EXPLORE NEXT STAGE   →", (340, 500, 360, 58), GOLD, BG)
            else:
                self.button("MEET THE NUMBER MASTER   →", (320, 500, 400, 58), GOLD, BG)
        self.button("TRAIL MAP", (410, 590, 220, 46), BLUE, BG)

    def draw_progress(self):
        self.screen.fill((22,37,62))
        self.draw_header("Your learning dashboard • see what is getting easier!")
        rows=self.db.execute("SELECT topic,COUNT(*),SUM(correct),AVG(response_ms),MIN(CASE WHEN correct=1 THEN response_ms END) FROM answers WHERE email=? AND stage=0 GROUP BY topic ORDER BY topic",(self.email,)).fetchall()
        overall=self.db.execute("SELECT COUNT(*),COALESCE(SUM(correct),0),COALESCE(AVG(response_ms),0),MIN(CASE WHEN correct=1 THEN response_ms END) FROM answers WHERE email=?",(self.email,)).fetchone()
        math=self.db.execute("SELECT COUNT(*),COALESCE(SUM(correct),0),COALESCE(AVG(response_ms),0) FROM answers WHERE email=? AND (topic LIKE 'Maths:%' OR topic LIKE 'Endless:%' OR stage BETWEEN 1 AND 4)",(self.email,)).fetchone()
        science=self.db.execute("SELECT COUNT(*),COALESCE(SUM(correct),0),COALESCE(AVG(response_ms),0) FROM answers WHERE email=? AND stage=0 AND topic LIKE 'Science:%'",(self.email,)).fetchone()
        attempts,correct,avg,fast=overall; accuracy=100*correct/attempts if attempts else 0
        stat_cards=[("Questions tried",str(attempts),BLUE),("Right / wrong",f"{correct} / {attempts-correct}  •  {accuracy:.0f}%",MINT),("Average time",f"{avg/1000:.1f} sec",GOLD),("Fastest correct",f"{fast/1000:.1f} sec" if fast else "—",(239,160,206))]
        for i,(label,value,col) in enumerate(stat_cards):
            x=30+i*247; self.panel((x,95,232,78),(39,59,91),14); pygame.draw.rect(self.screen,col,(x,95,7,78),border_radius=3)
            self.text(label,x+20,108,MUTED,self.small); self.text(value,x+20,137,INK,self.font)
        self.text("MATHS SKILLS",35,190,MINT,self.small); self.text("SCIENCE EXPLORING",555,190,(144,206,255),self.small)
        ops=[("Addition","Maths: Addition"),("Subtraction","Maths: Subtraction"),("Multiplication","Maths: Multiplication"),("Division","Maths: Division")]
        for i,(label,topic) in enumerate(ops):
            r=next((z for z in rows if z[0] in (topic,"Endless: "+label)),None); n=r[1] if r else 0; pct=(100*r[2]/n) if n else 0
            x=30+i*250; self.text(label,x,218,INK,self.small); pygame.draw.rect(self.screen,(57,77,103),(x,244,220,15),border_radius=7)
            if n: pygame.draw.rect(self.screen,MINT,(x,244,int(220*pct/100),15),border_radius=7)
            self.text(f"{r[2] if r else 0}/{n} right  •  {pct:.0f}%",x,265,MUTED,self.small)
        for i,(label,result,col) in enumerate((("Maths",math,MINT),("Science",science,(144,206,255)))):
            x=555+i*240; n,ok,ms=result; pct=100*ok/n if n else 0
            self.panel((x,212,218,74),(39,59,91),13); self.text(f"{label}: {ok}/{n} right",x+14,223,col,self.small)
            pygame.draw.rect(self.screen,(57,77,103),(x+14,251,188,10),border_radius=5)
            if n: pygame.draw.rect(self.screen,col,(x+14,251,int(188*pct/100),10),border_radius=5)
            self.text(f"{pct:.0f}%  •  avg {ms/1000:.1f}s",x+14,264,MUTED,self.small)
        topic_rows=[r for r in rows if r[1]>=2]
        topic_rows.sort(key=lambda r:r[2]/r[1],reverse=True)
        strong=topic_rows[0] if topic_rows else None; improve=topic_rows[-1] if topic_rows else None
        self.panel((30,300,980,67),(40,67,80),14)
        if strong:
            self.text(f"🌟 Strongest: {strong[0].replace('Maths: ','').replace('Science: ','')}  ({100*strong[2]/strong[1]:.0f}% right)",50,312,MINT,self.small)
        else: self.text("🌟 Your strongest topic will appear after a few answers.",50,312,MINT,self.small)
        if improve and (not strong or improve[0]!=strong[0]):
            self.text(f"📘 Keep practising: {improve[0].replace('Maths: ','').replace('Science: ','')}  ({100*improve[2]/improve[1]:.0f}% so far)",50,339,GOLD,self.small)
        else: self.text("📘 Every try helps your skills grow. Try another topic!",50,339,GOLD,self.small)
        self.panel((30,383,620,207),(36,53,82),14); self.text("YOUR PRACTICE OVER TIME",50,397,INK,self.small)
        sessions=self.db.execute("SELECT started_at,score,answers,correct FROM game_sessions WHERE email=? AND ended_at IS NOT NULL ORDER BY id DESC LIMIT 8",(self.email,)).fetchall()[::-1]
        if sessions:
            base_y=555; max_h=112; bw=46; gap=22
            pygame.draw.line(self.screen,(100,127,157),(58,base_y),(625,base_y),2)
            for i,row in enumerate(sessions):
                pct=100*row[3]/row[2] if row[2] else 0; bh=max(4,int(max_h*pct/100)); x=70+i*(bw+gap)
                pygame.draw.rect(self.screen,(74,116,176),(x,base_y-max_h,bw,max_h),border_radius=7)
                pygame.draw.rect(self.screen,MINT if pct>=70 else GOLD,(x,base_y-bh,bw,bh),border_radius=7)
                self.text(f"{pct:.0f}%",x+bw//2,base_y-bh-17,INK,self.small,True); self.text(str(i+1),x+bw//2,base_y+13,MUTED,self.small,True)
            self.text("session →",555,566,MUTED,self.small)
        else: self.text("Finish an adventure and your progress chart will appear here.",340,482,MUTED,self.small,True)
        st=self.extra["stats"]; current=(self.rs.streak if self.rs else st.get("current_streak",0))
        self.panel((672,383,338,207),(39,59,91),14); self.text("ADVENTURE WINS",692,397,GOLD,self.small)
        self.text(f"Coins collected   {st['coins_total']}",692,429,INK,self.small)
        self.text(f"Highest score   {st['high_score']}",692,457,INK,self.small)
        self.text(f"Current streak   {current}",692,485,INK,self.small)
        self.text(f"Best streak   {st['best_streak']}",692,513,INK,self.small)
        self.text(f"Classic crystals: {sum((i,l) in self.done for i in range(4) for l in range(5))}/20",692,547,MUTED,self.small)
        self.button("EXPORT ANSWERS CSV",(246,625,250,46),GOLD,BG)
        self.button("BACK TO MAP",(544,625,220,46),BLUE,BG)

    def draw_how(self):
        self.screen.fill(BG)
        self.draw_header("A friendly guide")
        self.panel((115, 125, 810, 480))
        lines = ["HOW TO PLAY", "1. Mario runs by himself. Press SPACE or UP to jump (hold for a higher jump).", "2. LEFT slows Mario down and RIGHT speeds him up. Jump over gaps, pipes and spikes.", "3. Collect coins and hit the ? blocks from below. Pink blocks hold a bonus question.", "4. Goombas, Koopas, Piranha Plants and bosses ask a maths or science question: choose 1-4.", "5. Each wrong Endless answer costs one heart. Lose all 3 hearts and see your results.", "6. H gives a hint. An 8-answer streak or a boss win can restore one heart.", "7. Shop for a Heart Mushroom. Z shield, X magnet, C double coins, V mushroom.", "8. P pauses, F11 toggles fullscreen. Progress and learning data save on this computer.", "", "Settings choose Maths Only, Science Only or Mixed Mode and question difficulty.", "Classic trails are still here from the main menu. Esc returns to the map."]
        for i,line in enumerate(lines): self.text(line, 165, 165+i*34, GOLD if i==0 else INK, self.title if i==0 else self.font)
        self.button("BACK", (425, 565, 190, 48), BLUE, BG)

    def hint(self):
        tip = question_for(self.stage, self.level)[2]
        self.hint_used = True
        self.feedback, self.feedback_color = "Hint: " + tip, GOLD

    # ==================================================================
    # ENDLESS MUSHROOM KINGDOM ADVENTURE
    # ==================================================================
    # ---------------------------------------------------------- assets
    def init_endless_assets(self):
        self.extra = default_extra()
        self.pending_coins, self.pending_xp = 0, 0
        self.rs, self.battle, self.snapshot = None, None, None
        self.muted = False
        self.gfx = {"quality": "High", "fullscreen": False, "animations": True, "particles": True,
                    "shadows": True, "background": True, "shake": True, "music": True, "effects": True,
                    "resolution": "Auto"}
        self.settings_rects = {}
        self.world_particles = []
        self.screen_shake = 0.0
        self.visual_time = 0.0
        self.toasts = []
        self.shop_return, self.shop_msg = "home", ""
        self.home_rects, self.pause_rects, self.hud_rects = {}, {}, {}
        self.battle_rects, self.shop_rects, self.ach_back = {}, [], pygame.Rect(0, 0, 0, 0)
        self.scaled_cache = {}
        self.shade_cache = {}
        self.backdrop_cache = {}
        self.backdrop_frame = 0
        self.sfx = {}
        self.music_channel = None
        self.run_session_id = None
        self.end_summary = None
        self.build_sprites()
        self.build_sounds()

    def set_fullscreen(self, enabled=None):
        self.fullscreen = not self.fullscreen if enabled is None else bool(enabled)
        self.gfx["fullscreen"] = self.fullscreen
        self.apply_display_mode()

    def apply_display_mode(self):
        """Use a supported laptop mode while keeping the logical game canvas crisp."""
        mode = self.gfx.get("resolution", "Auto")
        desktop = pygame.display.Info()
        requested = None if mode == "Auto" else tuple(map(int, mode.split("×")))
        if requested and desktop.current_w and desktop.current_h:
            if requested[0] > desktop.current_w or requested[1] > desktop.current_h:
                requested = None
        if self.fullscreen:
            size = requested or (0, 0)
            try:
                self.window = pygame.display.set_mode(size, pygame.FULLSCREEN)
            except pygame.error:
                self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            size = requested or (WIDTH, HEIGHT)
            self.window = pygame.display.set_mode(size, pygame.RESIZABLE)

    def logical_mouse(self, pos):
        ww, wh = self.window.get_size()
        scale = min(ww / WIDTH, wh / HEIGHT)
        shown_w, shown_h = WIDTH * scale, HEIGHT * scale
        ox, oy = (ww - shown_w) / 2, (wh - shown_h) / 2
        return (int((pos[0] - ox) / scale), int((pos[1] - oy) / scale))

    def present(self):
        ww, wh = self.window.get_size()
        scale = min(ww / WIDTH, wh / HEIGHT)
        size = (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
        # Continue the scene into the aspect-ratio margins so laptop screens never show dead bars.
        # The backdrop is intentionally soft/dim and refreshes at 10 fps; game canvas stays live.
        self.backdrop_frame = (self.backdrop_frame + 1) % 6
        backdrop = self.backdrop_cache.get((ww, wh))
        if backdrop is None or self.backdrop_frame == 0:
            backdrop = pygame.transform.scale(self.screen, (ww, wh))
            self.backdrop_cache[(ww, wh)] = backdrop
        self.window.blit(backdrop, (0, 0))
        shade = self.shade_cache.get((ww, wh))
        if shade is None:
            shade = pygame.Surface((ww, wh), pygame.SRCALPHA)
            shade.fill((8, 18, 36, 96))
            self.shade_cache[(ww, wh)] = shade
        self.window.blit(shade, (0, 0))
        frame = pygame.transform.smoothscale(self.screen, size)
        self.window.blit(frame, ((ww - size[0]) // 2, (wh - size[1]) // 2))
        pygame.display.flip()

    def surf(self, w, h):
        return pygame.Surface((w, h), pygame.SRCALPHA)

    def build_sprites(self):
        sp = {}
        sky = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = y / HEIGHT
            sky.fill(tuple(int(SKY_TOP[i] + (SKY_BOTTOM[i] - SKY_TOP[i]) * t) for i in range(3)), (0, y, WIDTH, 1))
        sp["sky"] = sky.convert()
        biome_skies = []
        for sky_top, sky_bottom in (((88,152,252),(176,220,255)), ((238,137,72),(255,218,128)),
                                   ((96,151,210),(222,241,255)), ((27,42,86),(84,94,150))):
            image = pygame.Surface((WIDTH, HEIGHT))
            for sy in range(HEIGHT):
                t = sy / HEIGHT
                image.fill(tuple(int(sky_top[c] + (sky_bottom[c]-sky_top[c])*t) for c in range(3)), (0,sy,WIDTH,1))
            biome_skies.append(image.convert())
        sp["biome_sky"] = biome_skies
        biome_skies = []
        for sky_top, sky_bottom in (((88,152,252),(176,220,255)), ((238,137,72),(255,218,128)),
                                   ((96,151,210),(222,241,255)), ((27,42,86),(84,94,150))):
            image = pygame.Surface((WIDTH, HEIGHT))
            for sy in range(HEIGHT):
                t = sy / HEIGHT
                image.fill(tuple(int(sky_top[c] + (sky_bottom[c]-sky_top[c])*t) for c in range(3)), (0,sy,WIDTH,1))
            biome_skies.append(image.convert())
        sp["biome_sky"] = biome_skies
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((8, 14, 30, 150))
        sp["dim"] = dim
        bar = self.surf(WIDTH - 36, 58)
        pygame.draw.rect(bar, (20, 36, 70, 205), (0, 0, WIDTH - 36, 58), border_radius=14)
        sp["hudbar"] = bar

        clouds = []
        for w, h in ((150, 64), (110, 50), (190, 78)):
            c = self.surf(w, h)
            pygame.draw.ellipse(c, (255, 255, 255), (0, h // 3, w, h * 2 // 3))
            pygame.draw.ellipse(c, (255, 255, 255), (w // 6, 0, w // 2, h * 2 // 3))
            pygame.draw.ellipse(c, (255, 255, 255), (w // 2 - 6, h // 6, w // 3, h // 2))
            pygame.draw.ellipse(c, (222, 236, 250), (w // 8, h * 3 // 4, w * 3 // 4, h // 5))
            clouds.append(c)
        sp["clouds"] = clouds

        hills = []
        for w, h, shade in ((300, 250, (88, 196, 76)), (220, 200, (70, 172, 70))):
            s = self.surf(w, h)
            pygame.draw.ellipse(s, shade, (0, 0, w, 220 if h == 250 else 180))
            pygame.draw.rect(s, shade, (w // 10, 110 if h == 250 else 90, w * 8 // 10, h))
            pygame.draw.ellipse(s, (60, 150, 60), (w // 3 + 6, 34, 12, 30))
            pygame.draw.ellipse(s, (60, 150, 60), (w // 3 + 34, 34, 12, 30))
            hills.append(s)
        sp["hills"] = hills

        # Pixel-style scenery tiles and skyline silhouettes, drawn once for reuse.
        mountains = []
        for w, h, color, snow in ((280, 220, (95, 151, 205), (231, 244, 255)),
                                  (360, 270, (106, 175, 220), (245, 250, 255)),
                                  (230, 190, (120, 164, 210), (226, 241, 255))):
            m = self.surf(w, h)
            pygame.draw.polygon(m, (61, 105, 164), [(0,h),(w//2,0),(w,h)])
            pygame.draw.polygon(m, color, [(8,h),(w//2,14),(w-8,h)])
            pygame.draw.polygon(m, snow, [(w//2,14),(w//2-24,58),(w//2,48),(w//2+14,68),(w//2+34,55)])
            pygame.draw.polygon(m, (80, 139, 184), [(w//2-20,85),(w//2+15,104),(w//2+3,95),(w//2+32,130),(w//2+5,120)])
            mountains.append(m)
        sp["mountains"] = mountains
        biome_hills = []
        hill_palettes = [((57,164,76),(103,205,94),(183,234,132)),
                         ((202,132,62),(231,171,91),(252,212,132)),
                         ((113,172,211),(164,207,232),(242,250,255)),
                         ((36,54,88),(58,78,116),(104,126,159))]
        for base_col, shade_col, highlight_col in hill_palettes:
            group=[]
            for offset in (0,66):
                hill=self.surf(390,190)
                pygame.draw.ellipse(hill,base_col,(-35+offset,22,430,210))
                pygame.draw.ellipse(hill,shade_col,(28+offset,72,265,140))
                pygame.draw.ellipse(hill,base_col,(78+offset,101,185,105))
                for gx in range(40+offset,360+offset,26):
                    pygame.draw.rect(hill,highlight_col,(gx%390,116+(gx%3)*8,7,3))
                group.append(hill)
            biome_hills.append(group)
        sp["biome_hills"] = biome_hills
        castle = self.surf(185, 205)
        stone, shade = (227, 214, 182), (157, 128, 111)
        pygame.draw.rect(castle, shade, (23,72,140,133))
        pygame.draw.rect(castle, stone, (29,67,128,138))
        pygame.draw.rect(castle, shade, (12,36,39,169)); pygame.draw.rect(castle, stone, (15,33,32,172))
        pygame.draw.rect(castle, shade, (130,26,42,177)); pygame.draw.rect(castle, stone, (134,23,34,180))
        pygame.draw.polygon(castle,(190,51,52),[(8,36),(31,8),(54,36)])
        pygame.draw.polygon(castle,(190,51,52),[(125,26),(151,0),(178,26)])
        pygame.draw.rect(castle,(83,127,180),(37,99,24,31)); pygame.draw.rect(castle,(83,127,180),(117,99,24,31))
        pygame.draw.rect(castle,(83,127,180),(73,126,31,39)); pygame.draw.arc(castle,shade,(73,126,31,39),0,math.pi,4)
        pygame.draw.rect(castle,(115,76,57),(76,166,26,39)); sp["castle"] = castle

        tree = self.surf(92, 126)
        pygame.draw.rect(tree,(113,71,39),(40,62,18,64))
        for rect,col in [((8,36,76,74),(34,139,71)),((17,16,62,66),(50,171,78)),((29,0,43,53),(82,199,91))]:
            pygame.draw.ellipse(tree,col,rect)
        for x,y in ((30,28),(53,17),(22,52),(62,47)):
            pygame.draw.rect(tree,(150,229,125),(x,y,7,5))
        sp["tree"] = tree
        for key, palette in (("tree_desert",((182,129,68),(218,163,84),(242,196,111))),
                             ("tree_snow",((151,201,225),(174,218,238),(224,242,251))),
                             ("tree_night",((39,66,91),(58,89,116),(80,112,137)))):
            variant=tree.copy()
            pygame.draw.ellipse(variant,palette[0],(8,36,76,74))
            pygame.draw.ellipse(variant,palette[1],(17,16,62,66))
            pygame.draw.ellipse(variant,palette[2],(29,0,43,53))
            sp[key]=variant
        flower = self.surf(20,25)
        pygame.draw.rect(flower,(50,148,63),(9,13,3,12))
        for x,y in ((5,8),(10,4),(15,8),(10,11)):
            pygame.draw.rect(flower,(255,230,98),(x,y,5,5))
        pygame.draw.rect(flower,(255,255,220),(9,8,5,5)); sp["flower"] = flower
        heart_mushroom=self.surf(32,30)
        pygame.draw.rect(heart_mushroom,(235,226,194),(10,14,13,14))
        pygame.draw.rect(heart_mushroom,(196,174,132),(10,25,13,3))
        pygame.draw.ellipse(heart_mushroom,(112,35,49),(0,0,32,22))
        pygame.draw.ellipse(heart_mushroom,(231,55,73),(2,1,28,18))
        for cx,cy,r in ((8,8,4),(22,6,4),(16,14,3)):
            pygame.draw.circle(heart_mushroom,(255,246,222),(cx,cy),r)
        pygame.draw.rect(heart_mushroom,(255,255,244),(13,18,6,7))
        sp["heart_mushroom"]=heart_mushroom

        bush = self.surf(84, 36)
        for bx, bw in ((0, 40), (22, 44), (46, 38)):
            pygame.draw.ellipse(bush, (36, 150, 52), (bx, 6, bw, 32))
        pygame.draw.ellipse(bush, (84, 200, 84), (10, 8, 30, 14))
        pygame.draw.ellipse(bush, (84, 200, 84), (42, 8, 26, 12))
        sp["bush"] = bush

        grass = self.surf(TILE, TILE)
        grass.fill((196, 98, 40))
        pygame.draw.rect(grass, (86, 190, 60), (0, 0, TILE, 9))
        pygame.draw.rect(grass, (50, 140, 40), (0, 9, TILE, 3))
        pygame.draw.line(grass, (140, 64, 22), (0, TILE - 1), (TILE, TILE - 1), 2)
        pygame.draw.line(grass, (140, 64, 22), (TILE - 1, 12), (TILE - 1, TILE), 2)
        dirt = self.surf(TILE, TILE)
        dirt.fill((196, 98, 40))
        pygame.draw.line(dirt, (140, 64, 22), (0, TILE - 1), (TILE, TILE - 1), 2)
        pygame.draw.line(dirt, (140, 64, 22), (TILE - 1, 0), (TILE - 1, TILE), 2)
        pygame.draw.line(dirt, (226, 130, 60), (3, 3), (16, 3), 2)
        sp["grass"], sp["dirt"] = grass, dirt

        brick = self.surf(TILE, TILE)
        brick.fill((200, 92, 36))
        for ly in (0, 13, 26, 39):
            pygame.draw.line(brick, (110, 44, 14), (0, ly), (TILE, ly), 2)
        for ly, offs in ((0, (20,)), (13, (6, 32)), (26, (20,))):
            for ox in offs:
                pygame.draw.line(brick, (110, 44, 14), (ox, ly), (ox, ly + 13), 2)
        sp["brick"] = brick

        def block(base, dark, mark):
            b = self.surf(TILE, TILE)
            pygame.draw.rect(b, dark, (0, 0, TILE, TILE), border_radius=5)
            pygame.draw.rect(b, base, (3, 3, TILE - 6, TILE - 6), border_radius=4)
            for cx, cy in ((6, 6), (TILE - 7, 6), (6, TILE - 7), (TILE - 7, TILE - 7)):
                pygame.draw.circle(b, dark, (cx, cy), 2)
            mark(b)
            return b

        def mark_q(b):
            q = self.big.render("?", True, (255, 255, 255))
            sh = self.big.render("?", True, (150, 90, 10))
            qr = q.get_rect(center=(TILE // 2, TILE // 2 + 1))
            b.blit(sh, (qr.x + 2, qr.y + 2))
            b.blit(q, qr)

        def mark_math(b):
            pygame.draw.line(b, (255, 255, 255), (11, 12), (11, 22), 4)
            pygame.draw.line(b, (255, 255, 255), (6, 17), (16, 17), 4)
            pygame.draw.line(b, (255, 255, 255), (24, 12), (33, 22), 4)
            pygame.draw.line(b, (255, 255, 255), (33, 12), (24, 22), 4)
            pygame.draw.line(b, (255, 255, 255), (10, 30), (30, 30), 3)

        sp["q"] = block((252, 188, 38), (150, 90, 12), mark_q)
        sp["qmath"] = block((236, 110, 170), (140, 40, 96), mark_math)
        sp["used"] = block((156, 120, 84), (96, 66, 40), lambda b: None)

        coins = []
        for w in (18, 12, 6, 12):
            c = self.surf(20, 28)
            x = (20 - w) // 2
            pygame.draw.ellipse(c, (230, 150, 20), (x, 0, w, 28))
            pygame.draw.ellipse(c, (255, 210, 60), (x + 1, 1, max(2, w - 2), 26))
            if w > 8:
                pygame.draw.ellipse(c, (255, 244, 170), (x + w // 3, 6, max(2, w // 4), 16))
            coins.append(c)
        sp["coins"] = coins

        en = {}
        for frame in (0, 1):
            f = 3 if frame else 0
            g = self.surf(38, 34)
            pygame.draw.ellipse(g, (60, 36, 20), (2 + f, 26, 16, 8))
            pygame.draw.ellipse(g, (60, 36, 20), (20 - f, 26, 16, 8))
            pygame.draw.ellipse(g, (160, 84, 36), (0, 0, 38, 24))
            pygame.draw.ellipse(g, (240, 205, 160), (7, 13, 24, 16))
            for ex in (13, 25):
                pygame.draw.circle(g, (255, 255, 255), (ex, 16), 4)
                pygame.draw.circle(g, (20, 10, 10), (ex + (1 if ex < 19 else -1), 17), 2)
            pygame.draw.line(g, (40, 20, 10), (8, 8), (16, 13), 3)
            pygame.draw.line(g, (40, 20, 10), (30, 8), (22, 13), 3)
            en[("goomba", frame, 0)] = en[("goomba", frame, 1)] = g

            k = self.surf(38, 50)
            pygame.draw.ellipse(k, (240, 150, 40), (6 + f, 43, 14, 7))
            pygame.draw.ellipse(k, (240, 150, 40), (20 - f, 43, 14, 7))
            pygame.draw.ellipse(k, (46, 176, 64), (4, 16, 32, 30))
            pygame.draw.ellipse(k, (120, 220, 120), (10, 22, 20, 18))
            pygame.draw.line(k, (30, 120, 44), (20, 22), (20, 40), 2)
            pygame.draw.line(k, (30, 120, 44), (10, 31), (30, 31), 2)
            pygame.draw.circle(k, (250, 222, 110), (11, 12), 10)
            pygame.draw.ellipse(k, (240, 150, 40), (0, 12, 10, 7))
            pygame.draw.circle(k, (255, 255, 255), (13, 9), 3)
            pygame.draw.circle(k, (20, 10, 10), (12, 10), 1)
            en[("koopa", frame, 0)] = k
            en[("koopa", frame, 1)] = pygame.transform.flip(k, True, False)

            p = self.surf(46, 52)
            pygame.draw.rect(p, (40, 170, 60), (19, 28, 8, 24))
            pygame.draw.ellipse(p, (40, 170, 60), (2, 40, 22, 10))
            pygame.draw.ellipse(p, (40, 170, 60), (22, 40, 22, 10))
            pygame.draw.ellipse(p, (222, 36, 40), (2, 0, 42, 36))
            for cx, cy, r in ((12, 10, 5), (34, 10, 5), (23, 5, 4)):
                pygame.draw.circle(p, (255, 255, 255), (cx, cy), r)
            if frame:
                pygame.draw.polygon(p, (255, 255, 255), [(8, 18), (38, 18), (23, 36)])
                pygame.draw.polygon(p, (140, 20, 30), [(12, 20), (34, 20), (23, 32)])
            else:
                pygame.draw.line(p, (110, 14, 24), (6, 22), (40, 22), 4)
                pygame.draw.line(p, (255, 255, 255), (8, 25), (38, 25), 3)
            en[("piranha", frame, 0)] = en[("piranha", frame, 1)] = p

            b = self.surf(120, 110)
            pygame.draw.ellipse(b, (240, 150, 40), (26 + f, 96, 30, 14))
            pygame.draw.ellipse(b, (240, 150, 40), (66 - f, 96, 30, 14))
            pygame.draw.ellipse(b, (30, 140, 50), (30, 34, 88, 70))
            pygame.draw.ellipse(b, (92, 200, 100), (42, 46, 60, 40))
            for i in range(5):
                sx = 44 + i * 16
                pygame.draw.polygon(b, (236, 236, 222), [(sx, 44), (sx + 14, 44), (sx + 7, 22)])
            pygame.draw.circle(b, (250, 200, 60), (30, 46), 26)
            pygame.draw.ellipse(b, (250, 178, 70), (2, 46, 30, 22))
            pygame.draw.polygon(b, (210, 50, 30), [(14, 26), (24, 6), (34, 24)])
            pygame.draw.polygon(b, (210, 50, 30), [(30, 22), (42, 8), (48, 30)])
            pygame.draw.circle(b, (255, 255, 255), (24, 40), 6)
            pygame.draw.circle(b, (200, 20, 20), (23, 41), 3)
            pygame.draw.line(b, (60, 20, 10), (14, 32), (30, 38), 4)
            for tx in (8, 16, 24):
                pygame.draw.polygon(b, (255, 255, 255), [(tx, 62), (tx + 6, 62), (tx + 3, 70)])
            pygame.draw.polygon(b, (255, 214, 60), [(14, 22), (14, 12), (20, 18), (26, 8), (32, 18), (38, 12), (38, 22)])
            en[("boss", frame, 0)] = b
            en[("boss", frame, 1)] = pygame.transform.flip(b, True, False)
        for kind in ("goomba", "koopa", "piranha", "boss"):
            en[(kind, "dead")] = pygame.transform.flip(en[(kind, 0, 0)], False, True)
        sp["en"] = en
        self.sprites = sp

    def build_sounds(self):
        self.sfx = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            init = pygame.mixer.get_init()
            if not init or init[1] != -16:
                return
            rate, _, channels = init

            def tone(notes, ms, vol=0.2):
                total = int(rate * ms / 1000)
                per = max(1, total // len(notes))
                buf = array("h")
                for freq in notes:
                    for i in range(per):
                        v = 1 if ((i * freq / rate) % 1.0) < 0.5 else -1
                        sample = int(v * vol * 32767 * (1 - i / per))
                        for _ in range(channels):
                            buf.append(sample)
                return pygame.mixer.Sound(buffer=buf.tobytes())

            self.sfx = {
                "jump": tone([330, 520], 120), "coin": tone([988, 1319], 100), "win": tone([523, 659, 784, 1047], 380),
                "wrong": tone([220, 165], 220), "hit": tone([196, 147, 110], 260), "buy": tone([659, 880], 180),
                "alert": tone([440, 330, 440], 240), "ach": tone([784, 988, 1319], 300),
            }
            notes = [523, 659, 784, 659, 587, 698, 880, 698, 523, 659, 784, 1047, 880, 784, 659, 587]
            segment = max(1, int(rate * .16))
            music = array("h")
            for freq in notes:
                for i in range(segment):
                    env = min(1.0, i / 160) * max(0.0, 1 - i / segment)
                    sample = int(math.sin(2 * math.pi * freq * i / rate) * 2300 * env)
                    for _ in range(channels): music.append(sample)
            self.music = pygame.mixer.Sound(buffer=music.tobytes())
            self.music.set_volume(.28)
            if self.gfx.get("music", True): self.music_channel = self.music.play(loops=-1)
        except Exception:
            self.sfx = {}

    def play(self, name):
        if self.muted or not self.gfx.get("effects", True):
            return
        snd = self.sfx.get(name)
        if snd:
            try:
                snd.play()
            except Exception:
                pass

    # ------------------------------------------------- save / rewards
    def toast(self, message, color=MINT, seconds=3.5):
        self.toasts.append([message, color, seconds])
        del self.toasts[:-4]

    def add_coins(self, n):
        rs = self.rs
        if rs and rs.double_t > 0:
            n *= 2
        self.pending_coins += n
        if rs:
            rs.run_coins += n
        self.extra["stats"]["coins_total"] += n
        return n

    def sync_run_stats(self):
        rs, st = self.rs, self.extra["stats"]
        if rs:
            dist = int((rs.max_px - 90) / 60)
            st["best_distance"] = max(st["best_distance"], dist)
            st["high_score"] = max(st["high_score"], dist + rs.score)
        self.check_achievements()

    def flush_pending(self):
        if not self.player:
            return
        self.db.execute("UPDATE players SET coins=coins+?, xp=xp+? WHERE email=?", (self.pending_coins, self.pending_xp, self.email))
        self.pending_coins, self.pending_xp = 0, 0
        save_extra(self.db, self.email, self.extra)
        self.player = get_player(self.db, self.email)

    def check_achievements(self):
        ex = self.extra
        for aid, name, _desc, reward, pred in ACHIEVEMENTS:
            if aid in ex["achievements"]:
                continue
            try:
                done = pred(ex["stats"])
            except Exception:
                done = False
            if done:
                ex["achievements"].append(aid)
                self.pending_coins += reward
                self.toast(f"Achievement unlocked: {name}!  +{reward} coins", GOLD, 4.5)
                self.play("ach")

    def total_coins(self):
        return (self.player[4] if self.player else 0) + self.pending_coins

    # ---------------------------------------------------- starting a run
    def start_endless(self):
        self.flush_pending()
        self.world_particles.clear()
        self.screen_shake = 0.0
        self.extra["stats"]["runs"] += 1
        learning = self.extra.get("learning", DEFAULT_EXTRA["learning"])
        self.run_session_id = None
        if self.email:
            cur = self.db.execute("INSERT INTO game_sessions(email,mode,difficulty) VALUES (?,?,?)",
                                  (self.email, learning["mode"], learning["difficulty"]))
            self.run_session_id = cur.lastrowid
            self.db.commit()
        rs = SimpleNamespace(
            px=90.0, py=float(GROUND_Y - PH), vy=0.0, grounded=True, coyote=6.0, jump_buf=0.0, jump_cut=False,
            camera=0.0, speed=5.0, base_speed=5.0, phase=0.0, time=0.0,
            ground=[pygame.Rect(-400, GROUND_Y, 1320, HEIGHT - GROUND_Y + 120)], blocks=[], pipes=[], hazards=[],
            enemies=[], coins=[], mushrooms=[], bushes=[], floats=[], gen_x=920.0, last_enemy_x=0.0,
            next_boss_px=90.0 + 450 * 60, bosses_made=0, boss_warn=[], hearts=3, shield=False, magnet_t=0.0,
            double_t=0.0, invuln=0.0, battle_cool=0.0, score=0, run_coins=0, beaten=0,
            streak=self.extra["stats"].get("current_streak",0), max_px=90.0,
            sync_t=0.0, save_t=0.0, hint_t=14.0, answers=0, correct_answers=0,
        )
        self.rs = rs
        self.battle = None
        self.fill_segment(rs.ground[0], 420, 760, safe=True)
        rs.mushrooms.append([710.0, GROUND_Y-28])
        rs.bushes += [150, 330]
        self.gen_world()
        self.screen_name = "endless"

    # ------------------------------------------------- world generation
    def gen_world(self):
        rs = self.rs
        while rs.gen_x < rs.camera + WIDTH * 2.2:
            self.gen_segment()

    def gen_segment(self):
        rs = self.rs
        x0 = int(rs.gen_x)
        if x0 >= rs.next_boss_px:
            self.gen_boss_arena(x0)
            return
        length = TILE * random.randint(14, 23)
        g = pygame.Rect(x0, GROUND_Y, length, HEIGHT - GROUND_Y + 120)
        rs.ground.append(g)
        self.fill_segment(g, x0 + 170, x0 + length - 150)
        if random.random() < .22:
            rs.mushrooms.append([float(x0 + random.randint(220, length-180)), float(GROUND_Y-28)])
        gap = 0
        if random.random() < 0.8:
            gap = random.randint(80, max(90, int(70 + rs.base_speed * 14)))
            if gap >= 100:
                for i in range(4):
                    cx = x0 + length + gap * (i + 1) / 5
                    rs.coins.append([cx, GROUND_Y - 110 - int(40 * math.sin(math.pi * (i + 1) / 5)), 1])
        rs.gen_x = x0 + length + gap

    def gen_boss_arena(self, x0):
        rs = self.rs
        length = TILE * 38
        rs.ground.append(pygame.Rect(x0, GROUND_Y, length, HEIGHT - GROUND_Y + 120))
        self.spawn_enemy("boss", x0 + 1050)
        rs.last_enemy_x = x0 + 1050
        rs.boss_warn.append(x0)
        for i in range(7):
            rs.coins.append([x0 + 260 + i * 40, GROUND_Y - 70 - int(60 * math.sin(math.pi * i / 6)), 1])
        for bx in range(x0 + 60, x0 + length - 100, 330):
            rs.bushes.append(bx)
        rs.bosses_made += 1
        rs.next_boss_px = x0 + length + 60 * (600 + 150 * rs.bosses_made)
        rs.gen_x = x0 + length

    def fill_segment(self, g, fx, end_limit, safe=False):
        rs = self.rs
        dist_m = max(0.0, (g.left - 90) / 60)
        for bx in range(g.left + random.randint(40, 160), g.right - 80, random.randint(260, 420)):
            rs.bushes.append(bx)
        spacing = max(900.0, 1500.0 - dist_m * 0.5)
        while fx < end_limit - 120:
            options = [("coins", 2.0), ("blocks", 3.0), ("mound", 1.2), ("pipe", 2.0)]
            if dist_m > 60 and not safe:
                options.append(("hazard", 1.5))
            if not safe and dist_m > 20 and fx - rs.last_enemy_x > spacing:
                options.append(("enemy", 6.0))
                if dist_m > 80:
                    options.append(("plantpipe", 3.0))
            total = sum(w for _, w in options)
            roll, kind = random.random() * total, options[0][0]
            for name, w in options:
                roll -= w
                if roll <= 0:
                    kind = name
                    break
            nxt = self.place_feature(kind, fx, end_limit)
            fx = max(nxt, fx + 80)

    def place_feature(self, kind, fx, end):
        rs = self.rs
        if kind == "coins":
            n = random.randint(5, 7)
            if fx + n * 36 > end:
                return end
            for i in range(n):
                rs.coins.append([fx + i * 36, GROUND_Y - 60 - int(70 * math.sin(math.pi * i / (n - 1))), 1])
            return fx + n * 36 + 200
        if kind == "blocks":
            n = random.randint(3, 6)
            if fx + n * TILE > end:
                return end
            qi = random.randrange(n)
            mi = random.randrange(n) if random.random() < 0.35 else -1
            for i in range(n):
                k = "q" if i == qi else ("qmath" if i == mi else "brick")
                rs.blocks.append({"rect": pygame.Rect(int(fx) + i * TILE, GROUND_Y - 110, TILE, TILE), "kind": k, "bump": 0.0})
            if random.random() < 0.6:
                for i in range(n):
                    rs.coins.append([fx + i * TILE + 20, GROUND_Y - 165, 1])
            return fx + n * TILE + 220
        if kind == "mound":
            cols, rows = random.randint(3, 5), random.choice([1, 2])
            if fx + cols * TILE > end:
                return end
            for r in range(rows):
                for c in range(cols):
                    rs.blocks.append({"rect": pygame.Rect(int(fx) + c * TILE, GROUND_Y - (r + 1) * TILE, TILE, TILE), "kind": "brick", "bump": 0.0})
            for c in range(cols):
                rs.coins.append([fx + c * TILE + 20, GROUND_Y - rows * TILE - 34, 1])
            return fx + cols * TILE + 240
        if kind in ("pipe", "plantpipe"):
            if fx + 80 > end:
                return end
            h = random.choice([52, 68])
            rect = pygame.Rect(int(fx), GROUND_Y - h, 80, h)
            rs.pipes.append({"rect": rect})
            if kind == "plantpipe":
                self.spawn_enemy("piranha", 0, pipe=rect)
                rs.last_enemy_x = fx
            return fx + 80 + 260
        if kind == "hazard":
            n = random.choice([1, 1, 2])
            if fx + n * 44 > end:
                return end
            for i in range(n):
                rs.hazards.append(pygame.Rect(int(fx) + i * 44, GROUND_Y - 32, 42, 32))
            return fx + n * 44 + 230
        if kind == "enemy":
            if fx + 220 > end:
                return end
            dist_m = max(0.0, (fx - 90) / 60)
            kind2 = "koopa" if (dist_m > 40 and random.random() < 0.5) else "goomba"
            self.spawn_enemy(kind2, fx + 90)
            rs.last_enemy_x = fx
            return fx + 320
        return fx + 100

    def spawn_enemy(self, kind, x, pipe=None):
        rs = self.rs
        w, h = {"goomba": (38, 34), "koopa": (38, 50), "piranha": (46, 52), "boss": (120, 110)}[kind]
        e = {"kind": kind, "w": w, "h": h, "state": "alive", "t": random.random() * 6, "vy": 0.0, "dx": 0.0,
             "rise": 1.0, "hp": 1, "lo": x - 80, "hi": x + 80,
             "vx": {"goomba": -0.9, "koopa": -1.1}.get(kind, 0.0), "base": GROUND_Y}
        if pipe is not None:
            e["x"] = float(pipe.centerx - w // 2)
            e["base"] = pipe.top
            e["y"] = float(pipe.top - h)
        else:
            e["x"] = float(x)
            e["y"] = float(GROUND_Y - h)
        rs.enemies.append(e)
        return e

    def cull_world(self):
        rs = self.rs
        lim = rs.camera - 700
        rs.ground = [g for g in rs.ground if g.right > lim] or rs.ground[-1:]
        rs.blocks = [b for b in rs.blocks if b["rect"].right > lim]
        rs.pipes = [p for p in rs.pipes if p["rect"].right > lim]
        rs.hazards = [h for h in rs.hazards if h.right > lim]
        rs.coins = [c for c in rs.coins if c[2] and c[0] > lim]
        rs.mushrooms = [m for m in rs.mushrooms if m[0] > lim]
        rs.bushes = [b for b in rs.bushes if b > lim]
        rs.enemies = [e for e in rs.enemies if e["state"] != "gone" and e["x"] > lim]
        rs.floats = [f for f in rs.floats if f[3] > 0]

    # ------------------------------------------------------ physics
    def prect(self):
        return pygame.Rect(int(self.rs.px), int(self.rs.py), PW, PH)

    def near_solids(self):
        rs = self.rs
        lo, hi = rs.px - 120, rs.px + PW + 120
        out = [(g, None) for g in rs.ground if g.right > lo and g.left < hi]
        out += [(p["rect"], None) for p in rs.pipes if p["rect"].right > lo and p["rect"].left < hi]
        out += [(b["rect"], b) for b in rs.blocks if b["rect"].right > lo and b["rect"].left < hi]
        return out

    def press_jump(self):
        if self.rs:
            self.rs.jump_buf = 7.0

    def update_endless(self, dt):
        rs = self.rs
        dt = min(dt, 3.0)
        steps = max(1, int(math.ceil(dt)))
        sub = dt / steps
        for _ in range(steps):
            self.step_endless(sub)
            if self.screen_name != "endless":
                return
        secs = dt / 60.0
        for f in rs.floats:
            f[3] -= secs
            f[2] -= 0.7 * dt
        self.gen_world()
        self.cull_world()
        rs.sync_t += secs
        rs.save_t += secs
        rs.hint_t = max(0.0, rs.hint_t - secs)
        if rs.sync_t > 1.0:
            rs.sync_t = 0.0
            self.sync_run_stats()
        if rs.save_t > 25.0:
            rs.save_t = 0.0
            self.sync_run_stats()
            self.flush_pending()

    def step_endless(self, sub):
        rs = self.rs
        keys = pygame.key.get_pressed()
        dist_m = max(0.0, (rs.px - 90) / 60)
        rs.base_speed = min(7.0, 4.8 + dist_m / 500)
        factor = 1.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            factor = 0.5
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            factor = 1.18
        rs.speed = rs.base_speed * factor
        secs = sub / 60.0
        rs.time += secs
        rs.invuln = max(0.0, rs.invuln - secs)
        rs.battle_cool = max(0.0, rs.battle_cool - secs)
        rs.magnet_t = max(0.0, rs.magnet_t - secs)
        rs.double_t = max(0.0, rs.double_t - secs)
        rs.phase += rs.speed * sub * 0.09
        for b in rs.blocks:
            if b["bump"] > 0:
                b["bump"] = max(0.0, b["bump"] - secs)

        # run forward, stop at pipes / blocks / walls
        rs.px += rs.speed * sub
        rs.px = max(rs.px, rs.camera + 10)
        near = self.near_solids()
        pr = self.prect()
        for r, _blk in near:
            if pr.colliderect(r):
                if rs.vy >= 0 and pr.bottom - r.top <= 10:
                    rs.py = r.top - PH
                    rs.vy = 0.0
                else:
                    rs.px = float(r.left - PW)
                pr = self.prect()

        # jump (with a little forgiveness: coyote time + jump buffer)
        rs.coyote = 6.0 if rs.grounded else max(0.0, rs.coyote - sub)
        rs.jump_buf = max(0.0, rs.jump_buf - sub)
        if rs.jump_buf > 0 and rs.coyote > 0:
            rs.vy, rs.jump_buf, rs.coyote = JUMP_SPEED, 0.0, 0.0
            rs.grounded, rs.jump_cut = False, False
            self.burst(rs.px + PW/2, GROUND_Y - 3, (239, 225, 184), 6)
            self.play("jump")
        held = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]
        if rs.vy < -4 and not held and not rs.jump_cut:
            rs.vy *= 0.55
            rs.jump_cut = True

        was_airborne = not rs.grounded
        rs.vy = min(rs.vy + GRAVITY * sub, 14.0)
        rs.py += rs.vy * sub
        rs.grounded = False
        pr = self.prect()
        for r, blk in near:
            if pr.colliderect(r):
                if rs.vy > 0:
                    rs.py = float(r.top - PH)
                    rs.vy = 0.0
                    rs.grounded = True
                elif rs.vy < 0:
                    rs.py = float(r.bottom)
                    rs.vy = 1.0
                    if blk is not None:
                        self.hit_block(blk)
                        if self.screen_name != "endless":
                            return
                pr = self.prect()

        if was_airborne and rs.grounded:
            self.burst(rs.px + PW/2, rs.py + PH, (234, 222, 187), 7)

        target = rs.px - WIDTH * 0.34
        if target > rs.camera:
            rs.camera = target
        rs.max_px = max(rs.max_px, rs.px)

        if rs.py > HEIGHT + 80:
            self.fall_respawn()
            return

        # coins (the magnet pulls them in)
        magnet = rs.magnet_t > 0
        for c in rs.coins:
            if not c[2]:
                continue
            if magnet:
                dx, dy = pr.centerx - c[0], pr.centery - c[1]
                d2 = dx * dx + dy * dy
                if 1 < d2 < 220 * 220:
                    d = math.sqrt(d2)
                    mv = min(d, 9 * sub)
                    c[0] += dx / d * mv
                    c[1] += dy / d * mv
            if abs(c[0] - pr.centerx) < 26 and abs(c[1] - pr.centery) < 36:
                self.burst(c[0], c[1], GOLD)
                c[2] = 0
                self.add_coins(1)
                rs.score += 10
                self.play("coin")

        for m in rs.mushrooms[:]:
            if abs(m[0]-pr.centerx)<28 and abs(m[1]-pr.centery)<40:
                rs.mushrooms.remove(m)
                self.burst(m[0],m[1],(245,86,111),18)
                if rs.hearts < 3:
                    rs.hearts += 1
                    self.toast("Heart Mushroom collected! +1 heart",MINT)
                else:
                    self.extra["inventory"]["mushroom"] = min(9,self.extra["inventory"]["mushroom"]+1)
                    self.toast("Heart Mushroom collected! Use V when you need a heart.",GOLD)
                save_extra(self.db,self.email,self.extra)

        if rs.invuln <= 0:
            body = pr.inflate(-8, -6)
            for h in rs.hazards:
                if body.colliderect(h):
                    self.hit_player()
                    break
        if self.screen_name == "gameover":
            return

        self.update_enemies(sub)
        for wx in rs.boss_warn[:]:
            if rs.px > wx - 900:
                rs.boss_warn.remove(wx)
                self.toast("BOSS AHEAD! Get ready for a big maths battle!", CORAL, 4.0)
        self.check_battle(pr)

    def update_enemies(self, sub):
        rs = self.rs
        for e in rs.enemies:
            if e["state"] == "alive":
                e["t"] += sub / 60.0
                if e["kind"] in ("goomba", "koopa"):
                    e["x"] += e["vx"] * sub
                    if e["x"] < e["lo"]:
                        e["x"], e["vx"] = e["lo"], abs(e["vx"])
                    elif e["x"] > e["hi"]:
                        e["x"], e["vx"] = e["hi"], -abs(e["vx"])
                elif e["kind"] == "piranha":
                    e["rise"] = 0.5 + 0.5 * math.sin(e["t"] * 1.7)
                    e["y"] = e["base"] - e["h"] * e["rise"]
                else:
                    e["y"] = GROUND_Y - e["h"] + 3 * math.sin(e["t"] * 3)
            elif e["state"] == "dying":
                e["vy"] += 0.5 * sub
                e["y"] += e["vy"] * sub
                e["x"] += e["dx"] * sub
                if e["y"] > HEIGHT + 100:
                    e["state"] = "gone"

    def check_battle(self, pr):
        rs = self.rs
        if rs.battle_cool > 0:
            return
        for e in rs.enemies:
            if e["state"] != "alive":
                continue
            if e["kind"] == "piranha":
                if e["rise"] < 0.4:
                    continue
                top = int(e["base"] - e["h"] - 40)
                zone = pygame.Rect(int(e["x"]) - 110, top, e["w"] + 220, GROUND_Y - top)
            else:
                reach = 170 if e["kind"] == "boss" else 110
                zone = pygame.Rect(int(e["x"]) - reach, int(e["y"]) - 40, e["w"] + 2 * reach, e["h"] + 40)
            if pr.colliderect(zone):
                self.start_battle(e["kind"], e)
                return

    def hit_block(self, blk):
        rs = self.rs
        blk["bump"] = 0.25
        if blk["kind"] == "q":
            blk["kind"] = "used"
            n = self.add_coins(2)
            rs.score += 20
            rs.floats.append([f"+{n}", blk["rect"].centerx, blk["rect"].y - 10, 1.0, GOLD])
            self.play("coin")
        elif blk["kind"] == "qmath":
            blk["kind"] = "used"
            self.start_battle("block", None)

    def hit_player(self):
        rs = self.rs
        rs.vy, rs.grounded = -9.0, False
        rs.invuln = 2.0
        if rs.shield:
            rs.shield = False
            rs.floats.append(["Shield saved you!", rs.px + 20, rs.py - 10, 1.4, MINT])
            self.play("buy")
            return
        rs.hearts -= 1
        if self.gfx.get("shake", True): self.screen_shake = .32
        self.burst(rs.px + PW/2, rs.py + PH/2, CORAL, 10)
        self.play("hit")
        if rs.hearts <= 0:
            self.finish_endless("lives_lost")
        else:
            rs.floats.append(["Ouch!", rs.px + 20, rs.py - 10, 1.0, CORAL])

    def fall_respawn(self):
        rs = self.rs
        if rs.shield:
            rs.shield = False
            self.toast("The Shield Flower saved you from the fall!", MINT)
            self.play("buy")
        else:
            rs.hearts -= 1
            self.play("hit")
            if rs.hearts <= 0:
                self.finish_endless("lives_lost")
                return
        behind = [g for g in rs.ground if g.right <= rs.px + PW]
        seg = max(behind, key=lambda g: g.right) if behind else rs.ground[0]
        rs.px = float(max(seg.left + 30, seg.right - 240))
        rs.py, rs.vy, rs.grounded = float(GROUND_Y - PH), 0.0, True
        rs.camera = max(0.0, rs.px - WIDTH * 0.34)
        rs.invuln, rs.battle_cool = 2.0, 0.8
        for _ in range(3):
            for r, _blk in self.near_solids():
                if r.top < GROUND_Y and self.prect().colliderect(r):
                    rs.py = float(r.top - PH)

    # ------------------------------------------------------- battles
    def start_battle(self, kind, enemy):
        rs = self.rs
        total = 1
        if kind == "boss":
            total = min(5, 3 + rs.bosses_made // 2)
            enemy["hp"] = total
            title = BOSS_NAMES[(rs.bosses_made - 1) % len(BOSS_NAMES)]
            who = title
        elif kind == "block":
            title, who = "Brain Block!", "The Brain Block"
        else:
            title = ENEMY_INFO[kind]["name"] + "!"
            who = "The " + ENEMY_INFO[kind]["name"]
        self.battle = {"kind": kind, "enemy": enemy, "total": total, "done": 0, "title": title, "who": who, "q": None}
        self.snapshot = self.screen.copy()
        self.next_question()
        self.screen_name = "battle"
        self.play("alert")

    def next_question(self):
        b, kind = self.battle, self.battle["kind"]
        learning = self.extra.get("learning", DEFAULT_EXTRA["learning"])
        mode = learning.get("mode", "Maths Only")
        science = bool(learning.get("science_enabled")) and (mode == "Science Only" or (mode == "Mixed Mode" and random.random() < .5))
        base = {"Easy":0, "Medium":2, "Challenging":4, "Adaptive":int(self.extra["skill"])}.get(learning.get("difficulty"), int(self.extra["skill"]))
        skill = min(7, base + (1 if kind == "boss" else 0))
        if science:
            q = make_science_question(skill)
            options = science_options(q)
            story = f"Science challenge • {q['topic']}"
        else:
            ops = ENEMY_INFO[kind]["ops"] if kind in ENEMY_INFO else ["add", "sub", "mul", "div"]
            q = make_question(random.choice(ops), skill)
            for _ in range(3):
                if b["q"] is None or q["text"] != b["q"]["text"]: break
                q = make_question(random.choice(ops), skill)
            options = build_options(q["answer"], q["near"])
            story = random.choice(STORIES[q["op"]]).format(a=q["a"], b=q["b"], n=b["who"])
        b.update(q=q, options=options, elim=set(), attempts=0, hint_used=False,
                 started=time.perf_counter(), feedback="", fb_color=GOLD, fifty_used=False,
                 story=story)

    def record_endless(self, q, value, correct, elapsed, attempt, hint):
        self.db.execute(
            "INSERT INTO answers(email,stage,level,topic,question,expected_answer,submitted_answer,correct,response_ms,attempt_number,hint_used) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (self.email, 0, q["tier"] + 1, ("Science: " + q["topic"] if q.get("subject") == "Science" else "Maths: " + q["topic"]), q["text"] + ("" if q.get("subject") == "Science" else " = ?"), str(q["answer"]), str(value),
             int(correct), elapsed, attempt, int(hint)))
        self.db.commit()
        if self.rs:
            self.rs.answers += 1
            self.rs.correct_answers += int(bool(correct))

    def finish_endless(self, reason="lives_lost"):
        rs = self.rs
        if rs is None: return
        self.sync_run_stats()
        self.flush_pending()
        distance = int((rs.max_px - 90) / 60)
        score = distance + rs.score
        if self.run_session_id is not None:
            self.db.execute("UPDATE game_sessions SET ended_at=CURRENT_TIMESTAMP,score=?,coins=?,distance=?,answers=?,correct=?,end_reason=? WHERE id=?",
                            (score, rs.run_coins, distance, rs.answers, rs.correct_answers, reason, self.run_session_id))
            self.db.commit()
        self.end_summary = {"score":score,"coins":rs.run_coins,"distance":distance,"answers":rs.answers,
                            "correct":rs.correct_answers,"best_streak":self.extra["stats"]["best_streak"]}
        self.run_session_id = None
        self.battle = None
        self.screen_name = "gameover"

    def answer_wrong(self, b):
        rs = self.rs
        rs.hearts -= 1
        if self.gfx.get("shake", True): self.screen_shake = .22
        b["feedback"] = f"Not quite — {max(0,rs.hearts)} hearts left. Try another answer."
        b["fb_color"] = CORAL
        if rs.hearts <= 0:
            self.finish_endless("lives_lost")

    def battle_answer(self, i):
        b, rs, ex = self.battle, self.rs, self.extra
        if b is None or not (0 <= i < 4) or i in b["elim"]:
            return
        q, st = b["q"], ex["stats"]
        value = b["options"][i]
        b["attempts"] += 1
        correct = value == q["answer"]
        elapsed = int((time.perf_counter() - b["started"]) * 1000)
        self.record_endless(q, value, correct, elapsed, b["attempts"], b["hint_used"])
        if not correct:
            b["elim"].add(i)
            st["wrong"] += 1
            rs.streak = 0
            st["current_streak"] = 0
            ex["skill"] = max(0.0, ex["skill"] - 0.15)
            self.answer_wrong(b)
            if self.screen_name == "gameover":
                self.play("wrong")
                return
            if b["attempts"] >= 2 and not b["hint_used"]:
                b["hint_used"] = True
                b["feedback"] += " Hint: " + q["hint"]
            self.play("wrong")
            return
        st["correct"] += 1
        if q.get("subject") == "Maths" and q["op"] not in st["ops"]:
            st["ops"].append(q["op"])
        if b["attempts"] == 1:
            rs.streak += 1
            st["current_streak"] = rs.streak
            st["best_streak"] = max(st["best_streak"], rs.streak)
            if q.get("subject") == "Maths": ex["skill"] = min(6.0, ex["skill"] + 0.12)
        else:
            if q.get("subject") == "Maths": ex["skill"] = min(6.0, ex["skill"] + 0.04)
        if rs.hearts < 3 and rs.streak > 0 and rs.streak % 8 == 0:
            rs.hearts += 1
            self.toast("Amazing streak! You earned a heart back!", MINT)
        b["done"] += 1
        if b["done"] < b["total"]:
            if b["enemy"] is not None:
                b["enemy"]["hp"] -= 1
            self.next_question()
            left = b["total"] - b["done"]
            b["feedback"], b["fb_color"] = f"Direct hit! {left} more to go!", MINT
            self.play("win")
            return
        self.finish_battle()

    def finish_battle(self):
        b, rs, st = self.battle, self.rs, self.extra["stats"]
        kind, e = b["kind"], b["enemy"]
        self.burst(rs.px + 18, rs.py + 20, GOLD, 32 if kind == "boss" else 14)
        if kind == "boss" and self.gfx.get("shake", True): self.screen_shake = .7
        info = ENEMY_INFO.get(kind, {"coins": 5, "xp": 3, "score": 50})
        bonus = min(rs.streak, 5)
        coins = self.add_coins(info["coins"] + bonus)
        rs.score += info["score"] + 25 * min(rs.streak, 10)
        self.pending_xp += info["xp"]
        rs.beaten += 1
        px, py = rs.px + 10, rs.py - 20
        rs.floats.append([f"+{coins} coins!", px, py, 1.6, GOLD])
        if rs.streak >= 2:
            rs.floats.append([f"Streak x{rs.streak}!", px, py - 28, 1.6, MINT])
        if e is not None:
            e.update(state="dying", vy=-6.0, dx=2.0 if kind != "boss" else 0.5)
            st[kind] += 1
            if kind == "boss":
                self.toast(f"{b['title']} defeated! Amazing maths!  +{coins} coins", GOLD, 4.5)
                if rs.hearts < 3:
                    rs.hearts += 1
                    self.toast("Boss challenge cleared! +1 heart", MINT, 3.0)
        rs.battle_cool = 1.0
        rs.vy, rs.grounded = -8.0, False
        self.battle = None
        self.screen_name = "endless"
        self.play("win")
        self.sync_run_stats()
        self.flush_pending()

    def battle_run(self):
        b, rs = self.battle, self.rs
        if b is None:
            return
        if b["enemy"] is not None:
            b["enemy"]["state"] = "gone"
        rs.streak = 0
        rs.battle_cool = 1.2
        rs.floats.append(["You jumped away!", rs.px, rs.py - 20, 1.4, MUTED])
        self.battle = None
        self.screen_name = "endless"

    def battle_hint(self):
        b = self.battle
        if b:
            b["hint_used"] = True
            b["feedback"], b["fb_color"] = "Hint: " + b["q"]["hint"], GOLD

    def battle_fifty(self):
        b, inv = self.battle, self.extra["inventory"]
        if not b or b["fifty_used"]:
            return
        if inv["fifty"] <= 0:
            b["feedback"], b["fb_color"] = "No 50:50 Stars left. Buy more in the shop!", GOLD
            return
        wrong = [i for i, v in enumerate(b["options"]) if v != b["q"]["answer"] and i not in b["elim"]]
        random.shuffle(wrong)
        for i in wrong[:2]:
            b["elim"].add(i)
        inv["fifty"] -= 1
        b["fifty_used"] = True
        b["feedback"], b["fb_color"] = "50:50 Star! Two wrong answers vanished.", MINT
        self.play("buy")

    def use_powerup(self, pid):
        rs, inv = self.rs, self.extra["inventory"]
        if rs is None:
            return
        if inv.get(pid, 0) <= 0:
            self.toast("You have none left. Open the shop (B) to buy more!", GOLD, 2.5)
            return
        if pid == "shield":
            if rs.shield:
                return
            rs.shield = True
        elif pid == "magnet":
            rs.magnet_t = 30.0
        elif pid == "double":
            rs.double_t = 60.0
        elif pid == "mushroom":
            if rs.hearts >= 3:
                self.toast("Your hearts are already full!", MINT)
                return
            rs.hearts = min(3, rs.hearts + 1)
            self.toast("Heart Mushroom! +1 heart", MINT)
        else:
            return
        inv[pid] -= 1
        self.play("buy")

    # --------------------------------------------- pause / shop screens
    def open_pause(self):
        self.snapshot = self.screen.copy()
        self.sync_run_stats()
        self.flush_pending()
        self.screen_name = "pause"

    def open_shop(self, back):
        self.flush_pending()
        self.shop_return, self.shop_msg = back, ""
        self.screen_name = "shop"

    def close_shop(self):
        self.screen_name = "pause" if self.shop_return == "pause" and self.rs else "home"

    def shop_buy(self, kind, item_id):
        ex = self.extra
        self.flush_pending()
        coins = self.player[4]
        if kind == "outfit":
            item = next(o for o in OUTFITS if o["id"] == item_id)
            if item_id in ex["owned"]:
                ex["equipped"] = item_id
                self.shop_msg = f"{item['name']} equipped!"
            elif coins >= item["price"]:
                self.db.execute("UPDATE players SET coins=coins-? WHERE email=?", (item["price"], self.email))
                ex["owned"].append(item_id)
                ex["equipped"] = item_id
                ex["stats"]["purchases"] += 1
                ex["stats"]["outfits"] = len(ex["owned"])
                self.shop_msg = f"You bought {item['name']}!"
                self.play("buy")
            else:
                self.shop_msg = f"You need {item['price'] - coins} more coins for {item['name']}."
        else:
            item = next(p for p in POWERUPS if p["id"] == item_id)
            if ex["inventory"][item_id] >= 9:
                self.shop_msg = "You can carry up to 9 of each power-up."
            elif coins >= item["price"]:
                self.db.execute("UPDATE players SET coins=coins-? WHERE email=?", (item["price"], self.email))
                ex["inventory"][item_id] += 1
                ex["stats"]["purchases"] += 1
                self.shop_msg = f"You bought {item['name']}!"
                self.play("buy")
            else:
                self.shop_msg = f"You need {item['price'] - coins} more coins for {item['name']}."
        self.check_achievements()
        self.flush_pending()

    def outfit(self):
        eq = self.extra["equipped"]
        return next((o for o in OUTFITS if o["id"] == eq), OUTFITS[0])

    # ----------------------------------------------------- drawing
    def draw_mario(self, surf, x, y, outfit, phase=0.0, grounded=True, crouch=False):
        # A 22 x 29 hand-authored pixel sprite, doubled with crisp nearest-neighbour pixels.
        palette = {"C": outfit["cap"], "R": outfit["shirt"], "B": outfit["overall"],
                   "S": (250,200,160), "D": (66,37,28), "M": (78,39,24),
                   "W": (255,255,245), "Y": (255,213,64), "T": (107,61,35)}
        rows = [
            ".......CCCCCC.......", ".....CCCCCCCCCC.....", "...CCCCCCCCCCCCCC...",
            "..DDCCCCCCCCCCCCDD..", "....DDDDDDDDDDDD....", "....DSSSSSSSSSSSD....",
            "...DSSSSSSSSSSSSSD...", "...DSSWSSSSSSSSSWD...", "...DSSWSSSSSSSSSWD...",
            "...DSSSSSSSSSSSSSD...", "....DSSSSSSSSSSSD....", ".....DMMMMMMMMMD.....",
            "......MMMMMMMMM......", "....DDRRRRRRRRRDD....", "...DRRRRRRRRRRRRRD...",
            "...DRRRBBBBBBRRRRD...", "....DBBBBBBBBBBBD....", "....DBYBBBBBBYBBD....",
            "....DBBBBBBBBBBBD....", "....DBBBBBBBBBBBD....", "....DBBBBBBBBBBBD....",
            "...DDBBBBBBBBBBBDD...", "...DTTTBBBBBBTTTD....", "..DTTTTT....TTTTTD...",
            "..DTTTTT....TTTTTD...", "..DDDDD......DDDDD...", "...DDD........DDD....",
            ".....................", ".....................",
        ]
        # Drop shadow is independent of the pixel figure, so low settings can disable it.
        if self.gfx.get("shadows", True): pygame.draw.ellipse(surf, (35,62,91,95), (x+3,y+51,36,5))
        stride = 2
        ystride = 1 if crouch else 2
        leg = int(math.sin(phase) * 2) if grounded and self.gfx.get("animations", True) else 0
        lift = -2 if not grounded else 0
        for ry, row in enumerate(rows):
            for rx, token in enumerate(row):
                if token == ".": continue
                px, py = x + rx*stride, y + ry*ystride + lift + (28 if crouch else 0)
                # Tiny alternating boot offsets animate the running cycle.
                if ry in (23,24,25) and rx < 10: px += leg
                elif ry in (23,24,25) and rx > 11: px -= leg
                pygame.draw.rect(surf, palette[token], (px, py, stride, ystride))

    def draw_heart(self, x, y, full):
        col = (235, 50, 70) if full else (90, 74, 96)
        pygame.draw.circle(self.screen, col, (x - 6, y - 3), 7)
        pygame.draw.circle(self.screen, col, (x + 6, y - 3), 7)
        pygame.draw.polygon(self.screen, col, [(x - 12, y), (x + 12, y), (x, y + 14)])

    def blit_scaled(self, key, sprite, scale):
        k = (key, scale)
        s = self.scaled_cache.get(k)
        if s is None:
            s = pygame.transform.scale(sprite, (int(sprite.get_width() * scale), int(sprite.get_height() * scale)))
            self.scaled_cache[k] = s
        return s

    def draw_enemy(self, e, cam):
        sx, sy = int(e["x"] - cam), int(e["y"])
        if sx < -140 or sx > WIDTH + 60:
            return
        en = self.sprites["en"]
        if e["state"] == "dying":
            self.screen.blit(en[(e["kind"], "dead")], (sx, sy))
            return
        facing = 1 if e["vx"] > 0 else 0
        frame = int(e["t"] * 6) % 2
        if e["kind"] == "piranha":
            frame = 1 if int(e["t"] * 4) % 2 else 0
        elif e["kind"] == "boss":
            frame = int(e["t"] * 3) % 2
        if not self.gfx.get("animations", True): frame = 0
        self.screen.blit(en[(e["kind"], frame, facing)], (sx, sy))

    def draw_endless(self):
        rs, scr, sp = self.rs, self.screen, self.sprites
        cam = int(rs.camera)
        # Each long stretch flows into a new kingdom biome with its own sky and ground palette.
        biome = int(max(0, rs.max_px - 90) / 60 // 900) % 4
        biome_names = ("MUSHROOM MEADOW", "SUNSET DUNES", "FROSTY PEAKS", "MOONLIT WOODS")
        scr.blit(sp["biome_sky"][biome], (0,0))
        if biome in (1, 2):
            orb = (255,228,151) if biome == 1 else (247,251,255)
            pygame.draw.circle(scr, orb, (820,112), 38 if biome == 1 else 31)
        elif biome == 3:
            pygame.draw.circle(scr, (245,244,215), (820,112), 31)
            pygame.draw.circle(scr, (68,78,128), (834,101), 29)
        if biome == 3:
            # A restrained star field gives night a distinct mood without obscuring play.
            for i in range(48 if self.gfx["quality"] in ("High", "Ultra") else 22):
                sx = (i * 197 - int(cam * .06)) % WIDTH
                sy = 28 + (i * 83) % 260
                twinkle = 2 if not self.gfx["animations"] or int(self.visual_time * 3 + i) % 3 else 3
                pygame.draw.rect(scr, (232,240,255), (sx, sy, twinkle, twinkle))
        if self.gfx["background"]:
            # Far snowy peaks and a castle skyline create a third parallax plane.
            for i, m in enumerate(sp["mountains"]):
                x = (i * 330 - int(cam * 0.08)) % (WIDTH + 360) - 180
                scr.blit(m, (x, 195 + (i % 2) * 34))
            castle_x = (870 - int(cam * 0.055)) % (WIDTH + 230) - 115
            scr.blit(sp["castle"], (castle_x, 315))
            # A distant river glints between the hills.
            pygame.draw.polygon(scr, (75,190,224), [(0,480),(WIDTH,448),(WIDTH,505),(0,536)])
            pygame.draw.line(scr, (185,244,255), (0,492), (WIDTH,460), 3)
        for i in range(({"Low":4,"Medium":6,"High":7,"Ultra":10}[self.gfx["quality"]]) if self.gfx["background"] else 0):
            cx = (i * 330 - int(cam * 0.15)) % (WIDTH + 400) - 200
            cloud_x = (cx + int(self.visual_time * (10 + i % 3))) % (WIDTH + 200) - 100 if self.gfx["animations"] else cx
            scr.blit(sp["clouds"][i % 3], (cloud_x, 50 + (i * 61) % 150))
        for i in range(({"Low":3,"Medium":4,"High":5,"Ultra":7}[self.gfx["quality"]]) if self.gfx["background"] else 0):
            hx = (i * 400 - int(cam * 0.35)) % (WIDTH + 500) - 250
            h = sp["biome_hills"][biome][i % 2]
            scr.blit(h, (hx, HEIGHT - h.get_height()))
        if self.gfx["quality"] == "Ultra" and self.gfx["background"] and biome == 0:
            for i in range(22):
                fx = (i*89 - int(cam*.18)) % WIDTH
                fy = 286 + (i*47)%155 + int(math.sin(self.visual_time*2+i)*3)
                pygame.draw.rect(scr,(255,241,152),(fx,fy,3,3))
        if self.gfx["background"]:
            bx = (740 - int(cam * .12)) % (WIDTH + 220) - 110
            pygame.draw.polygon(scr, (125,77,47), [(bx,490),(bx+34,466),(bx+160,466),(bx+194,490)])
            pygame.draw.line(scr,(234,173,99),(bx+18,480),(bx+176,480),5)
            for post in range(0,181,26):
                pygame.draw.line(scr,(92,57,43),(bx+8+post,480),(bx+8+post,458),3)
            pygame.draw.line(scr,(234,173,99),(bx+8,458),(bx+186,458),4)
            for i in range({"Low":3,"Medium":5,"High":7,"Ultra":10}[self.gfx["quality"]]):
                tx = (i * 230 - int(cam * 0.62)) % (WIDTH + 260) - 130
                tree=sp["tree"] if biome==0 else sp[("tree_desert","tree_snow","tree_night")[biome-1]]
                scr.blit(tree, (tx, GROUND_Y - 119))
            if biome==1:
                for i in range(4):
                    cx=(i*317-int(cam*.48))%(WIDTH+120)-60; cy=GROUND_Y-83-(i%2)*12
                    pygame.draw.rect(scr,(54,139,77),(cx,cy,12,80))
                    pygame.draw.rect(scr,(76,171,89),(cx+3,cy+5,5,68))
                    pygame.draw.rect(scr,(54,139,77),(cx-13,cy+23,13,9))
                    pygame.draw.rect(scr,(54,139,77),(cx-13,cy+23,7,25))
                    pygame.draw.rect(scr,(54,139,77),(cx+10,cy+39,13,9))
                    pygame.draw.rect(scr,(54,139,77),(cx+16,cy+27,7,21))
            if self.gfx["animations"]:
                for i in range(3):
                    bx = (i * 390 + int(self.visual_time * 46) - int(cam * 0.2)) % (WIDTH + 100) - 40
                    by = 138 + int(math.sin(self.visual_time * 2 + i) * 13)
                    pygame.draw.lines(scr, (46,77,109), False, [(bx-10,by),(bx,by-5),(bx+10,by)], 2)
            # Waterfall ribbon spills from behind a mountain into the river.
            wx = (430 - int(cam * 0.08)) % (WIDTH + 150) - 75
            pygame.draw.rect(scr, (112,211,239), (wx, 385, 18, 92))
            pygame.draw.line(scr, (225,250,255), (wx+5,389), (wx+5,465), 3)
            for i in range(14):
                fx = (i * 87 - int(cam * 0.7)) % (WIDTH + 40)
                scr.blit(sp["flower"], (fx, GROUND_Y - 24 - (i % 3) * 5))
        for bx in rs.bushes:
            sx = bx - cam
            if -100 < sx < WIDTH + 100:
                scr.blit(sp["bush"], (sx, GROUND_Y - 34))
        for g in rs.ground:
            sx = g.left - cam
            if sx > WIDTH or sx + g.width < 0:
                continue
            first = max(0, int(-sx // TILE))
            last = min(g.width // TILE, int((WIDTH - sx) // TILE) + 1)
            for k in range(first, last):
                tx = sx + k * TILE
                scr.blit(sp["grass"], (tx, GROUND_Y))
                for row in (1, 2, 3):
                    scr.blit(sp["dirt"], (tx, GROUND_Y + row * TILE))
                # Biome-specific pixel details are layered onto the reusable collision tiles.
                if biome == 1:
                    pygame.draw.rect(scr, (219, 161, 86), (tx, GROUND_Y, TILE, 12))
                    pygame.draw.rect(scr, (242, 198, 126), (tx, GROUND_Y + 12, TILE, 3))
                    for px in (tx+8, tx+27): pygame.draw.rect(scr, (242,205,133), (px,GROUND_Y+19,3,2))
                elif biome == 2:
                    pygame.draw.rect(scr, (239, 246, 255), (tx, GROUND_Y, TILE, 8))
                    pygame.draw.rect(scr, (151, 201, 235), (tx, GROUND_Y+8, TILE, 3))
                elif biome == 3:
                    pygame.draw.rect(scr, (63, 78, 119), (tx, GROUND_Y, TILE, 12))
                    for px in (tx+7, tx+25): pygame.draw.rect(scr, (122, 139, 175), (px,GROUND_Y+20,4,2))
        if biome == 2 and self.gfx["quality"] in ("High", "Ultra"):
            for i in range(38 if self.gfx["quality"] == "Ultra" else 18):
                sx = (i*137 - int(cam*.22) + int(self.visual_time*18)) % WIDTH
                sy = (i*79 + int(self.visual_time*(28+i%4))) % (GROUND_Y-20)
                pygame.draw.rect(scr,(240,248,255),(sx,sy,2 if i%3 else 3,2 if i%3 else 3))
        for e in rs.enemies:
            if e["kind"] == "piranha":
                self.draw_enemy(e, cam)
        for p in rs.pipes:
            r = p["rect"]
            sx = r.x - cam
            if sx < -120 or sx > WIDTH + 40:
                continue
            pygame.draw.rect(scr, (0, 96, 24), (sx, r.y + 24, r.w, r.h - 24))
            pygame.draw.rect(scr, (0, 176, 56), (sx + 4, r.y + 24, r.w - 8, r.h - 24))
            pygame.draw.rect(scr, (140, 250, 150), (sx + 12, r.y + 24, 8, r.h - 24))
            pygame.draw.rect(scr, (0, 96, 24), (sx - 5, r.y, r.w + 10, 26), border_radius=4)
            pygame.draw.rect(scr, (0, 196, 64), (sx - 2, r.y + 3, r.w + 4, 20), border_radius=3)
            pygame.draw.rect(scr, (140, 250, 150), (sx + 6, r.y + 5, 8, 16))
        for b in rs.blocks:
            r = b["rect"]
            sx = r.x - cam
            if -TILE < sx < WIDTH + TILE:
                off = -int(10 * min(1.0, b["bump"] / 0.25)) if b["bump"] > 0 else 0
                scr.blit(sp[b["kind"]], (sx, r.y + off))
        for h in rs.hazards:
            sx = h.x - cam
            if -60 < sx < WIDTH + 60:
                for k in range(0, h.w, 21):
                    pygame.draw.polygon(scr, (126, 132, 158), [(sx + k, GROUND_Y), (sx + k + 10, GROUND_Y - 32), (sx + k + 21, GROUND_Y)])
                    pygame.draw.polygon(scr, (214, 220, 240), [(sx + k + 6, GROUND_Y - 6), (sx + k + 10, GROUND_Y - 24), (sx + k + 14, GROUND_Y - 6)])
        for c in rs.coins:
            sx = c[0] - cam
            if -30 < sx < WIDTH + 30:
                frame = int(rs.time * 10 + c[0] / 40) % 4 if self.gfx["animations"] else 0
                scr.blit(sp["coins"][frame], (sx - 10, c[1] - 14))
        for m in rs.mushrooms:
            sx=m[0]-cam
            if -40<sx<WIDTH+40:
                bob=int(math.sin(rs.time*3+m[0]) * 3) if self.gfx["animations"] else 0
                scr.blit(sp["heart_mushroom"],(int(sx)-16,int(m[1])-15+bob))
        for e in rs.enemies:
            if e["kind"] != "piranha":
                self.draw_enemy(e, cam)
        blink = rs.invuln > 0 and int(rs.time * 14) % 2 == 0
        if not blink:
            crouch = pygame.key.get_pressed()[pygame.K_DOWN] or pygame.key.get_pressed()[pygame.K_s]
            self.draw_mario(scr, int(rs.px - cam), int(rs.py), self.outfit(), rs.phase, rs.grounded, crouch)
        if rs.shield:
            pygame.draw.circle(scr, (120, 230, 255), (int(rs.px - cam) + 17, int(rs.py) + 28), 38, 3)
        if self.gfx["particles"]:
            for p in self.world_particles:
                pygame.draw.rect(scr, p[4], (int(p[0]-cam), int(p[1]), 5, 5))
        for f in rs.floats:
            self.text(f[0], int(f[1] - cam), int(f[2]), f[4], self.font, True)
        if self.screen_shake > 0 and self.gfx.get("shake", True):
            self.screen_shake = max(0.0, self.screen_shake - .08)
            ox, oy = random.randint(-3,3), random.randint(-2,2)
            frame = scr.copy(); scr.fill((22,42,75)); scr.blit(frame, (ox,oy))
        self.draw_hud()

    def burst(self, x, y, color=GOLD, count=None):
        if not self.gfx["particles"]: return
        amount = count or {"Low":5,"Medium":10,"High":18,"Ultra":30}[self.gfx["quality"]]
        for _ in range(amount):
            a=random.random()*math.tau; speed=random.uniform(1.1,4.0)
            self.world_particles.append([x,y,math.cos(a)*speed,math.sin(a)*speed-1.2,color,random.uniform(.3,.7)])
        self.world_particles=self.world_particles[-180:]

    def update_visuals(self,dt):
        secs=dt/60.0; self.visual_time+=secs; alive=[]
        for p in self.world_particles:
            p[0]+=p[2]*dt; p[1]+=p[3]*dt; p[3]+=.10*dt; p[5]-=secs
            if p[5]>0: alive.append(p)
        self.world_particles=alive

    def open_settings(self):
        self.settings_return=self.screen_name; self.screen_name="settings"

    def draw_settings(self):
        self.screen.fill((28,48,79))
        for y in range(0,HEIGHT,40):
            for x in range((y//40%2)*40,WIDTH,80): pygame.draw.rect(self.screen,(32,55,89),(x,y,40,40))
        self.panel((130,24,780,652),(39,59,91),24)
        self.text("GAME SETTINGS",WIDTH//2,58,GOLD,self.big,True)
        self.text("Choose how the adventure looks and what you learn",WIDTH//2,92,MUTED,self.small,True)
        self.settings_rects={}
        rows=[("quality","Graphics quality",self.gfx["quality"]),("fullscreen","Display mode","Fullscreen" if self.gfx["fullscreen"] else "Windowed"),
            ("resolution","Resolution",self.gfx.get("resolution","Auto")),
            ("animations","Character animations","On" if self.gfx["animations"] else "Off"),("particles","Coins & particle bursts","On" if self.gfx["particles"] else "Off"),
            ("shadows","Shadows & lighting","On" if self.gfx["shadows"] else "Off"),("background","Background scenery","On" if self.gfx["background"] else "Off"),
            ("shake","Screen shake","On" if self.gfx["shake"] else "Off"),("effects","Sound effects","On" if self.gfx["effects"] else "Off"),
            ("music","8-bit music","On" if self.gfx["music"] else "Off"),
            ("science","Science Mode","On" if self.extra["learning"]["science_enabled"] else "Off"),
            ("mode","Question mix",self.extra["learning"]["mode"]),
            ("difficulty","Question difficulty",self.extra["learning"]["difficulty"])]
        for i,(key,label,value) in enumerate(rows):
            y=116+i*36; self.panel((187,y,666,31),(48,73,107),9); self.text(label,207,y+5,INK,self.small)
            r=pygame.Rect(625,y+1,210,29); col=GOLD if key in ("quality","resolution","mode","difficulty") else (MINT if value in ("On","Fullscreen") else BLUE)
            pygame.draw.rect(self.screen,col,r,border_radius=8); self.text(value,r.centerx,r.centery,(30,45,68),self.small,True)
            self.settings_rects[key]=r
        back=pygame.Rect(410,600,220,42); pygame.draw.rect(self.screen,CORAL,back,border_radius=14)
        self.text("BACK",back.centerx,back.centery,BG,self.font,True); self.settings_rects["back"]=back

    def settings_click(self,x,y):
        for key,r in self.settings_rects.items():
            if not r.collidepoint(x,y): continue
            if key=="back": self.screen_name=self.settings_return
            elif key=="quality":
                self.gfx["quality"]={"Low":"Medium","Medium":"High","High":"Ultra","Ultra":"Low"}[self.gfx["quality"]]
                if self.gfx["quality"]=="Low": self.gfx["particles"]=False
                elif self.gfx["quality"] in ("High","Ultra"): self.gfx["particles"]=True
            elif key=="fullscreen":
                self.set_fullscreen(not self.fullscreen)
            elif key=="resolution":
                choices=["Auto","1366×768","1600×900","1920×1080"]
                self.gfx["resolution"]=choices[(choices.index(self.gfx.get("resolution","Auto"))+1)%len(choices)]
                self.apply_display_mode()
            elif key=="science":
                learn=self.extra["learning"]; learn["science_enabled"]=not learn["science_enabled"]
                if not learn["science_enabled"]: learn["mode"]="Maths Only"
                self.save_learning_settings()
            elif key=="mode":
                learn=self.extra["learning"]
                if learn["science_enabled"]:
                    choices=["Maths Only","Mixed Mode","Science Only"]
                    learn["mode"]=choices[(choices.index(learn["mode"])+1)%len(choices)]
                    self.save_learning_settings()
            elif key=="difficulty":
                learn=self.extra["learning"]; choices=["Easy","Medium","Challenging","Adaptive"]
                learn["difficulty"]=choices[(choices.index(learn["difficulty"])+1)%len(choices)]
                self.save_learning_settings()
            else:
                self.gfx[key]=not self.gfx[key]
                if key=="music" and hasattr(self,"music"):
                    if self.gfx[key]: self.music_channel=self.music.play(loops=-1)
                    elif self.music_channel: self.music_channel.stop()
                if key=="effects": self.muted=not self.gfx[key]
            return

    def save_learning_settings(self):
        if self.email:
            save_extra(self.db,self.email,self.extra)

    def draw_hud(self):
        rs, scr, sp = self.rs, self.screen, self.sprites
        scr.blit(sp["hudbar"], (18, 12))
        scr.blit(sp["coins"][int(rs.time * 10) % 4], (34, 27))
        self.text(f"x {self.total_coins()}", 62, 28, GOLD, self.font)
        for i in range(3):
            self.draw_heart(196 + i * 34, 34, i < rs.hearts)
        dist = int((rs.max_px - 90) / 60)
        self.text(f"{dist} m", 320, 28, INK, self.font)
        self.text(f"Score {dist + rs.score}", 420, 28, INK, self.font)
        self.hud_rects = {}
        chips = [("shield", "Z", (255, 150, 60)), ("magnet", "X", (235, 70, 70)),
                 ("double", "C", (255, 210, 70)), ("mushroom", "V", (236, 75, 95))]
        for i, (pid, key, col) in enumerate(chips):
            r = pygame.Rect(546 + i * 78, 20, 70, 42)
            active = (pid == "shield" and rs.shield) or (pid == "magnet" and rs.magnet_t > 0) or (pid == "double" and rs.double_t > 0) or (pid == "mushroom" and rs.hearts < 3)
            pygame.draw.rect(scr, (70, 110, 90) if active else (40, 60, 96), r, border_radius=10)
            pygame.draw.circle(scr, col, (r.x + 16, r.centery), 9)
            if pid == "shield":
                label = "ON" if rs.shield else f"{key} x{self.extra['inventory'][pid]}"
            elif pid == "mushroom":
                label = f"{key} x{self.extra['inventory'][pid]}"
            else:
                left = rs.magnet_t if pid == "magnet" else rs.double_t
                label = f"{int(left) + 1}s" if left > 0 else f"{key} x{self.extra['inventory'][pid]}"
            self.text(label, r.x + 30, r.y + 11, INK, self.small)
            self.hud_rects["use_" + pid] = r
        for name, label, x in (("pause", "Pause", 868), ("shop", "Shop", 946)):
            r = pygame.Rect(x, 24, 70, 34)
            pygame.draw.rect(scr, (255, 203, 86) if name == "shop" else (104, 173, 255), r, border_radius=9)
            self.text(label, r.centerx, r.centery, BG, self.small, True)
            self.hud_rects[name] = r
        if rs.hint_t > 0:
            self.text("Jump: SPACE / UP    Slow down: LEFT    Speed up: RIGHT    Pause: P", WIDTH // 2, 660, (255, 255, 255), self.small, True)

    def draw_toasts(self):
        y = 86
        for message, color, _secs in self.toasts:
            w = self.small.size(message)[0] + 36
            self.panel((WIDTH // 2 - w // 2, y, w, 34), (26, 44, 78), 12)
            self.text(message, WIDTH // 2, y + 17, color, self.small, True)
            y += 40

    def draw_battle(self):
        b, scr = self.battle, self.screen
        scr.blit(self.snapshot, (0, 0))
        scr.blit(self.sprites["dim"], (0, 0))
        self.panel((90, 66, 860, 568), (30, 46, 72), 22)
        kind = b["kind"]
        accent = {"goomba": (200, 130, 70), "koopa": (80, 200, 100), "piranha": (230, 70, 80), "boss": GOLD, "block": (236, 110, 170)}[kind]
        pygame.draw.rect(scr, accent, (90, 66, 860, 10), border_radius=5)
        self.text(b["title"], WIDTH // 2, 112, accent, self.title, True)
        if b["total"] > 1:
            self.text("Boss power:", WIDTH // 2 - 70, 148, MUTED, self.small, True)
            for i in range(b["total"]):
                col = CORAL if i >= b["done"] else (70, 80, 100)
                pygame.draw.rect(scr, col, (WIDTH // 2 + 10 + i * 26, 138, 20, 20), border_radius=5)
        else:
            self.text("Answer correctly to win!", WIDTH // 2, 148, MUTED, self.small, True)
        tmp = self.surf(44, 58)
        self.draw_mario(tmp, 5, 2, self.outfit(), 0.0, True)
        scr.blit(self.blit_scaled(("mario", self.extra["equipped"]), tmp, 2.2), (120, 190))
        if kind == "block":
            blk = self.blit_scaled("qmath", self.sprites["qmath"], 2.4)
            scr.blit(blk, (WIDTH - 220, 200))
        else:
            spr = self.sprites["en"][(kind, 0, 0)]
            sc = {"goomba": 3.0, "koopa": 2.4, "piranha": 2.4, "boss": 1.3}[kind]
            big = self.blit_scaled(("en", kind), spr, sc)
            scr.blit(big, (WIDTH - 130 - big.get_width() // 2, 300 - big.get_height() + 10))
        q = b["q"]
        self.text(f"{q.get('subject','Maths')}  •  Hearts: {self.rs.hearts}/3",WIDTH//2,169,MINT if q.get("subject")=="Maths" else (144,206,255),self.small,True)
        y = 194
        for line in wrap_text(self.small, b["story"], 430):
            self.text(line, 520, y, INK, self.small, True)
            y += 24
        prompt = q["text"] + (" = ?" if q.get("subject") == "Maths" else "")
        for j,line in enumerate(wrap_text(self.font,prompt,760)):
            self.text(line,WIDTH//2,268+j*28,GOLD,self.font,True)
        self.battle_rects = {}
        for i, value in enumerate(b["options"]):
            r = pygame.Rect(240 + (i % 2) * 290, 330 + (i // 2) * 76, 270, 60)
            gone = i in b["elim"]
            pygame.draw.rect(scr, (46, 52, 66) if gone else (57, 87, 122), r, border_radius=14)
            self.text(f"{i + 1}     {value}", r.centerx, r.centery, (100, 108, 124) if gone else INK, self.font, True)
            self.battle_rects[f"opt{i}"] = r
        if b["feedback"]:
            fy = 480
            for line in wrap_text(self.small, b["feedback"], 760)[:2]:
                self.text(line, WIDTH // 2, fy, b["fb_color"], self.small, True)
                fy += 22
        inv = self.extra["inventory"]["fifty"]
        for name, label, x, w, col in (("hint", "HINT  (H)", 190, 190, GOLD), ("fifty", f"50:50 STAR x{inv}  (F)", 400, 240, MINT), ("run", "JUMP AWAY  (Esc)", 660, 210, BLUE)):
            r = pygame.Rect(x, 548, w, 46)
            pygame.draw.rect(scr, col, r, border_radius=14)
            self.text(label, r.centerx, r.centery, BG, self.small, True)
            self.battle_rects[name] = r
        self.text(f"Press 1, 2, 3 or 4 to answer. Each wrong choice costs a heart • {self.rs.hearts} left", WIDTH // 2, 612, MUTED, self.small, True)

    def draw_pause(self):
        scr = self.screen
        scr.blit(self.snapshot, (0, 0))
        scr.blit(self.sprites["dim"], (0, 0))
        self.panel((300, 96, 440, 554), (30, 46, 72), 22)
        self.text("PAUSED", WIDTH // 2, 168, GOLD, self.big, True)
        rs, st = self.rs, self.extra["stats"]
        self.text(f"This run: {int((rs.max_px - 90) / 60)} m     Best: {st['best_distance']} m", WIDTH // 2, 214, MUTED, self.small, True)
        self.pause_rects = {}
        items = [("resume", "RESUME  (P)", GOLD), ("shop", "SHOP", MINT), ("sound", "SOUND: OFF" if self.muted else "SOUND: ON", BLUE),
                 ("settings", "GRAPHICS SETTINGS", (180,190,255)), ("menu", "SAVE & MAIN MENU", CORAL)]
        for i, (name, label, col) in enumerate(items):
            r = pygame.Rect(340, 232 + i * 62, 360, 48)
            pygame.draw.rect(scr, col, r, border_radius=16)
            self.text(label, r.centerx, r.centery, BG, self.font, True)
            self.pause_rects[name] = r
        self.text("Your coins and progress are saved automatically.", WIDTH // 2, 570, MUTED, self.small, True)

    def draw_gameover(self):
        self.screen.blit(self.sprites["sky"],(0,0))
        for i,m in enumerate(self.sprites["mountains"]): self.screen.blit(m,(i*310-80,300))
        self.panel((170,92,700,520),(34,50,78),24)
        self.text("ADVENTURE COMPLETE!",WIDTH//2,142,GOLD,self.big,True)
        self.text("You used all three hearts. Great effort!",WIDTH//2,188,INK,self.font,True)
        s=self.end_summary or {"score":0,"coins":0,"distance":0,"answers":0,"correct":0,"best_streak":0}
        acc=100*s["correct"]/s["answers"] if s["answers"] else 0
        items=[("Score",s["score"]),("Coins collected",s["coins"]),("Distance",f"{s['distance']} m"),
               ("Answers right",f"{s['correct']}/{s['answers']}  ({acc:.0f}%)"),("Best answer streak",s["best_streak"])]
        for i,(label,value) in enumerate(items):
            y=242+i*47; self.panel((300,y,440,38),(47,70,102),10)
            self.text(label,320,y+7,MUTED,self.small); self.text(value,590,y+7,GOLD,self.font,False)
        self.button("PLAY AGAIN",(300,515,200,54),GOLD,BG)
        self.button("MAIN MENU",(540,515,200,54),MINT,BG)

    def draw_shop(self):
        scr = self.screen
        scr.fill(BG)
        self.draw_header("Shop: spend your coins on outfits and power-ups")
        self.text(f"Your coins: {self.total_coins()}", 860, 68, GOLD, self.font, True)
        self.shop_rects = []
        ex = self.extra
        self.text("OUTFITS", 40, 100, INK, self.small)
        for i, o in enumerate(OUTFITS):
            r = pygame.Rect(40 + i * 162, 126, 150, 232)
            self.panel(r, (35, 58, 77), 14)
            tmp = self.surf(44, 58)
            self.draw_mario(tmp, 5, 2, o, 0.0, True)
            scr.blit(tmp, (r.centerx - 22, r.y + 14))
            self.text(o["name"], r.centerx, r.y + 100, INK, self.small, True)
            owned, eq = o["id"] in ex["owned"], ex["equipped"] == o["id"]
            self.text("Free" if o["price"] == 0 else f"{o['price']} coins", r.centerx, r.y + 128, GOLD if not owned else MUTED, self.small, True)
            br = pygame.Rect(r.x + 12, r.bottom - 58, r.w - 24, 42)
            label, col = ("EQUIPPED", MINT) if eq else (("WEAR", BLUE) if owned else ("BUY", GOLD))
            pygame.draw.rect(scr, col, br, border_radius=11)
            self.text(label, br.centerx, br.centery, BG, self.small, True)
            self.shop_rects.append((br, ("outfit", o["id"])))
        self.text("POWER-UPS", 40, 376, INK, self.small)
        for i, p in enumerate(POWERUPS):
            r = pygame.Rect(40 + i * 196, 402, 184, 168)
            self.panel(r, (35, 58, 77), 14)
            self.text(p["name"], r.centerx, r.y + 22, INK, self.font, True)
            for k, line in enumerate(wrap_text(self.small, p["desc"], 164)):
                self.text(line, r.centerx, r.y + 56 + k * 20, MUTED, self.small, True)
            self.text(f"Have {ex['inventory'][p['id']]} • key {p['key']}", r.centerx, r.y + 100, MINT, self.small, True)
            br = pygame.Rect(r.x + 12, r.bottom - 52, r.w - 24, 40)
            pygame.draw.rect(scr, GOLD, br, border_radius=11)
            self.text(f"BUY  {p['price']} coins", br.centerx, br.centery, BG, self.small, True)
            self.shop_rects.append((br, ("power", p["id"])))
        if self.shop_msg:
            self.text(self.shop_msg, WIDTH // 2, 594, MINT, self.font, True)
        back = pygame.Rect(410, 622, 220, 52)
        pygame.draw.rect(scr, BLUE, back, border_radius=14)
        self.text("BACK  (Esc)", back.centerx, back.centery, BG, self.font, True)
        self.shop_rects.append((back, ("back", "")))

    def draw_achievements(self):
        scr = self.screen
        scr.fill(BG)
        self.draw_header("Achievements")
        got = self.extra["achievements"]
        self.text(f"{len(got)} / {len(ACHIEVEMENTS)} unlocked", 860, 68, GOLD, self.font, True)
        for i, (aid, name, desc, reward, _p) in enumerate(ACHIEVEMENTS):
            col, row = i // 8, i % 8
            r = pygame.Rect(40 + col * 480, 100 + row * 60, 460, 52)
            done = aid in got
            self.panel(r, (40, 80, 80) if done else (35, 48, 70), 12)
            pygame.draw.circle(scr, MINT if done else (80, 90, 110), (r.x + 26, r.centery), 12)
            if done:
                pygame.draw.lines(scr, BG, False, [(r.x + 20, r.centery), (r.x + 25, r.centery + 5), (r.x + 33, r.centery - 6)], 3)
            self.text(name, r.x + 52, r.y + 6, INK if done else MUTED, self.small)
            self.text(desc, r.x + 52, r.y + 28, MUTED, self.small)
            self.text(f"+{reward}", r.right - 14 - self.small.size(f"+{reward}")[0], r.y + 16, GOLD if done else MUTED, self.small)
        self.ach_back = pygame.Rect(410, 600, 220, 52)
        pygame.draw.rect(scr, BLUE, self.ach_back, border_radius=14)
        self.text("BACK  (Esc)", self.ach_back.centerx, self.ach_back.centery, BG, self.font, True)

    # ------------------------------------------------------- input
    def handle_escape(self):
        s = self.screen_name
        if s == "endless":
            self.open_pause()
        elif s == "battle":
            self.battle_run()
        elif s == "pause":
            self.screen_name = "endless"
        elif s == "shop":
            self.close_shop()
        elif s == "settings":
            self.screen_name = getattr(self, "settings_return", "home")
        else:
            self.screen_name = "home" if self.player else "login"

    def home_click(self, x, y):
        for name, r in self.home_rects.items():
            if not r.collidepoint(x, y):
                continue
            if name == "endless":
                self.start_endless()
            elif name == "classic":
                stage = min(self.player[2], 3)
                level = next((l for l in range(5) if (stage, l) not in self.done), 0)
                self.new_level(stage, level)
            elif name == "shop":
                self.open_shop("home")
            elif name == "achievements":
                self.screen_name = "achievements"
            elif name == "progress":
                self.screen_name = "progress"
            elif name == "how":
                self.screen_name = "how"
            elif name == "settings":
                self.open_settings()
            return

    def endless_key(self, e):
        s, k = self.screen_name, e.key
        if k == pygame.K_ESCAPE:
            return
        if s == "endless":
            if k in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                self.press_jump()
            elif k == pygame.K_z:
                self.use_powerup("shield")
            elif k == pygame.K_x:
                self.use_powerup("magnet")
            elif k == pygame.K_c:
                self.use_powerup("double")
            elif k == pygame.K_v:
                self.use_powerup("mushroom")
            elif k == pygame.K_p:
                self.open_pause()
            elif k == pygame.K_b:
                self.open_pause()
                self.open_shop("pause")
            elif k == pygame.K_m:
                self.muted = not self.muted
                self.gfx["effects"] = not self.muted
        elif s == "battle":
            if k in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                self.battle_answer(k - pygame.K_1)
            elif k == pygame.K_h:
                self.battle_hint()
            elif k == pygame.K_f:
                self.battle_fifty()
        elif s == "pause":
            if k in (pygame.K_p, pygame.K_RETURN, pygame.K_SPACE):
                self.screen_name = "endless"

    def endless_click(self, x, y):
        s = self.screen_name
        if s == "endless":
            for name, r in self.hud_rects.items():
                if r.collidepoint(x, y):
                    if name == "pause":
                        self.open_pause()
                    elif name == "shop":
                        self.open_pause()
                        self.open_shop("pause")
                    else:
                        self.use_powerup(name[4:])
                    return
        elif s == "battle":
            for name, r in self.battle_rects.items():
                if r.collidepoint(x, y):
                    if name.startswith("opt"):
                        self.battle_answer(int(name[3:]))
                    elif name == "hint":
                        self.battle_hint()
                    elif name == "fifty":
                        self.battle_fifty()
                    else:
                        self.battle_run()
                    return
        elif s == "pause":
            for name, r in self.pause_rects.items():
                if r.collidepoint(x, y):
                    if name == "resume":
                        self.screen_name = "endless"
                    elif name == "shop":
                        self.open_shop("pause")
                    elif name == "settings":
                        self.open_settings()
                    elif name == "sound":
                        self.muted = not self.muted
                        self.gfx["effects"] = not self.muted
                    else:
                        self.finish_endless("left_run")
                        self.rs, self.battle = None, None
                        self.screen_name = "home"
                    return
        elif s == "shop":
            for r, (kind, item) in self.shop_rects:
                if r.collidepoint(x, y):
                    if kind == "back":
                        self.close_shop()
                    else:
                        self.shop_buy(kind, item)
                    return
        elif s == "achievements":
            if self.ach_back.collidepoint(x, y):
                self.screen_name = "home"
        elif s == "settings":
            self.settings_click(x, y)

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 16.667, 3.0)
            mouse = pygame.mouse.get_pos()
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    if self.rs is not None and self.run_session_id is not None: self.finish_endless("quit")
                    self.sync_run_stats(); self.flush_pending(); self.db.close(); pygame.quit(); return
                if e.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.window=pygame.display.set_mode(e.size,pygame.RESIZABLE)
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_F11:
                        self.set_fullscreen()
                        continue
                    if e.key == pygame.K_ESCAPE:
                        self.handle_escape()
                    if self.screen_name == "login":
                        if e.key == pygame.K_TAB: self.focus = "name" if self.focus=="email" else "email"
                        elif e.key == pygame.K_RETURN: self.login()
                        elif e.key == pygame.K_BACKSPACE:
                            if self.focus=="email": self.email_input=self.email_input[:-1]
                            else: self.name_input=self.name_input[:-1]
                        elif e.unicode.isprintable():
                            if self.focus=="email": self.email_input+=e.unicode
                            else: self.name_input+=e.unicode
                    elif self.screen_name == "question":
                        if e.key == pygame.K_h: self.hint()
                        if e.key in [pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4]: self.record(self.option_values[e.key-pygame.K_1])
                    elif self.screen_name in ENDLESS_SCREENS:
                        self.endless_key(e)
                    elif self.screen_name == "settings" and e.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                        self.screen_name = getattr(self, "settings_return", "home")
                    elif self.screen_name == "gameover" and e.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.start_endless()
                    elif self.screen_name == "platformer" and e.key in [pygame.K_SPACE, pygame.K_UP, pygame.K_w]:
                        if self.grounded:
                            self.player_vy = -13.2
                            self.grounded = False
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    x,y=self.logical_mouse(e.pos)
                    if self.screen_name == "login":
                        if 300<=x<=740 and 354<=y<=402: self.focus="email"
                        elif 300<=x<=740 and 441<=y<=489: self.focus="name"
                        elif 370<=x<=670 and 510<=y<=562: self.login()
                    elif self.screen_name == "home":
                        self.home_click(x, y)
                    elif self.screen_name == "question":
                        if 240<=x<=400 and 565<=y<=607: self.hint()
                        elif 640<=x<=840 and 565<=y<=607: self.screen_name="home"
                        else:
                            for i in range(4):
                                rect=pygame.Rect(270+(i%2)*260,365+(i//2)*76,230,58)
                                if rect.collidepoint(x,y): self.record(self.option_values[i])
                    elif self.screen_name == "success":
                        if 410<=x<=630 and 590<=y<=636: self.screen_name="home"
                        elif self.level<4 and 370<=x<=670 and 410<=y<=468: self.new_level(self.stage,self.level+1)
                        elif self.level==4 and 300<=x<=740 and 490<=y<=558:
                            if self.stage<3: self.new_level(self.stage+1,0)
                            else: self.screen_name="finalboss"
                    elif self.screen_name == "progress":
                        if 246<=x<=496 and 625<=y<=671:
                            path=export_csv(self.db,self.email); self.feedback=f"Saved: {path}"
                        elif 544<=x<=764 and 625<=y<=671: self.screen_name="home"
                    elif self.screen_name == "how" and 425<=x<=615 and 565<=y<=613: self.screen_name="home"
                    elif self.screen_name == "finalboss": self.screen_name="home"
                    elif self.screen_name in ENDLESS_SCREENS: self.endless_click(x, y)
                    elif self.screen_name == "settings": self.settings_click(x, y)
                    elif self.screen_name == "gameover":
                        if 300<=x<=500 and 515<=y<=569: self.start_endless()
                        elif 540<=x<=740 and 515<=y<=569:
                            self.rs=None; self.screen_name="home"
            self.update_visuals(dt)
            if self.screen_name=="platformer":
                self.update_platformer()
                self.draw_platformer()
            elif self.screen_name=="endless":
                self.update_endless(dt)
                if self.screen_name=="endless": self.draw_endless()
                elif self.screen_name=="battle": self.draw_battle()
                else: self.draw_pause()
            elif self.screen_name=="battle": self.draw_battle()
            elif self.screen_name=="pause": self.draw_pause()
            elif self.screen_name=="shop": self.draw_shop()
            elif self.screen_name=="achievements": self.draw_achievements()
            elif self.screen_name=="settings": self.draw_settings()
            elif self.screen_name=="gameover": self.draw_gameover()
            elif self.screen_name=="login": self.draw_login()
            elif self.screen_name=="home": self.draw_home()
            elif self.screen_name=="question": self.draw_question()
            elif self.screen_name=="success": self.draw_success()
            elif self.screen_name=="progress":
                self.draw_progress()
                if self.feedback: self.text(self.feedback, WIDTH//2, 660, MINT, self.small, True)
            elif self.screen_name=="how": self.draw_how()
            elif self.screen_name=="finalboss":
                self.screen.fill(BG); self.draw_header("The Number Master awaits")
                self.panel((150,150,740,400)); self.text("THE CRYSTALS ARE HOME!",WIDTH//2,250,GOLD,self.big,True)
                self.text("You are a true Math Quest champion.",WIDTH//2,330,INK,self.title,True)
                self.text("Keep practising to make your skills shine brighter.",WIDTH//2,385,MUTED,self.font,True)
                self.button("RETURN TO MAP",(390,470,260,55),GOLD,BG)
            if self.toasts:
                self.toasts = [[m, c, s - dt / 60.0] for m, c, s in self.toasts if s > 0]
                self.draw_toasts()
            self.present()


if __name__ == "__main__":
    try:
        Game().run()
    except Exception as exc:
        print("Math Quest could not start:", exc)
        print("Install dependencies with: py -m pip install -r requirements.txt")
        sys.exit(1)
