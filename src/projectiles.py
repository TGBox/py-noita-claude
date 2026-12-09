"""Projectiles built from wand shots: flight, collisions and end-of-flight effects."""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace

from src import materials as mat
from src.body import BURN_TIME, ENEMY_TEAM, PLAYER_TEAM, Body
from src.materials import AIR, KIND, LIQUID, STOPS_PROJECTILE
from src.spells import CATALOG, TIMER_DELAY, Block, Category, Trigger
from src.wand import Shot
from src.world import World

MAX_PROJECTILES = 256
HOMING_TURN_RATE = 7.0  # radians per second
BOOMERANG_TURN_RATE = 24.0  # radians per second for returning boomerang shields
BOOMERANG_ORBIT_TIME = 3.0
BOOMERANG_ORBIT_RADIUS = 20.0
LARPA_CHAOS_INTERVAL = 0.45
FLIPPED_GRAVITY = 300.0  # px/s^2 for forms that normally fly straight
BOUNCE_DAMPING = 0.55
BIG_BLAST = 40  # from this radius on a blast grows ring by ring over several frames
RING_STEP = 14  # cells the blast wave grows per frame
RUBBER_MAX_BLAST = 6  # Gummiwelt: sparks with a tiny blast bounce too, bombs do not
WALL_BOUNCE_DAMPING = 0.85  # bounces from the "Abprall" modifier keep more speed
PELLET_SPREAD = 0.22  # radians
ORBIT_SPIN = 7.0  # radians per second a "Kreisbahn" shot turns around its start
ORBIT_GROWTH = 55.0  # px per second the orbit widens
SPIRAL_RADIUS = 10.0  # px a "Spirale" shot swings to each side
SPIRAL_SPIN = 16.0  # radians per second of the corkscrew
PHASE_PERIOD = 0.3  # seconds of one "Phasenfeld" flicker
PHASE_OPEN = 0.15  # seconds of each period in which walls do not stop it
SHORT_HOMING_RANGE = 80.0  # px a "Kurzsucher" looks for creatures
SHORT_HOMING_TURN = 16.0  # radians per second
BONE_SHARD_SPREAD = 0.35  # radians between the shards of "Knochenschauer"
BONE_SHARD_DAMAGE = 4.0
BONE_SHARD_SPEED = 520.0
CHAIN_RANGE = 90.0  # px a chain spark can leap
MINE_ARM_TIME = 0.8  # seconds before a mine reacts
MINE_RANGE = 16.0  # px
LIQUID_DRAG = 0.97  # speed kept per cell flown through liquid (projectiles pass through pools)


@dataclass(frozen=True)
class Blast:
    """An explosion that happened this frame (for camera shake and damage)."""

    x: int
    y: int
    radius: int


@dataclass
class Projectile:
    form: Block | str = field(default_factory=lambda: Block("spark", "Funke", Category.FORM, 0.0))
    x: float = 0.0
    y: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    gravity: float = 0.0
    lifetime: float = 1.0
    blast: int = 0
    splash: int = 0
    material: int | None = None
    bounces: int = 0
    homing: bool = False
    trigger: Trigger | None = None
    damage: float = 0.0
    team: str = PLAYER_TEAM
    children: list[Shot] = field(default_factory=list)
    pierce: bool = False
    ignites: bool = False
    digs: int = 0
    lifesteal: float = 0.0
    trail: int | None = None
    teleport: bool = False
    mine: bool = False
    shock: int = 0
    chain: int = 0
    timer: float = TIMER_DELAY  # when a Zeit-Nerv releases its payload
    age: float = 0.0
    alive: bool = True
    released: bool = False
    hit_ids: set[int] = field(default_factory=set)
    wet: bool = False  # flew through liquid (Nässe-Nerv)
    owner_species: str = ""  # creature species that fired this projectile (Contract V4, Card A11)
    source_pos: tuple[float, float] | None = (
        None  # position where the projectile was fired from (Card A11)
    )
    from_player: bool = True  # compatibility flag for player vs enemy projectile origin
    # Phase H expansion fields
    orbit_satellites: int = 0
    orbit_parent: Projectile | None = None
    orbit_angle: float = 0.0
    orbit_radius: float = 16.0
    orbit_speed: float = 8.0
    larpa_chaos: bool = False
    larpa_timer: float = 0.0
    larpa_impact: bool = False
    boomerang_shield: bool = False
    boomerang_orbit_time: float = 0.0
    matter_eater: int = 0
    trigger_bounces: int = 0
    contagion_delay: float = 0.0
    burn_bonus: float = 0.0  # extra share of damage against burning creatures
    is_mini: bool = False
    on_beat: bool = False  # cast on the beat (Sporenklub): its damage number shows it
    # plan "Verbesserungen" 2026-12
    path: str = ""
    origin: tuple[float, float] = (0.0, 0.0)  # where it was fired (orbit, spiral)
    heading: tuple[float, float] = (0.0, 0.0)  # launch velocity (spiral)
    turned: bool = False  # a ping-pong shot has already turned back
    phasing: bool = False
    short_homing: bool = False
    wet_bonus: float = 0.0
    charged_bonus: float = 0.0
    bone_shards: int = 0
    burn_factor: float = 1.0
    end_pool: bool = False

    @property
    def fused(self) -> bool:
        """Fused forms (bombs) rest after bouncing and only end when their time is up."""
        return isinstance(self.form, Block) and self.form.bounces > 0


