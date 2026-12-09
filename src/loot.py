"""Loot: procedurally grown augmentations and loose building blocks in the world."""

from __future__ import annotations

import math
import random
from collections.abc import Collection
from dataclasses import dataclass

from src.flask import CAPACITY, Flask
from src.materials import AIR, STOPS_PROJECTILE
from src.perks import PERK_BY_KEY
from src.spells import BLOCKS, CATALOG, Block, Category
from src.wand import WandSpec
from src.world import World

ITEM_GRAVITY = 400.0
ITEM_BOUNCE = 0.35
ITEM_DRAG = 0.8  # per second in the air
ITEM_FRICTION = 0.6  # sideways speed kept per touch of the ground
PICKUP_RANGE = 26.0  # px between player centre and item (generous, like Noita)

ADJECTIVES = (
    "Geliehene", "Verbotene", "Wackelige", "Notdürftige", "Selbstgebaute", "Überladene",
    "Verfluchte", "Rostige", "Klebrige", "Leise", "Beleidigte", "Experimentelle",
)  # fmt: skip
NOUNS = (
    "Kanone", "Strahlenpistole", "Spritze", "Pumpe", "Schleuder", "Röhre", "Puste",
    "Knarre", "Apparatur", "Zwille", "Heizdecke", "Gießkanne",
)  # fmt: skip

# How often each category shows up as loose loot / inside generated wands.
CATEGORY_WEIGHTS = {
    Category.FORM: 4.0,
    Category.MODIFIER: 3.0,
    Category.PAYLOAD: 2.5,
    Category.TRIGGER: 1.5,
}


KNOWN_BONUS = 2.5  # blocks from the Kodex are this much likelier in the shop
# "Immer wirkend" (plan "Verbesserungen" 2026-12): chance per wand level, picked from a
# hand-made list (no nukes, no "Zauber zu ...")
ALWAYS_CAST_CHANCE: dict[int, float] = {1: 0.0, 2: 0.10, 3: 0.20, 4: 0.20, 5: 0.30, 6: 0.30}
ALWAYS_CAST_POOL: tuple[str, ...] = (
    "zielsuche", "brandbeschleuniger", "abprall", "sprengkraft", "beschleunigung",
    "glutspur", "mikrofunke", "funke_ausloeser", "kurzsucher", "nachbrennen", "spirale",
)  # fmt: skip
ALWAYS_CAST_PRICE = 40  # gold per built-in block


def roll_always_cast(rng: random.Random, level: int) -> tuple[str, ...]:
    """Zero, one or (rarely, deep down) two "Immer wirkend" blocks for a new wand."""
    chance = ALWAYS_CAST_CHANCE.get(max(1, min(6, level)), 0.30)
    if rng.random() >= chance:
        return ()
    pool = [key for key in ALWAYS_CAST_POOL if key in CATALOG and key not in EXCLUDED_BLOCKS]
    if not pool:
        return ()
    count = 2 if level >= 5 and rng.random() < 0.25 else 1
    return tuple(rng.sample(pool, min(count, len(pool))))
RARE_DEPTH_BONUS = 0.6  # tier-3 blocks gain this much weight per level beyond the first
WAND_GROWTH = 0.6  # a found wand's stat budget grows by this share per level


# Blocks loot and shops must not offer: the player's black list and what the player has
# thrown away this run (playtest 2026-12). Set by the run (see Run.sync_excluded_blocks).
EXCLUDED_BLOCKS: frozenset[str] = frozenset()


def set_excluded_blocks(keys: Collection[str]) -> None:
    global EXCLUDED_BLOCKS
    EXCLUDED_BLOCKS = frozenset(keys)


def random_block(
    rng: random.Random,
    category: Category | None = None,
    favoured: Collection[str] = (),
    level: int = 1,
) -> str:
    """Pick a block key, weighted by category; ``favoured`` blocks come up more often.

    Rare (tier 3) blocks get likelier the deeper the ``level``. Excluded blocks
    (``EXCLUDED_BLOCKS``) only come up if nothing else of the category is left.
    """
    pool = [b for b in BLOCKS if (category is None or b.category is category) and not b.retired]
    allowed = [b for b in pool if b.key not in EXCLUDED_BLOCKS]
    pool = allowed or pool
    rare_factor = 1 + RARE_DEPTH_BONUS * (max(1, level) - 1)
    weights = [
        CATEGORY_WEIGHTS[b.category]
        * b.rarity
        * (KNOWN_BONUS if b.key in favoured else 1.0)
        * (rare_factor if b.rarity_tier == 3 else 1.0)
        for b in pool
    ]
    return rng.choices(pool, weights)[0].key


