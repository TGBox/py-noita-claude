"""Wands: decks of building blocks that are drawn in order when casting.

Casting draws blocks until a form (projectile) completes a group; a wand with
``casts > 1`` draws several groups per cast. Modifiers and payloads drawn on the
way apply to that form; a trigger makes the *next* group the projectile's payload;
a multicast block draws several groups at once. Blocks the wand cannot pay for are
skipped. When the deck runs out, the wand recharges (and reshuffles if it is a
shuffling wand). Every block is drawn at most once per cast, so no deck can loop
forever.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from functools import lru_cache

from src.spells import CATALOG, Block, Category

MULTICAST_SPREAD = 0.14  # radians between the shots of one multicast
SPLIT_SPREAD = 0.06  # radians between cloned shots of a splitter
MAX_RECURSION_DEPTH = 8
MAX_SHOTS_PER_CAST = 24
MAX_ALWAYS_CAST = 2
STATIC_SPEED = 60.0  # forms this slow (or mines) count as "static" for Protocol Sigma


def is_static_form(block: Block) -> bool:
    """Mines and slow forms count as "static" for Protocol Sigma."""
    return block.category is Category.FORM and (block.mine or block.speed <= STATIC_SPEED)


@dataclass(frozen=True)
class WandSpec:
    """Static description of a wand (an augmentation)."""

    name_de: str
    blocks: tuple[str, ...] | int = ()
    mana_max: float = 150.0
    mana_regen: float = 50.0  # per second
    cast_delay: float = 0.15  # seconds between casts
    recharge: float = 0.5  # seconds after the deck ran out
    spread: float = 0.03  # random aim deviation in radians
    casts: int = 1  # groups drawn per cast ("Zauber pro Wurf")
    shuffle: bool = False  # reshuffle the deck on every recharge
    capacity: int = 0  # number of slots; 0 means exactly as many as blocks
    # "Immer wirkend": blocks built into the wand that go off with every cast, without
    # flux or charges; they cannot be taken out (plan "Verbesserungen" 2026-12)
    always_cast: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        # saved games give lists; deleted blocks drop out instead of breaking the load
        keys = tuple(key for key in self.always_cast if key in CATALOG)
        object.__setattr__(self, "always_cast", keys[:MAX_ALWAYS_CAST])
        if isinstance(self.blocks, int):
            if not self.capacity:
                object.__setattr__(self, "capacity", self.blocks)
            object.__setattr__(self, "blocks", ())


@dataclass
class Shot:
    """One projectile to spawn, with the blocks that shape it and its payload."""

    form: Block
    modifiers: tuple[Block, ...] = ()
    children: list[Shot] = field(default_factory=list)
    angle_offset: float = 0.0
    damage_scale: float = 1.0


PRESETS: tuple[WandSpec, ...] = (
    WandSpec(
        "Cloitas Funkenpistole",
        ("beschleunigung", "funke", "funke", "funke"),
        mana_max=120, mana_regen=60, cast_delay=0.08, recharge=0.35,
    ),
    WandSpec(
        "Der Matschwerfer",
        ("fuellung_wasser", "gallenblase", "sekret_feuer", "klumpen"),
        mana_max=200, mana_regen=50, cast_delay=0.2, recharge=0.6,
    ),
    WandSpec(
        "Die Nadelapparatur",
        ("nerv_aufprall", "nadel", "doppel", "sekret_saeure", "klumpen", "sekret_saeure", "klumpen"),
        mana_max=200, mana_regen=45, cast_delay=0.15, recharge=0.8,
    ),
    WandSpec(
        "Die Dampfschleuder",
        ("zielsuche", "nerv_zeit", "funke", "doppel", "fuellung_dampf", "klumpen", "sekret_feuer", "funke"),
        mana_max=250, mana_regen=55, cast_delay=0.25, recharge=1.0,
    ),
)  # fmt: skip


class _Draw:
    """Draws blocks from a deck for one cast and adds up their cost."""

    def __init__(
        self,
        blocks: tuple[Block, ...],
        order: list[int],
        start: int,
        mana: float,
        charges: list[int] | None = None,
        other_wands: Sequence[Wand] = (),
        rng: random.Random | None = None,
    ) -> None:
        self.blocks = blocks
        self.charges = charges or [0] * len(blocks)
        self.used: list[int] = []  # indices of drawn blocks with limited charges
        self.order = order
        self.index = start
        self.available = mana
        self.drawn = 0
        self.draw_count = 0
        self.mana = 0.0
        self.delay = 0.0
        self.recharge = 0.0  # recharge time added by blocks (negative = faster)
        self.wrapped = False
        self.unlimited = False  # perk: limited blocks never run out
        self.free_charge = False  # an "endless" block waits for the next limited form
        self.other_wands = other_wands
        self.rng = rng or random.Random()
        self.recursion_depth = 0
        self.cutoff_triggered = False

    def next(self) -> Block | None:
        """Draw the next affordable block; unaffordable ones are skipped."""
        while self.drawn < len(self.blocks):
            if self.index >= len(self.blocks):
                if self.wrapped:
                    return None
                self.wrapped = True
                self.index = 0
            position = self.order[self.index]
            block = self.blocks[position]
            self.index += 1
            self.drawn += 1
            self.draw_count += 1
            if self.mana + block.mana > self.available:
                continue
            if block.uses and (block.always_limited or not self.unlimited):
                if self.free_charge and block.category is Category.FORM and not block.always_limited:
                    self.free_charge = False  # paid for by the endless core
                elif self.charges[position] <= 0:
                    continue  # used up until the next sanctum
                else:
                    self.charges[position] -= 1
                    self.used.append(position)
            if block.endless:
                self.free_charge = True
            self.mana += block.mana
            self.delay += block.cast_delay
            self.recharge += block.recharge_bonus
            return block
        return None

    def group(self, inherited: tuple[Block, ...] = (), depth: int = 0) -> list[Shot]:
        """Draw until a form completes a group; returns its shot(s)."""
        if depth > MAX_RECURSION_DEPTH:
            self.cutoff_triggered = True
            return []
        self.recursion_depth = max(self.recursion_depth, depth)
        modifiers = list(inherited)
        while (block := self.next()) is not None:
            if block.category is Category.FORM:
                # a trigger block before it, or a trigger built into the form itself
                has_trigger = block.trigger is not None or any(
                    m.category is Category.TRIGGER for m in modifiers
                )
                # a payload sits one level deeper, so endless trigger chains stop in time
                children = self.group(depth=depth + 1) if has_trigger else []
                return [Shot(block, tuple(modifiers), children)]
            if block.copy_protocol:
                if block.copy_protocol == "mu":
                    modifiers.extend(self._gather_mu_modifiers())
                    continue
                copied = self._apply_protocol(block, modifiers, depth)
                if copied or self.cutoff_triggered:
                    return copied
                continue  # nothing to copy (Zeta without a second wand, ...): draw on
            if block.split_count > 0:
                return self._apply_split(block, modifiers, depth)
            if block.multicast:
                shots: list[Shot] = []
                spread = block.formation or MULTICAST_SPREAD
                # wide formations (circle, front and back) start straight ahead; narrow ones
                # are centred on the aim
                centred = spread * block.multicast < 3.0
                pattern: list[Shot] = []  # the first group, to repeat when the deck runs dry
                for index in range(block.multicast):
                    shift = (block.multicast - 1) / 2 if centred else 0.0
                    offset = (index - shift) * spread
                    drawn = (
                        []
                        if block.divide and pattern
                        else self.group(tuple(modifiers), depth=depth)
                    )
                    if not drawn and pattern:
                        # nothing else to draw (one strong spell with many mutations): a
                        # multicast then fires that group again, for its mana once more
                        drawn = self._repeat(pattern)
                    if not pattern:
                        pattern = [replace(shot) for shot in drawn]
                    for shot in drawn:
                        shot.angle_offset += offset
                        shots.append(shot)
                return shots[:MAX_SHOTS_PER_CAST]
            modifiers.append(block)
        return []

    def _gather_mu_modifiers(self) -> list[Block]:
        """Collect all plain modifiers/payloads in the wand for Protocol Mu."""
        return [
            b
            for b in self.blocks
            if b.category in (Category.MODIFIER, Category.PAYLOAD)
            and not b.copy_protocol
            and not b.split_count
            and not b.multicast
        ]

    def _eval_block_free(
        self, block: Block, modifiers: list[Block], depth: int
    ) -> list[Shot]:
        """Evaluate a copied block at depth without consuming target charges."""
        if depth > MAX_RECURSION_DEPTH:
            self.cutoff_triggered = True
            return []
        self.recursion_depth = max(self.recursion_depth, depth)
        if block.category is Category.FORM:
            return [Shot(block, tuple(modifiers), [])]
        if block.copy_protocol:
            if block.copy_protocol == "mu":
                return []
            return self._apply_protocol(block, modifiers, depth)
        if not block.split_count and not block.multicast:
            # a copied modifier, payload or trigger works on the next drawn form, as in Noita
            return self.group((*modifiers, block), depth)
        if block.split_count > 0:
            limit = min(MAX_RECURSION_DEPTH, block.split_max_depth or MAX_RECURSION_DEPTH)
            if depth + 1 > limit:
                self.cutoff_triggered = True
                return []
        return []

    def _apply_protocol(
        self, block: Block, modifiers: list[Block], depth: int
    ) -> list[Shot]:
        """Execute Copy Protocols Alpha, Gamma, Tau, Omega, Zeta, Phi, Sigma (H02, X12)."""
        next_depth = depth + 1
        if next_depth > MAX_RECURSION_DEPTH:
            self.cutoff_triggered = True
            return []
        self.recursion_depth = max(self.recursion_depth, next_depth)
        proto = block.copy_protocol
        if not self.blocks:
            return []

        if proto == "alpha":
            target = self.blocks[self.order[0]]
            return self._eval_block_free(target, modifiers, next_depth)

        if proto == "gamma":
            target = self.blocks[self.order[-1]]
            return self._eval_block_free(target, modifiers, next_depth)

        if proto == "tau":
            n = len(self.blocks)
            count = min(2, n)
            shots: list[Shot] = []
            local_mods = list(modifiers)
            for step in range(count):
                pos = self.order[(self.index + step) % n]
                cand = self.blocks[pos]
                if cand.category is Category.FORM or cand.copy_protocol:
                    shots.extend(self._eval_block_free(cand, local_mods, next_depth))
                    local_mods = list(modifiers)
                else:
                    local_mods.append(cand)
            if len(shots) > 1:
                for idx, shot in enumerate(shots):
                    shot.angle_offset += (idx - (len(shots) - 1) / 2) * MULTICAST_SPREAD
            return shots[:MAX_SHOTS_PER_CAST]

        if proto == "omega":
            shots = []
            seq_mods = list(modifiers)
            for pos in self.order:
                cand = self.blocks[pos]
                if cand.copy_protocol == "omega":
                    continue
                if cand.category is Category.FORM:
                    shots.append(Shot(cand, tuple(seq_mods), []))
                    seq_mods = list(modifiers)
                elif cand.copy_protocol:
                    shots.extend(self._eval_block_free(cand, seq_mods, next_depth))
                else:
                    seq_mods.append(cand)
                if len(shots) >= MAX_SHOTS_PER_CAST:
                    break
            return shots[:MAX_SHOTS_PER_CAST]

        if proto in ("phi", "sigma"):
            # copies of every form (Sigma: every static one) in the wand, no charges used
            copies = [
                Shot(cand, tuple(modifiers), [])
                for cand in (self.blocks[pos] for pos in self.order)
                if cand.category is Category.FORM and (proto == "phi" or is_static_form(cand))
            ]
            if len(copies) > 1:
                for idx, shot in enumerate(copies):
                    shot.angle_offset += (idx - (len(copies) - 1) / 2) * MULTICAST_SPREAD
            return copies[:MAX_SHOTS_PER_CAST]

        if proto == "zeta":
            foreign_forms = [
                blk
                for other in self.other_wands
                for blk in other.blocks
                if blk.category is Category.FORM
            ]
            if not foreign_forms:
                return []
            chosen = self.rng.choice(foreign_forms)
            return [Shot(chosen, tuple(modifiers), [])]

        return []

    def _apply_split(
        self, block: Block, modifiers: list[Block], depth: int
    ) -> list[Shot]:
        """Execute Clone Splitters (Divide By 2/3/4/10) with depth limit (H03)."""
        next_depth = depth + 1
        limit = min(MAX_RECURSION_DEPTH, block.split_max_depth or MAX_RECURSION_DEPTH)
        if next_depth > limit:
            self.cutoff_triggered = True
            return []
        self.recursion_depth = max(self.recursion_depth, next_depth)
        inner = self.group(tuple(modifiers), depth=next_depth)
        if not inner:
            return []
        count = max(1, block.split_count)
        scale = max(0.05, 1.0 - block.split_damage_penalty)
        out: list[Shot] = []
        for idx in range(count):
            offset = (idx - (count - 1) / 2) * SPLIT_SPREAD
            for shot in inner:
                if len(out) >= MAX_SHOTS_PER_CAST:
                    return out
                out.append(
                    replace(
                        shot,
                        angle_offset=shot.angle_offset + offset,
                        damage_scale=shot.damage_scale * scale,
                    )
                )
        return out

    def _repeat(self, pattern: list[Shot]) -> list[Shot]:
        """Copies of an already drawn group, if the mana for its forms is there."""
        cost = sum(shot.form.mana for shot in pattern)
        if self.mana + cost > self.available:
            return []
        self.mana += cost
        return [replace(shot) for shot in pattern]


EVAL_SECONDS = 10.0  # simulated continuous fire for the wand preview
EVAL_STEP = 1 / 30
BLAST_DAMAGE = 1.0  # rough damage an explosion adds per cell of radius (preview only)


@dataclass(frozen=True)
class WandStats:
    """What a wand does under 10 s of continuous fire (workshop preview, plan 2026-12)."""

    dps: float  # estimated damage per second (direct hits plus a rough blast share)
    flux_per_round: float  # flux one full pass through the deck costs
    flux_per_second: float  # flux spent per second when flux never runs short
    casts_per_second: float
    endless: bool  # regeneration keeps up: the wand fires forever
    empties: tuple[str, ...] = ()  # limited blocks that run out within the 10 s


def shot_damage(shot: Shot) -> float:
    """Rough damage of one shot and everything it releases (preview only)."""
    from src.projectiles import build  # projectiles import this module

    projectile = build(shot, 0.0, 0.0, 0.0)
    own = (projectile.damage + BLAST_DAMAGE * projectile.blast) * max(1, shot.form.pellets)
    return own + sum(shot_damage(child) for child in shot.children)


def evaluate_wand(spec: WandSpec) -> WandStats:
    """Simulate 10 s of fire: damage per second, flux balance and spent charges."""
    return _evaluate(spec)


@lru_cache(maxsize=512)
def _evaluate(spec: WandSpec) -> WandStats:
    blocks = spec.blocks if isinstance(spec.blocks, tuple) else ()
    if not blocks:
        return WandStats(0.0, 0.0, 0.0, 0.0, True)
    flux_per_round = sum(CATALOG[key].mana for key in blocks if key in CATALOG)
    # with flux to spare: how much would it like to spend? ...
    free = Wand(replace(spec, mana_max=1e9, mana_regen=0.0), random.Random(0))
    # ... and with its own flux: how much damage does it really do?
    real = Wand(spec, random.Random(0))
    damage = 0.0
    casts = 0
    steps = round(EVAL_SECONDS / EVAL_STEP)
    for _ in range(steps):
        free.update(EVAL_STEP)
        if free.ready:
            free.cast()
        real.update(EVAL_STEP)
        if real.ready:
            shots = real.cast()
            if shots:
                casts += 1
                damage += sum(shot_damage(shot) for shot in shots)
    spent = (1e9 - free.mana) / EVAL_SECONDS
    empties = tuple(
        dict.fromkeys(
            block.key
            for block, charge in zip(real.blocks, real.charges, strict=False)
            if block.uses and charge <= 0
        )
    )
    return WandStats(
        dps=damage / EVAL_SECONDS,
        flux_per_round=flux_per_round,
        flux_per_second=spent,
        casts_per_second=casts / EVAL_SECONDS,
        endless=spent <= spec.mana_regen + 1e-6,
        empties=empties,
    )


def apply_always_cast(keys: Sequence[str], shots: list[Shot]) -> list[Shot]:
    """Add a wand's "Immer wirkend" blocks to one cast (no flux, no charges).

    Modifiers and payloads shape the first shot of the cast; forms fly as an extra shot
    of their own.
    """
    if not keys or not shots:
        return shots
    extra = [CATALOG[key] for key in keys if key in CATALOG]
    shaping = tuple(b for b in extra if b.category in (Category.MODIFIER, Category.PAYLOAD))
    out = list(shots)
    if shaping:
        first = out[0]
        out[0] = replace(first, modifiers=(*shaping, *first.modifiers))
    out += [Shot(b) for b in extra if b.category is Category.FORM]
    return out


class Wand:
    """Runtime state of one wand: deck position, mana and timers."""

    def __init__(self, spec: WandSpec, rng: random.Random | list[str | None] | None = None) -> None:
        self.spec = spec
        initial_slots: list[str | None] | None = None
        if isinstance(rng, list):
            initial_slots = rng
            rng = None
        self.rng = rng or random.Random()
        blocks_tuple = spec.blocks if isinstance(spec.blocks, tuple) else ()
        capacity = max(spec.capacity, len(blocks_tuple), len(initial_slots or ()))
        if initial_slots is not None:
            self.slots: list[str | None] = [
                *initial_slots,
                *[None] * (capacity - len(initial_slots)),
            ]
        else:
            self.slots = [*blocks_tuple, *[None] * (capacity - len(blocks_tuple))]
        self.mana = spec.mana_max
        self.cooldown = 0.0
        self.recharge_left = 0.0
        self._recharge_bonus = 0.0
        self.unlimited = False  # set by the run while the perk "Unerschöpflich" is active
        self.last_wrapped = False
        self.last_cutoff = False
        self.last_recursion_depth = 0
        self.last_draw_count = 0
        self.set_slots(self.slots)

    def refill_charges(self) -> None:
        """Restore every limited block (happens in a sanctum)."""
        self.charges = [block.uses for block in self.blocks]

    @property
    def capacity(self) -> int:
        return len(self.slots)

    def set_slots(self, slots: list[str | None]) -> None:
        """Replace the wand's contents (empty slots are ``None``) and restart its deck."""
        unknown = [key for key in slots if key is not None and key not in CATALOG]
        if unknown:
            raise ValueError(f"unknown blocks in {self.spec.name_de}: {unknown}")
        if len(slots) != len(self.slots):
            raise ValueError("slot count must not change")
        # charges follow their block when the deck is rearranged
        left: dict[str, list[int]] = {}
        for block, charge in zip(getattr(self, "blocks", ()), getattr(self, "charges", ())):
            left.setdefault(block.key, []).append(charge)
        self.slots = list(slots)
        self.blocks: tuple[Block, ...] = tuple(CATALOG[k] for k in self.slots if k is not None)
        self.charges = [left[b.key].pop(0) if left.get(b.key) else b.uses for b in self.blocks]
        self.order = list(range(len(self.blocks)))
        if self.spec.shuffle:
            self.rng.shuffle(self.order)
        self.index = 0

    @property
    def next_block(self) -> int | None:
        """Index (into ``blocks``) of the block that will be drawn next."""
        if self.recharging or not self.blocks:
            return None
        return self.order[self.index % len(self.blocks)]

    @property
    def ready(self) -> bool:
        return self.cooldown <= 0 and self.recharge_left <= 0

    @property
    def recharging(self) -> bool:
        return self.recharge_left > 0

    def update(self, dt: float) -> None:
        self.cooldown = max(0.0, self.cooldown - dt)
        self.recharge_left = max(0.0, self.recharge_left - dt)
        self.mana = min(self.spec.mana_max, self.mana + self.spec.mana_regen * dt)

    def cast(self, other_wands: Sequence[Wand] = ()) -> list[Shot]:
        """Draw the next group. Returns no shots if the wand is busy or lacks mana."""
        if not self.ready or not self.blocks:
            return []
        draw = _Draw(
            self.blocks,
            self.order,
            self.index,
            self.mana,
            list(self.charges),
            other_wands=other_wands,
            rng=self.rng,
        )
        draw.unlimited = self.unlimited
        shots: list[Shot] = []
        for _ in range(max(1, self.spec.casts)):
            shots += draw.group()
        if shots:
            shots = apply_always_cast(self.spec.always_cast, shots)
        shots = shots[:MAX_SHOTS_PER_CAST]
        self.last_wrapped = draw.wrapped
        self.last_cutoff = draw.cutoff_triggered
        self.last_recursion_depth = draw.recursion_depth
        self.last_draw_count = draw.draw_count
        if not shots:  # nothing castable (or affordable) left in the deck
            self._start_recharge()
            return []
        self.mana = min(self.spec.mana_max, self.mana - draw.mana)  # mana blocks can refund
        self.charges = draw.charges
        self.index = draw.index
        self.cooldown = max(0.0, self.spec.cast_delay + draw.delay)
        self._recharge_bonus += draw.recharge
        if draw.wrapped or self.index >= len(self.blocks):
            self._start_recharge()
        return shots

    def _start_recharge(self) -> None:
        self.index = 0
        self.recharge_left = max(0.0, self.spec.recharge + self._recharge_bonus)
        self._recharge_bonus = 0.0
        if self.spec.shuffle:
            self.rng.shuffle(self.order)