def build(
    shot: Shot,
    x: float,
    y: float,
    angle: float,
    team: str = PLAYER_TEAM,
    resolve: Callable[[Block], str | None] | None = None,
) -> Projectile:
    """Apply a shot's modifiers to its form and launch it."""
    form = shot.form
    speed, gravity, blast = form.speed, form.gravity, form.blast
    material, homing, trigger = mat.opt_id(form.default_material), form.homing, None
    timer = 0.0
    lifetime, bounces = form.lifetime, form.bounces + form.ricochet
    pierce, ignites = form.pierce, form.ignites
    damage, trail = form.damage, mat.opt_id(form.trail)
    burn_bonus = 0.0
    orbit_satellites = 0
    larpa_chaos = False
    larpa_impact = False
    boomerang_shield = False
    matter_eater = 0
    trigger_bounces = 0
    contagion_delay = 0.0
    path, phasing, short_homing = "", False, False
    chain = form.chain
    wet_bonus = charged_bonus = 0.0
    bone_shards, burn_factor, end_pool = 0, 1.0, False
    for block in shot.modifiers:
        path = getattr(block, "path", "") or path
        phasing = phasing or getattr(block, "phasing", False)
        short_homing = short_homing or getattr(block, "short_homing", False)
        chain += getattr(block, "chain_bonus", 0)
        wet_bonus += getattr(block, "wet_bonus", 0.0)
        charged_bonus += getattr(block, "charged_bonus", 0.0)
        bone_shards += getattr(block, "bone_shards", 0)
        burn_factor = max(burn_factor, getattr(block, "burn_factor", 1.0))
        end_pool = end_pool or getattr(block, "end_pool", False)
        gravity *= block.gravity_factor
        damage += block.damage_bonus
        if block.trail is not None:
            trail = mat.id_of(block.trail)
        speed *= block.speed_factor
        blast += block.blast_bonus
        lifetime *= block.lifetime_factor
        bounces += block.bounce_bonus
        pierce = pierce or block.pierce
        ignites = ignites or block.ignites
        if block.flip_gravity:
            gravity = -(gravity or FLIPPED_GRAVITY)
        homing = homing or block.homing
        orbit_satellites += getattr(block, "orbit_satellites", 0)
        larpa_chaos = larpa_chaos or getattr(block, "larpa_chaos", False)
        larpa_impact = larpa_impact or getattr(block, "larpa_impact", False)
        boomerang_shield = boomerang_shield or getattr(block, "boomerang_shield", False)
        matter_eater = max(matter_eater, getattr(block, "matter_eater", 0))
        trigger_bounces = max(trigger_bounces, getattr(block, "trigger_bounces", 0))
        contagion_delay = max(contagion_delay, getattr(block, "contagion_delay", 0.0))
        burn_bonus += block.burn_bonus
        if block.category is Category.TRIGGER:
            trigger = block.trigger
            timer = block.timer
        key = resolve(block) if resolve is not None else block.material
        if key is not None:
            material = mat.id_of(key)
    if trigger is None and form.trigger is not None:
        trigger = form.trigger  # a form with a built-in trigger ("Funke mit Auslöser")
        timer = form.timer
    damage *= getattr(shot, "damage_scale", 1.0)
    angle += shot.angle_offset
    return Projectile(
        form=form,
        x=x,
        y=y,
        vx=math.cos(angle) * speed,
        vy=math.sin(angle) * speed,
        gravity=gravity,
        lifetime=lifetime,
        blast=blast,
        splash=form.splash,
        material=material,
        bounces=bounces,
        homing=homing,
        trigger=trigger,
        damage=damage,
        team=team,
        children=list(shot.children),
        pierce=pierce,
        ignites=ignites,
        digs=form.digs,
        lifesteal=form.lifesteal,
        trail=trail,
        teleport=form.teleport,
        mine=form.mine,
        shock=form.shock,
        chain=chain,
        timer=timer or TIMER_DELAY,
        orbit_satellites=orbit_satellites,
        larpa_chaos=larpa_chaos,
        larpa_impact=larpa_impact,
        boomerang_shield=boomerang_shield,
        matter_eater=matter_eater,
        trigger_bounces=trigger_bounces,
        contagion_delay=contagion_delay,
        burn_bonus=burn_bonus,
        path=path,
        origin=(x, y),
        heading=(math.cos(angle) * speed, math.sin(angle) * speed),
        phasing=phasing,
        short_homing=short_homing,
        wet_bonus=wet_bonus,
        charged_bonus=charged_bonus,
        bone_shards=bone_shards,
        burn_factor=burn_factor,
        end_pool=end_pool,
    )