def generate_wand(rng: random.Random, level: int = 1) -> WandSpec:
    """Grow a random augmentation. Deeper levels give bigger, stronger wands.

    Stats trade off against each other like in Noita: lots of slots or a short
    recharge are paid for with less mana or a slower cast.
    """
    level = max(1, level)
    # Noita's wands grow a lot from tier to tier; ours did by 35 % per level, which nobody
    # noticed (playtest 2026-12-05). Now a level-6 wand has about four times the mana.
    capacity = min(16, rng.randint(2, 4) + rng.randint(level // 2, level + 1))
    casts = 2 if rng.random() < 0.10 + 0.07 * level else 1
    if level >= 5 and rng.random() < 0.15 * (level - 4):
        casts = 3
    shuffle = rng.random() < max(0.15, 0.65 - 0.1 * level)
    budget = 1.0 + WAND_GROWTH * (level - 1)
    roll = rng.random()  # where the budget goes: mana vs. speed
    mana_max = round((100 + 150 * roll) * budget)
    mana_regen = round((30 + 50 * rng.random()) * budget)
    cast_delay = round(max(0.03, (0.35 - 0.25 * (1 - roll)) / budget + rng.uniform(-0.05, 0.05)), 2)
    recharge = round(max(0.1, rng.uniform(0.3, 1.2) / budget + 0.04 * capacity), 2)
    if shuffle:  # shuffling wands are compensated with better stats
        mana_regen = round(mana_regen * 1.2)
        recharge = round(recharge * 0.8, 2)

    filled = rng.randint(1, max(1, capacity - 1))
    keys = [random_block(rng, Category.FORM, level=level)]
    keys += [random_block(rng, level=level) for _ in range(filled - 1)]
    rng.shuffle(keys)
    # a wand can always afford its own most expensive block (big spells cost up to 250)
    mana_max = max(mana_max, round(1.3 * max(CATALOG[key].mana for key in keys)))
    # ... and one full round of all of them (expensive protocols are useless otherwise)
    mana_max = max(mana_max, round(sum(CATALOG[key].mana for key in keys)))
    name = f"{rng.choice(ADJECTIVES)} {rng.choice(NOUNS)}"
    always_cast = roll_always_cast(rng, level)
    return WandSpec(
        name,
        tuple(keys),
        mana_max=mana_max,
        mana_regen=mana_regen,
        cast_delay=cast_delay,
        recharge=recharge,
        spread=round(rng.uniform(0.0, 0.12), 3),
        casts=casts,
        shuffle=shuffle,
        capacity=capacity,
        always_cast=always_cast,
    )


@dataclass
class Pickup:
    """An item lying in the world: either a wand or a single block."""

    x: float
    y: float
    wand: WandSpec | None = None
    block: str | None = None
    pearls: int = 0  # blood pearls (currency), collected on touch
    perk: str | None = None  # a perk offered at the sanctum altar
    flask: Flask | None = None
    heart: int = 0  # >0: a "Herzklumpen" that raises maximum health by this much
    cocoon: bool = False  # a brood cocoon: opening it spills loot
    eye: bool = False  # an Urauge, the hidden treasure of a depth
    reroll: bool | int = False  # the sanctum's "Neuwürfeln" growth: new perk choices for pearls
    portal: bool = False  # the mirror portal: leads into the mirror world
    kind: str = ""  # unified pickup kind (Contract V11, Card A05)
    item_key: str = ""  # sub-key for sample/block/perk/stamp (Contract V11, Card A05)
    amount: int = 0  # quantity or gold/HP value (Contract V11, Card A05)
    seen: bool = False  # the player has had it in sight (hidden items are not drawn)
    rejected: bool = False  # the player had it and put it down: Klonita leaves it alone
    price: int = 0  # >0: shop item that must be bought
    floating: bool = False  # shop items and perks hover in place
    vy: float = 0.0
    vx: float = 0.0  # thrown about by blasts and kicks
    age: float = 0.0

    def __post_init__(self) -> None:
        """Synchronize legacy fields with unified pickup fields."""
        # If kind is set, synchronize legacy fields to match
        if self.kind == "wand":
            self.wand = None
        elif self.kind == "block":
            self.block = self.item_key
        elif self.kind == "pearls":
            self.pearls = self.amount
        elif self.kind == "sample":
            # For samples, we don't set legacy fields since they're not used
            pass
        elif self.kind == "perk":
            self.perk = self.item_key
        elif self.kind == "flask":
            self.flask = None  # We don't have enough info to reconstruct flask
        elif self.kind == "heart" or self.kind == "life_capsule":
            self.heart = self.amount
        elif self.kind == "cocoon":
            self.cocoon = True
        elif self.kind == "eye":
            self.eye = True
        elif self.kind == "reroll":
            self.reroll = self.amount
        elif self.kind == "portal":
            self.portal = True
        elif self.kind == "gold":
            # Gold doesn't have legacy fields, so we just set amount
            pass
        elif self.kind == "memory_shard":
            # Memory shards don't have legacy fields
            pass
        elif self.kind == "blueprint_shard":
            # Blueprint shards don't have legacy fields
            pass
        elif self.kind == "crate":
            # Crates don't have legacy fields
            pass
        elif self.kind == "badge":
            # Badges don't have legacy fields
            pass
        elif self.kind == "formular_stempel":
            # Formular stempel doesn't have legacy fields
            pass

        # If legacy fields are set, synchronize to unified fields
        if self.wand is not None:
            self.kind = "wand"
            self.item_key = ""
            self.amount = 1
        elif self.block is not None:
            self.kind = "block"
            self.item_key = self.block
            self.amount = 1
        elif self.pearls > 0:
            self.kind = "pearls"
            self.item_key = ""
            self.amount = self.pearls
        elif self.perk is not None:
            self.kind = "perk"
            self.item_key = self.perk
            self.amount = 1
        elif self.flask is not None:
            self.kind = "flask"
            self.item_key = ""
            self.amount = 1
        elif self.heart > 0:
            self.kind = "heart"
            self.item_key = ""
            self.amount = self.heart
        elif self.cocoon:
            self.kind = "cocoon"
            self.item_key = ""
            self.amount = 1
        elif self.eye:
            self.kind = "eye"
            self.item_key = ""
            self.amount = 1
        elif self.reroll:
            self.kind = "reroll"
            self.item_key = ""
            self.amount = self.reroll if isinstance(self.reroll, int) else 1
        elif self.portal:
            self.kind = "portal"
            self.amount = 1  # item_key stays: "headquarters" marks the way to the true ending

    @property
    def label_de(self) -> str:
        if self.perk is not None:
            perk = PERK_BY_KEY[self.perk]
            return f"Perk: {perk.name_de} - {perk.description_de}"
        if self.pearls:
            return f"{self.pearls} Gold"
        if self.wand is not None:
            return f"Augmentation: {self.wand.name_de}"
        if self.flask is not None:
            return self.flask.label_de
        if self.heart:
            return f"Herzklumpen (+{self.heart} max. Leben)"
        if self.cocoon:
            return "Brutkokon (öffnen)"
        if self.eye:
            return "Urauge"
        if self.reroll:
            return "Neue Perks würfeln"
        if self.portal:
            return "Weltenportal: in die nächste Parallelwelt (härter, reichere Beute)"
        if self.block is None or self.block not in CATALOG:
            return _kind_label(self)  # gold, samples & co. have no block (Contract V11)
        block: Block = CATALOG[self.block]
        if block.name_de.startswith(f"{block.category.value}:"):
            return block.name_de  # "Zünder: Ansteckung", not "Zünder: Zünder: Ansteckung"
        return f"{block.category.value}: {block.name_de}"

    def update(self, world: World, dt: float) -> None:
        """Fall until resting on something solid (items float on liquids)."""
        self.age += dt
        if self.floating:
            return
        if self.vx:
            steps = int(abs(self.vx * dt)) + 1
            for _ in range(steps):
                nx = self.x + self.vx * dt / steps
                if STOPS_PROJECTILE[world.get(int(nx), int(self.y) - 1)]:
                    self.vx = -self.vx * ITEM_BOUNCE  # off the wall
                    break
                self.x = nx
            self.vx *= max(0.0, 1.0 - ITEM_DRAG * dt)
            if abs(self.vx) < 3:
                self.vx = 0.0
        self.vy = min(self.vy + ITEM_GRAVITY * dt, 300.0)
        steps = int(abs(self.vy * dt)) + 1
        for _ in range(steps):
            ny = self.y + self.vy * dt / steps
            if STOPS_PROJECTILE[world.get(int(self.x), int(ny))]:
                if self.vy > 80:  # a little bounce, then it lies still
                    self.vy = -self.vy * ITEM_BOUNCE
                else:
                    self.vy = 0.0
                    self.vx *= ITEM_FRICTION
                return
            self.y = ny


def nearest_pickup(pickups: list[Pickup], x: float, y: float) -> Pickup | None:
    """Closest item that needs a key press (pearls are collected automatically)."""
    best, best_distance = None, PICKUP_RANGE
    for item in pickups:
        if item.pearls:
            continue
        distance = math.hypot(item.x - x, item.y - y)
        if distance <= best_distance:
            best, best_distance = item, distance
    return best


HEART_BONUS = 20


def cocoon_loot(rng: random.Random, x: float, y: float, level: int) -> list[Pickup]:
    """What spills out of an opened brood cocoon."""
    items = [Pickup(x, y, pearls=rng.randint(15, 40) * level)]
    for _ in range(rng.randint(1, 3)):
        roll = rng.random()
        if roll < 0.15:
            items.append(Pickup(x, y, wand=generate_wand(rng, level + 1)))
        elif roll < 0.35:
            items.append(Pickup(x, y, flask=random_flask(rng)))
        elif roll < 0.45:
            items.append(Pickup(x, y, heart=HEART_BONUS))
        else:
            items.append(Pickup(x, y, block=random_block(rng, level=level)))
    for item in items:
        item.vy = -rng.uniform(80, 160)  # spills upwards a little
        item.x += rng.uniform(-8, 8)
    return items


# Flask contents by material key (a universe without the material pours its stand-in).
FLASK_CONTENTS = (
    ("blood", 2),
    ("acid", 2),
    ("tallow", 2),
    ("mucus", 1),
    ("pus", 1),
    ("magma", 1),
    (None, 2),
)


def random_flask(rng: random.Random) -> Flask:
    """A flask found in the caves: usually filled, sometimes empty."""
    material = rng.choices([m for m, _ in FLASK_CONTENTS], [w for _, w in FLASK_CONTENTS])[0]
    if material is None:
        return Flask()
    return Flask(material, rng.randint(CAPACITY // 2, CAPACITY))


def place_loot(
    world: World,
    rng: random.Random,
    avoid: tuple[int, int],
    wands: int,
    blocks: int,
    level: int = 1,
    safe_radius: float = 60,
    flasks: int = 0,
    hearts: int = 0,
    cocoons: int = 0,
) -> list[Pickup]:
    """Scatter loot on cave floors. One block always lies next to the spawn."""
    items: list[Pickup] = [Pickup(avoid[0] + 18, avoid[1], block=random_block(rng, Category.FORM))]
    wanted = [
        ("wand", wands), ("block", blocks), ("flask", flasks), ("heart", hearts),
        ("cocoon", cocoons),
    ]  # fmt: skip
    for kind, count in wanted:
        placed = 0
        for _attempt in range(count * 60):
            if placed >= count:
                break
            x = rng.randint(20, world.width - 20)
            y = rng.randint(20, world.height - 20)
            if world.get(x, y) != AIR or math.hypot(x - avoid[0], y - avoid[1]) < safe_radius:
                continue
            while world.get(x, y + 1) == AIR and y < world.height - 3:
                y += 1
            if kind == "wand":
                items.append(Pickup(x, y, wand=generate_wand(rng, level)))
            elif kind == "flask":
                items.append(Pickup(x, y, flask=random_flask(rng)))
            elif kind == "heart":
                items.append(Pickup(x, y, heart=HEART_BONUS))
            elif kind == "cocoon":
                items.append(Pickup(x, y, cocoon=True))
            else:
                items.append(Pickup(x, y, block=random_block(rng, level=level)))
            placed += 1
    return items


BLOCK_PRICES = {
    Category.FORM: 60,
    Category.MODIFIER: 50,
    Category.PAYLOAD: 45,
    Category.TRIGGER: 80,
}


def block_price(key: str, level: int) -> int:
    return round(BLOCK_PRICES[CATALOG[key].category] * (1 + 0.25 * (level - 1)))


def wand_price(level: int, spec: WandSpec | None = None) -> int:
    extra = ALWAYS_CAST_PRICE * len(spec.always_cast) if spec is not None else 0
    return 160 + 70 * (level - 1) + extra


def scatter_pearls(
    world: World, rng: random.Random, avoid: tuple[int, int], piles: int
) -> list[Pickup]:
    """Small piles of blood pearls lying on cave floors."""
    items: list[Pickup] = []
    for _attempt in range(piles * 60):
        if len(items) >= piles:
            break
        x = rng.randint(20, world.width - 20)
        y = rng.randint(20, world.height - 20)
        if world.get(x, y) != AIR or math.hypot(x - avoid[0], y - avoid[1]) < 40:
            continue
        items.append(Pickup(x, y, pearls=rng.randint(8, 25)))
    return items


def pickup_sprite_key(pickup: Pickup) -> str:
    """Return the canonical sprite key in gegenstaende/ for pickup (Card A05)."""
    if pickup.kind == "wand":
        return "waffe"
    elif pickup.kind == "block":
        return "modul"
    elif pickup.kind == "pearls":
        return "gold_muenze"
    elif pickup.kind == "gold":
        # Determine gold sprite based on amount
        if pickup.amount < 10:
            return "gold_muenze"
        elif pickup.amount < 30:
            return "gold_haufen_s"
        elif pickup.amount < 60:
            return "gold_haufen_m"
        else:
            return "gold_haufen_l"
    elif pickup.kind == "sample":
        # Return the sample key directly
        return pickup.item_key
    elif pickup.kind == "perk":
        return "experiment"
    elif pickup.kind == "flask":
        if pickup.flask is not None and pickup.flask.empty:
            return "kolben_leer"
        else:
            return "kolben_voll"
    elif pickup.kind == "heart" or pickup.kind == "life_capsule":
        return "lebenskapsel"
    elif pickup.kind == "cocoon":
        return "kokon"
    elif pickup.kind == "eye":
        return "auge"
    elif pickup.kind == "reroll":
        return "wuerfel"
    elif pickup.kind == "portal":
        return "wackelportal"
    elif pickup.kind == "memory_shard":
        return "erinnerungssplitter"
    elif pickup.kind == "blueprint_shard":
        return "bauplan_splitter"
    elif pickup.kind == "crate":
        return "fundkiste"
    elif pickup.kind == "badge":
        return "dienstausweis"
    elif pickup.kind in ("formular_stempel", "form_stamp"):
        # Return the formular stamp sprite key
        return "formular_stempel"
    else:
        # Default case - if no kind is set, try to determine from legacy fields
        if pickup.wand is not None:
            return "waffe"
        elif pickup.block is not None:
            return "modul"
        elif pickup.pearls > 0:
            return "gold_muenze"
        elif pickup.perk is not None:
            return "experiment"
        elif pickup.flask is not None:
            if pickup.flask.empty:
                return "kolben_leer"
            else:
                return "kolben_voll"
        elif pickup.heart > 0:
            return "lebenskapsel"
        elif pickup.cocoon:
            return "kokon"
        elif pickup.eye:
            return "auge"
        elif pickup.reroll:
            return "wuerfel"
        elif pickup.portal:
            return "wackelportal"
        # If no legacy field is set, return a default
        return "gold_muenze"

KIND_LABELS_DE: dict[str, str] = {
    "life_capsule": "Lebenskapsel",
    "memory_shard": "Erinnerungssplitter",
    "blueprint_shard": "Bauplan-Splitter",
    "crate": "Kiste",
    "badge": "Abzeichen",
    "formular_stempel": "Formularstempel",
    "form_stamp": "Formular B-38 (E: stempeln)",
}


def _kind_label(item: Pickup) -> str:
    """German label of a pickup that is not a block (gold, samples and the other V11 kinds)."""
    if item.kind == "gold":
        return f"{item.amount} Gold"
    if item.kind == "sample":
        from src.samples import SAMPLES

        sample = SAMPLES.get(item.item_key)
        name = sample.name if sample is not None else item.item_key
        return f"Probe: {name}" + (f" ×{item.amount}" if item.amount > 1 else "")
    return KIND_LABELS_DE.get(item.kind, item.kind or item.item_key or "Gegenstand")