class ProjectileSystem:
    """Owns all live projectiles and resolves their effects on the world."""

    def __init__(self) -> None:
        self.items: list[Projectile] = []
        self._pending: list[Projectile] = []
        self._blasts: list[Blast] = []
        self.pending_blasts: list[list[int]] = []  # [cx, cy, radius, done] of big blasts
        self._contagions: list[list[object]] = []  # [victim, delay_left, children, team]
        self._rng = random.Random()
        self.payload_resolver: Callable[[Block], str | None] | None = None
        self.healing = 0.0  # life stolen for the player since the last ``take_healing``
        self.teleports: list[tuple[float, float]] = []  # where player teleport bolts ended
        self.player_damage = 1.0  # factor on the player's projectile damage (perks)
        self.enemy_damage = 1.0  # factor on creatures' projectile damage (New Game+)
        # universe rule: gravity factor and extra bounces per team
        self.gravity_scale = 1.0
        self.bounce_bonus: dict[str, int] = {}
        self.polymorphs: list[Body] = []  # creatures hit by a polymorph bolt (run replaces them)
        self.swaps: list[Body] = []  # creatures the player swaps places with

    def clear(self) -> None:
        self.items.clear()
        self._pending.clear()
        self.pending_blasts.clear()
        self._contagions.clear()

    def spawn(
        self,
        shots: list[Shot],
        x: float,
        y: float,
        angle: float,
        team: str = PLAYER_TEAM,
        damage_factor: float = 1.0,
    ) -> None:
        for shot in shots:
            pellets = max(1, shot.form.pellets)
            for _ in range(pellets):
                if len(self.items) + len(self._pending) >= MAX_PROJECTILES:
                    return
                spread = self._rng.uniform(-PELLET_SPREAD, PELLET_SPREAD) if pellets > 1 else 0.0
                extra = sum(m.spread_bonus for m in shot.modifiers)
                if extra:
                    spread += self._rng.uniform(-extra, extra)
                resolver = self.payload_resolver if team == PLAYER_TEAM else None
                projectile = build(shot, x, y, angle + spread, team, resolve=resolver)
                projectile.heading = (projectile.vx, projectile.vy)
                projectile.gravity *= self.gravity_scale
                if projectile.blast <= RUBBER_MAX_BLAST:  # real bombs still blow up on walls
                    projectile.bounces += self.bounce_bonus.get(team, 0)
                projectile.damage *= damage_factor
                projectile.on_beat = damage_factor > 1.0
                if pellets > 1:
                    factor = self._rng.uniform(0.8, 1.1)
                    projectile.vx *= factor
                    projectile.vy *= factor
                self._pending.append(projectile)
                if projectile.orbit_satellites > 0:
                    self._spawn_satellites(projectile)

    def _spawn_satellites(self, parent: Projectile) -> None:
        """Spawn mini-sparks orbiting parent at 16 px radius (25% damage, H04)."""
        count = parent.orbit_satellites
        mini_form = CATALOG.get("mikrofunke", parent.form)
        for idx in range(count):
            if len(self.items) + len(self._pending) >= MAX_PROJECTILES:
                return
            sat_angle = idx * math.tau / count
            self._pending.append(
                Projectile(
                    form=mini_form,
                    x=parent.x + math.cos(sat_angle) * 16.0,
                    y=parent.y + math.sin(sat_angle) * 16.0,
                    lifetime=parent.lifetime,
                    damage=max(1.0, parent.damage * 0.25),
                    team=parent.team,
                    orbit_parent=parent,
                    orbit_angle=sat_angle,
                    orbit_radius=16.0,
                    is_mini=True,
                )
            )

    def _spawn_mini_copy(self, parent: Projectile, x: float, y: float, angle: float) -> None:
        """Spawn one non-recursive mini copy of parent (Entropy/Impact Larpa, H04)."""
        if len(self.items) + len(self._pending) >= MAX_PROJECTILES:
            return
        speed = max(160.0, math.hypot(parent.vx, parent.vy) * 0.8)
        mini = replace(
            parent,
            x=x,
            y=y,
            vx=math.cos(angle) * speed,
            vy=math.sin(angle) * speed,
            damage=max(1.0, parent.damage * 0.4),
            lifetime=min(0.6, parent.lifetime),
            blast=max(0, parent.blast // 2),
            splash=max(0, parent.splash // 2),
            children=[],
            hit_ids=set(),
            age=0.0,
            alive=True,
            released=True,
            orbit_satellites=0,
            orbit_parent=None,
            larpa_chaos=False,
            larpa_impact=False,
            boomerang_shield=False,
            is_mini=True,
        )
        self._pending.append(mini)

    def take_healing(self) -> float:
        """Life stolen by the player's projectiles since the last call."""
        amount, self.healing = self.healing, 0.0
        return amount

    def update(
        self,
        world: World,
        dt: float,
        target: tuple[float, float],
        bodies: Sequence[Body] = (),
        caster_pos: tuple[float, float] | None = None,
    ) -> list[Blast]:
        """Advance every projectile; returns the explosions of this update.

        Projectiles hit ``bodies`` of other teams and deal their direct damage.
        """
        self._blasts = []
        self._step_contagions(dt)
        self.items.extend(self._pending)
        self._pending = []
        for projectile in self.items:
            self._update_one(projectile, world, dt, target, bodies, caster_pos)
        self.items = [p for p in self.items if p.alive]
        self._step_big_blasts(world)
        return self._blasts

    def _step_big_blasts(self, world: World) -> None:
        """Grow each big blast by one ring; its Blast (damage, shake) comes with the last."""
        growing: list[list[int]] = []
        for entry in self.pending_blasts:
            cx, cy, radius, done = entry
            reach = min(radius, done + RING_STEP)
            world.explode(cx, cy, reach, inner=done, final=reach == radius, full=radius)
            entry[3] = reach
            if reach == radius:
                self._blasts.append(Blast(cx, cy, radius))
            else:
                growing.append(entry)
        self.pending_blasts = growing

    def _step_contagions(self, dt: float) -> None:
        """Advance delayed contagion payloads implanted on hit enemies (H05)."""
        remaining: list[list[object]] = []
        for entry in self._contagions:
            victim = entry[0]
            delay = float(entry[1]) - dt  # type: ignore[arg-type]
            if delay <= 0.0:
                vx, vy = getattr(victim, "center", (0.0, 0.0))
                self.spawn(entry[2], vx, vy, 0.0, str(entry[3]))  # type: ignore[arg-type]
            else:
                entry[1] = delay
                remaining.append(entry)
        self._contagions = remaining

    # ----------------------------------------------------------------- flight

    def _update_one(
        self,
        p: Projectile,
        world: World,
        dt: float,
        target: tuple[float, float],
        bodies: Sequence[Body],
        caster_pos: tuple[float, float] | None = None,
    ) -> None:
        if p.orbit_parent is not None:
            if not p.orbit_parent.alive:
                p.alive = False
                return
            p.orbit_angle += p.orbit_speed * dt
            p.x = p.orbit_parent.x + math.cos(p.orbit_angle) * p.orbit_radius
            p.y = p.orbit_parent.y + math.sin(p.orbit_angle) * p.orbit_radius
            victim = _body_at(bodies, p.team, p.x, p.y, p.hit_ids)
            if victim is not None:
                self._hit_body(p, victim, world, bodies)
                p.alive = False
            return

        p.age += dt
        if p.age >= p.lifetime:
            self._end(p, world, hit=False, wet=False)
            return
        if p.boomerang_shield:
            home = caster_pos if caster_pos is not None else target
            if p.boomerang_orbit_time > 0.0 or (
                p.age >= 0.12 and math.hypot(p.x - home[0], p.y - home[1]) <= 26.0
            ):
                if p.boomerang_orbit_time == 0.0:
                    p.orbit_angle = math.atan2(p.y - home[1], p.x - home[0])
                    p.lifetime = max(p.lifetime, p.age + BOOMERANG_ORBIT_TIME)
                p.boomerang_orbit_time += dt
                if p.boomerang_orbit_time >= BOOMERANG_ORBIT_TIME:
                    p.alive = False
                    return
                p.orbit_angle += 6.0 * dt
                ox = home[0] + math.cos(p.orbit_angle) * BOOMERANG_ORBIT_RADIUS
                oy = home[1] + math.sin(p.orbit_angle) * BOOMERANG_ORBIT_RADIUS
                inv_dt = 1.0 / max(dt, 1e-4)
                p.vx = (ox - p.x) * inv_dt
                p.vy = (oy - p.y) * inv_dt
            elif p.age >= 0.12:
                _steer(p, home, dt, BOOMERANG_TURN_RATE)
        elif p.homing:
            _steer(p, target, dt)
        if p.short_homing:
            prey = _nearest_body(bodies, p.team, p.x, p.y, SHORT_HOMING_RANGE)
            if prey is not None:
                _steer(p, prey.center, dt, SHORT_HOMING_TURN)
        if p.path:
            _follow_path(p, dt)
        if p.larpa_chaos and not p.is_mini:
            p.larpa_timer += dt
            while p.larpa_timer >= LARPA_CHAOS_INTERVAL:
                p.larpa_timer -= LARPA_CHAOS_INTERVAL
                self._spawn_mini_copy(p, p.x, p.y, self._rng.uniform(0.0, math.tau))
        if p.path not in ("orbit", "spiral"):  # path shots set their own velocity
            p.vy += p.gravity * dt
        if p.trigger is Trigger.TIMER and not p.released and p.age >= p.timer:
            self._release(p)
        if p.mine and p.age > MINE_ARM_TIME and _body_near(bodies, p.team, p.x, p.y, MINE_RANGE):
            self._end(p, world, hit=True, wet=False)
            return

        dx, dy = p.vx * dt, p.vy * dt
        steps = int(math.hypot(dx, dy)) + 1
        for _ in range(steps):
            nx, ny = p.x + dx / steps, p.y + dy / steps
            if not p.fused:
                victim = _body_at(bodies, p.team, nx, ny, p.hit_ids)
                if victim is not None and p.team == PLAYER_TEAM and getattr(victim, "dodge_charges", 0) > 0:
                    victim.dodge_charges -= 1  # F17: Klonita warned it, the shot flies past
                    p.hit_ids.add(id(victim))
                    victim = None
                if victim is not None:
                    self._hit_body(p, victim, world, bodies)
                    if not p.pierce:
                        p.x, p.y = nx, ny
                        self._end(p, world, hit=True, wet=False)
                        return
            cell = world.get(int(nx), int(ny))
            if KIND[cell] == LIQUID:  # like in Noita, shots dive through pools, slowed down
                if not p.wet:
                    p.wet = True
                    if p.trigger is Trigger.WET and not p.released:
                        self._release(p)
                p.vx *= LIQUID_DRAG
                p.vy *= LIQUID_DRAG
                p.x, p.y = nx, ny
                if math.hypot(p.vx, p.vy) < 25:  # stuck in the pool: end down there
                    self._end(p, world, hit=True, wet=True)
                    return
                continue
            if p.matter_eater > 0 and world.diggable(cell, p.matter_eater):
                world.dig(int(nx), int(ny), p.matter_eater)
                cell = world.get(int(nx), int(ny))
            # open while the field flickers, and never stuck inside a wall it entered
            phased = p.phasing and (
                (p.age % PHASE_PERIOD) < PHASE_OPEN
                or STOPS_PROJECTILE[world.get(int(p.x), int(p.y))]
            )
            if phased and 0 < nx < world.width - 1 and 0 < ny < world.height - 1:
                p.x, p.y = nx, ny  # "Phasenfeld": walls do not stop it right now
                continue
            if not STOPS_PROJECTILE[cell]:
                if (
                    p.trail is not None
                    and cell == AIR
                    and (int(nx), int(ny)) != (int(p.x), int(p.y))
                ):
                    world.set_cell(int(p.x), int(p.y), p.trail)  # behind the projectile
                p.x, p.y = nx, ny
                continue
            if p.digs and world.diggable(cell, p.digs):
                world.dig(int(nx), int(ny), p.digs)
                p.x, p.y = nx, ny
                continue
            if p.fused or p.bounces > 0:
                self._bounce(p, world, nx, ny)
                return
            self._end(p, world, hit=True, wet=KIND[cell] == LIQUID)
            return

    def _chain(self, p: Projectile, victim: Body, bodies: Sequence[Body]) -> None:
        """Leap from ``victim`` to the nearest other creature in reach."""
        vx, vy = victim.center
        best, best_distance = None, CHAIN_RANGE
        for body in bodies:
            if body is victim or body.team == p.team or body.dead or id(body) in p.hit_ids:
                continue
            distance = math.hypot(body.center[0] - vx, body.center[1] - vy)
            if distance < best_distance:
                best, best_distance = body, distance
        if best is None:
            return
        angle = math.atan2(best.center[1] - vy, best.center[0] - vx)
        speed = math.hypot(p.vx, p.vy)
        leap = replace(
            p, x=vx + math.cos(angle) * (victim.width / 2 + 2), y=vy + math.sin(angle) * (victim.height / 2 + 2),
            vx=math.cos(angle) * speed, vy=math.sin(angle) * speed, chain=p.chain - 1, age=0.0,
            hit_ids=set(p.hit_ids), children=[],
        )  # fmt: skip
        self._pending.append(leap)

    def _hit_body(
        self, p: Projectile, victim: Body, world: World, bodies: Sequence[Body] = ()
    ) -> None:
        p.hit_ids.add(id(victim))
        damage = p.damage * (self.player_damage if p.team == PLAYER_TEAM else self.enemy_damage)
        if p.burn_bonus and getattr(victim, "burning", 0.0) > 0:
            damage *= 1.0 + p.burn_bonus  # "Brandopfer": burning creatures take more
        if p.wet_bonus and getattr(victim, "wet", 0.0) > 0:
            damage *= 1.0 + p.wet_bonus  # "Nasskritisch"
        if p.charged_bonus and getattr(victim, "charged", 0.0) > 0:
            damage *= 1.0 + p.charged_bonus  # "Schockkritisch"
        owner = "Eigener Zauber" if p.team == PLAYER_TEAM else "Geschoss"
        if p.on_beat:
            owner += " im Takt"
        victim.hurt(damage, f"{owner}: {p.form.name_de}")
        speed = math.hypot(p.vx, p.vy) or 1.0
        victim.bleed(world, p.x, p.y, p.damage, p.vx / speed)
        if p.form.polymorph:
            self.polymorphs.append(victim)
        if p.form.swap and p.team == PLAYER_TEAM:
            self.swaps.append(victim)
        if p.chain > 0:
            self._chain(p, victim, bodies)
        if p.ignites and victim.wet <= 0 and not victim.fire_immune:
            victim.burning = max(victim.burning, BURN_TIME * p.burn_factor)
        if p.bone_shards and not p.is_mini:
            self._spawn_bone_shards(p)
        if p.lifesteal and p.team == PLAYER_TEAM:
            self.healing += damage * p.lifesteal
        if p.contagion_delay > 0 and p.children:
            self._contagions.append([victim, p.contagion_delay, list(p.children), p.team])
        # Card C15: Creature projectile status effects
        if not p.from_player or p.team != PLAYER_TEAM or p.owner_species:
            species = p.owner_species
            target_body = getattr(victim, "body", victim)
            if species in ("stempler", "agent_streife", "agent_sachbearbeiter", "oberstempler", "aktenwolf"):
                target_body.stamped_bad = max(target_body.stamped_bad, 10.0)
            elif species in ("harzspucker", "harzgeneral"):
                target_body.sticky = max(target_body.sticky, 5.0)
            elif species in ("orgelaal", "glockenqualle", "glockenwaechter"):
                target_body.charged = max(target_body.charged, 4.0)

    def _spawn_bone_shards(self, p: Projectile) -> None:
        """"Knochenschauer": small shards burst on in the shot's direction."""
        form = CATALOG.get("nadel", p.form)
        heading = math.atan2(p.vy, p.vx) if (p.vx or p.vy) else 0.0
        count = p.bone_shards
        for idx in range(count):
            if len(self.items) + len(self._pending) >= MAX_PROJECTILES:
                return
            angle = heading + (idx - (count - 1) / 2) * BONE_SHARD_SPREAD
            self._pending.append(
                Projectile(
                    form=form,
                    x=p.x,
                    y=p.y,
                    vx=math.cos(angle) * BONE_SHARD_SPEED,
                    vy=math.sin(angle) * BONE_SHARD_SPEED,
                    lifetime=0.25,
                    damage=BONE_SHARD_DAMAGE,
                    team=p.team,
                    hit_ids=set(p.hit_ids),
                    is_mini=True,
                )
            )

    def _bounce(self, p: Projectile, world: World, nx: float, ny: float) -> None:
        can_bounce = p.bounces > 0
        if can_bounce:
            p.bounces -= 1
            damping = BOUNCE_DAMPING if p.fused else WALL_BOUNCE_DAMPING
            blocked_x = STOPS_PROJECTILE[world.get(int(nx), int(p.y))]
            blocked_y = STOPS_PROJECTILE[world.get(int(p.x), int(ny))]
            if blocked_x or not blocked_y:
                p.vx = -p.vx * damping
            if blocked_y or not blocked_x:
                p.vy = -p.vy * damping
        else:
            p.vx = p.vy = 0.0
        if p.trigger is Trigger.IMPACT and not p.released:
            if p.trigger_bounces > 0:
                p.trigger_bounces -= 1
                self.spawn(p.children, p.x, p.y, math.atan2(p.vy, p.vx), p.team)
                if p.trigger_bounces == 0:
                    p.released = True
            else:
                self._release(p)

    # ---------------------------------------------------------------- effects

    def _end(self, p: Projectile, world: World, *, hit: bool, wet: bool) -> None:
        p.alive = False
        x, y = int(p.x), int(p.y)
        if hit and p.larpa_impact and not p.is_mini:
            speed = math.hypot(p.vx, p.vy) or 1.0
            sx = p.x - p.vx / speed * 3.0
            sy = max(2.0, p.y - p.vy / speed * 3.0 - 1.0)
            for offset in (-0.35, 0.0, 0.35):
                self._spawn_mini_copy(p, sx, sy, -math.pi / 2 + offset)
        if p.teleport and p.team == PLAYER_TEAM:
            # step back along the flight so the caster lands in the open, not in the wall
            speed = math.hypot(p.vx, p.vy) or 1.0
            self.teleports.append((p.x - p.vx / speed * 6, p.y - p.vy / speed * 6))
        # Projectiles explode on impact; fused bouncers also when their time runs out.
        if p.blast >= BIG_BLAST and (hit or p.fused):
            self.pending_blasts.append([x, y, p.blast, 0])  # a shock wave, no frame hitch
        elif p.blast > 0 and (hit or p.fused):
            world.explode(x, y, p.blast)
            self._blasts.append(Blast(x, y, p.blast))
        if p.material is not None and p.splash > 0:
            world.splash(x, y, p.splash, p.material)
        if p.shock:
            world.electrify(x, y, p.shock)
        if p.end_pool:  # "Glutpfütze": a pool of oil that catches fire
            world.splash(x, y, 6, mat.id_of("oil"))
            world.splash(x, y, 3, mat.id_of("fire"))
        if p.released or p.trigger is None:
            return
        if (
            p.trigger in (Trigger.END, Trigger.TIMER)
            or (p.trigger is Trigger.IMPACT and hit)
            or (p.trigger is Trigger.WET and wet)
        ):
            self._release(p)

    def _release(self, p: Projectile) -> None:
        """Cast the payload group from the projectile's position and heading."""
        p.released = True
        angle = math.atan2(p.vy, p.vx)
        self.spawn(p.children, p.x, p.y, angle, p.team)


def _body_near(bodies: Sequence[Body], team: str, x: float, y: float, radius: float) -> bool:
    for body in bodies:
        if body.team != team and not body.dead:
            cx, cy = body.center
            if math.hypot(cx - x, cy - y) <= radius + max(body.width, body.height) / 2:
                return True
    return False


def _nearest_body(
    bodies: Sequence[Body], team: str, x: float, y: float, radius: float
) -> Body | None:
    best, best_distance = None, radius
    for body in bodies:
        if body.team == team or body.dead:
            continue
        cx, cy = body.center
        distance = math.hypot(cx - x, cy - y)
        if distance < best_distance:
            best, best_distance = body, distance
    return best


def _follow_path(p: Projectile, dt: float) -> None:
    """Steer a shot along the flight path of its "Kreisbahn", "Spirale" or "Ping-Pong"."""
    if p.path == "pingpong":
        if not p.turned and p.age >= p.lifetime / 2:
            p.turned = True
            p.vx, p.vy = -p.vx, -p.vy
        return
    ox, oy = p.origin
    hx, hy = p.heading
    speed = math.hypot(hx, hy) or 1.0
    start = math.atan2(hy, hx)
    if p.path == "orbit":
        angle = start + ORBIT_SPIN * p.age
        radius = 12.0 + ORBIT_GROWTH * p.age
        wanted = (ox + math.cos(angle) * radius, oy + math.sin(angle) * radius)
    elif p.path == "spiral":
        side = SPIRAL_RADIUS * math.sin(SPIRAL_SPIN * p.age)
        ahead = speed * p.age
        wanted = (
            ox + math.cos(start) * ahead - math.sin(start) * side,
            oy + math.sin(start) * ahead + math.cos(start) * side,
        )
    else:
        return
    step = max(dt, 1e-4)
    p.vx = (wanted[0] - p.x) / step
    p.vy = (wanted[1] - p.y) / step


def _body_at(bodies: Sequence[Body], team: str, x: float, y: float, skip: set[int]) -> Body | None:
    for body in bodies:
        if body.team != team and not body.dead and id(body) not in skip and body.shot_contains(x, y):
            return body
    return None


def _steer(
    p: Projectile,
    target: tuple[float, float],
    dt: float,
    turn_rate: float = HOMING_TURN_RATE,
) -> None:
    speed = math.hypot(p.vx, p.vy)
    if speed < 1e-6:
        return
    current = math.atan2(p.vy, p.vx)
    wanted = math.atan2(target[1] - p.y, target[0] - p.x)
    diff = (wanted - current + math.pi) % (2 * math.pi) - math.pi
    turn = max(-turn_rate * dt, min(turn_rate * dt, diff))
    p.vx = math.cos(current + turn) * speed
    p.vy = math.sin(current + turn) * speed


def update_projectiles(
    projectiles: list[Projectile],
    dt: float,
    world: World,
    player: object,
    enemies: object,
    pickups: list[object],
    out_events: list[tuple[str, dict[str, object]]] | None = None,
) -> None:
    """Update projectiles and apply creature projectile status effects (Card C15)."""
    system = ProjectileSystem()
    system.items = list(projectiles)

    bodies: list[Body] = []
    player_body = getattr(player, "body", player)
    if isinstance(player_body, Body):
        bodies.append(player_body)
    creatures = getattr(enemies, "creatures", [])
    for c in creatures:
        c_body = getattr(c, "body", c)
        if isinstance(c_body, Body):
            bodies.append(c_body)

    for p in projectiles:
        # If projectile has no team set explicitly or matches PLAYER_TEAM but from_player is False
        if not p.from_player and p.team == PLAYER_TEAM:
            p.team = ENEMY_TEAM

    aim = (0.0, 0.0)
    if hasattr(player, "aim"):
        aim = player.aim
    elif hasattr(player, "center"):
        aim = player.center

    system.update(world, dt, aim, bodies)

    # Keep projectiles list synchronized
    projectiles.clear()
    projectiles.extend(system.items)
