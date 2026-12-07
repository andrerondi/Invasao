from __future__ import annotations

from dataclasses import dataclass
import math
import random
import pygame

from invasao.core.settings import BIOME_SPECS, SectorBiome


@dataclass
class _Star:
    x: float
    y: float
    speed: float
    size: int
    brightness: float
    twinkle_phase: float


def _build_nebula_surface(radius: int, color: tuple[int, int, int]) -> pygame.Surface:
    surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    for step in range(5, 0, -1):
        r = int(radius * (step / 5))
        alpha = int(20 * (1.0 - (step - 1) / 5.0))
        pygame.draw.circle(surf, (*color, alpha), (radius, radius), r)
    return surf


def _build_planet_surface(radius: int, body_col: tuple[int, int, int], ring_col: tuple[int, int, int]) -> pygame.Surface:
    size = radius * 4
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    center = (size // 2, size // 2)
    pygame.draw.circle(surf, (*body_col, 95), center, radius)
    pygame.draw.circle(surf, (*ring_col, 65), (center[0] - radius // 4, center[1] - radius // 4), int(radius * 0.72))
    ring_rect = pygame.Rect(
        center[0] - int(radius * 1.6),
        center[1] - int(radius * 0.35),
        int(radius * 3.2),
        int(radius * 0.7),
    )
    pygame.draw.ellipse(surf, (*ring_col, 85), ring_rect, width=3)
    return surf


def create_scanline_surface(width: int, height: int) -> pygame.Surface:
    """Cria overlay sutil de scanlines CRT pré-renderizado."""
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    for y in range(0, height, 3):
        pygame.draw.line(surf, (0, 0, 0, 42), (0, y), (width, y))
    return surf


class Starfield:
    """Fundo espacial dinâmico com 4 biomas/setores, nebulosas, planeta e grade cibernética."""

    def __init__(self, width: int, height: int, count: int = 135, seed: int = 7) -> None:
        self.width = width
        self.height = height
        rng = random.Random(seed)
        self._stars: list[_Star] = []
        layers = [
            (22.0, 1, 0.45),
            (48.0, 2, 0.72),
            (88.0, 2, 1.00),
        ]
        for i in range(count):
            speed, size, brightness = layers[i % len(layers)]
            self._stars.append(
                _Star(
                    x=rng.uniform(0, width),
                    y=rng.uniform(0, height),
                    speed=speed + rng.uniform(-6.0, 8.0),
                    size=size,
                    brightness=brightness,
                    twinkle_phase=rng.uniform(0, math.tau),
                )
            )
        self._elapsed = 0.0
        self._grid_offset = 0.0
        self._biome = SectorBiome.ORBIT

        # Cache de nebulosas por bioma para evitar reconstrução por frame
        self._nebulae_cache: dict[SectorBiome, tuple[pygame.Surface, pygame.Surface]] = {
            biome: (
                _build_nebula_surface(220, spec.nebula_a),
                _build_nebula_surface(190, spec.nebula_b),
            )
            for biome, spec in BIOME_SPECS.items()
        }
        self._planet_orbit = _build_planet_surface(42, (42, 62, 118), (140, 175, 240))
        self._planet_crimson = _build_planet_surface(48, (118, 32, 58), (240, 120, 145))

        self._neb_y_a = -100.0
        self._neb_y_b = height * 0.45
        self._planet_y = 80.0

    @property
    def biome(self) -> SectorBiome:
        return self._biome

    @property
    def bg_color(self) -> tuple[int, int, int]:
        return BIOME_SPECS[self._biome].bg_color

    def set_biome(self, biome: SectorBiome) -> None:
        self._biome = biome

    def update(self, dt: float) -> None:
        self._elapsed += dt
        self._grid_offset = (self._grid_offset + 52.0 * dt) % 64.0
        for star in self._stars:
            star.y += star.speed * dt
            if star.y >= self.height:
                star.y -= self.height

        self._neb_y_a += 7.0 * dt
        self._neb_y_b += 9.5 * dt
        self._planet_y += 5.0 * dt
        if self._neb_y_a > self.height + 220:
            self._neb_y_a = -440.0
        if self._neb_y_b > self.height + 200:
            self._neb_y_b = -380.0
        if self._planet_y > self.height + 160:
            self._planet_y = -180.0

    def draw(self, surface: pygame.Surface) -> None:
        spec = BIOME_SPECS[self._biome]
        neb_a, neb_b = self._nebulae_cache[self._biome]
        surface.blit(neb_a, (110, int(self._neb_y_a)))
        surface.blit(neb_b, (self.width - 510, int(self._neb_y_b)))

        if self._biome == SectorBiome.ORBIT:
            surface.blit(self._planet_orbit, (self.width - 250, int(self._planet_y)))
        elif self._biome == SectorBiome.CRIMSON_NEBULA:
            surface.blit(self._planet_crimson, (120, int(self._planet_y)))
        elif self._biome == SectorBiome.CYBER_CITADEL:
            # Grade cibernética sutil em movimento
            grid_col = (18, 48, 64)
            for x in range(0, self.width, 80):
                pygame.draw.line(surface, grid_col, (x, 0), (x, self.height), 1)
            y = int(self._grid_offset)
            while y < self.height:
                pygame.draw.line(surface, grid_col, (0, y), (self.width, y), 1)
                y += 64

        base_tint = spec.star_tint
        for star in self._stars:
            pulse = (0.78 + 0.22 * math.sin(self._elapsed * 2.5 + star.twinkle_phase)) * star.brightness
            color = (
                int(base_tint[0] * pulse),
                int(base_tint[1] * pulse),
                int(base_tint[2] * pulse),
            )
            pygame.draw.rect(
                surface,
                color,
                pygame.Rect(int(star.x), int(star.y), star.size, star.size),
            )


@dataclass
class _Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: float
    color: tuple[int, int, int]


@dataclass
class _FloatingText:
    x: float
    y: float
    vy: float
    text: str
    color: tuple[int, int, int]
    life: float
    max_life: float


@dataclass
class _Shockwave:
    x: float
    y: float
    radius: float
    max_radius: float
    life: float
    max_life: float
    color: tuple[int, int, int]


class VFXManager:
    """Gerencia partículas, textos flutuantes, ondas de choque e tremor de câmera."""

    def __init__(self) -> None:
        self._particles: list[_Particle] = []
        self._texts: list[_FloatingText] = []
        self._shockwaves: list[_Shockwave] = []
        self._shake_trauma = 0.0
        self._rng = random.Random(13)
        self._font = pygame.font.SysFont("monospace", 16, bold=True)

    def spawn_explosion(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        count: int = 16,
        speed_max: float = 210.0,
    ) -> None:
        for _ in range(count):
            angle = self._rng.uniform(0.0, math.tau)
            speed = self._rng.uniform(35.0, speed_max)
            life = self._rng.uniform(0.22, 0.55)
            self._particles.append(
                _Particle(
                    x=x,
                    y=y,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    life=life,
                    max_life=life,
                    size=self._rng.uniform(2.5, 5.0),
                    color=color,
                )
            )

    def spawn_shockwave(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        max_radius: float = 520.0,
        duration: float = 0.55,
    ) -> None:
        self._shockwaves.append(
            _Shockwave(
                x=x,
                y=y,
                radius=14.0,
                max_radius=max_radius,
                life=duration,
                max_life=duration,
                color=color,
            )
        )

    def spawn_floating_text(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int],
        life: float = 0.85,
    ) -> None:
        self._texts.append(
            _FloatingText(
                x=x,
                y=y,
                vy=-42.0,
                text=text,
                color=color,
                life=life,
                max_life=life,
            )
        )

    def add_shake(self, trauma: float) -> None:
        self._shake_trauma = min(1.0, self._shake_trauma + trauma)

    def shake_offset(self) -> tuple[int, int]:
        if self._shake_trauma <= 0.01:
            return (0, 0)
        magnitude = (self._shake_trauma ** 2) * 14.0
        return (
            int(self._rng.uniform(-magnitude, magnitude)),
            int(self._rng.uniform(-magnitude, magnitude)),
        )

    def update(self, dt: float) -> None:
        self._shake_trauma = max(0.0, self._shake_trauma - dt * 2.4)

        alive_particles: list[_Particle] = []
        for p in self._particles:
            p.life -= dt
            if p.life <= 0.0:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= 0.96
            p.vy *= 0.96
            alive_particles.append(p)
        self._particles = alive_particles

        alive_waves: list[_Shockwave] = []
        for w in self._shockwaves:
            w.life -= dt
            if w.life <= 0.0:
                continue
            progress = 1.0 - (w.life / w.max_life)
            w.radius = 14.0 + (w.max_radius - 14.0) * (1.0 - (1.0 - progress) ** 2)
            alive_waves.append(w)
        self._shockwaves = alive_waves

        alive_texts: list[_FloatingText] = []
        for t in self._texts:
            t.life -= dt
            if t.life <= 0.0:
                continue
            t.y += t.vy * dt
            alive_texts.append(t)
        self._texts = alive_texts

    def draw(self, surface: pygame.Surface) -> None:
        for w in self._shockwaves:
            ratio = max(0.0, w.life / w.max_life)
            width = max(1, int(6 * ratio))
            color = (
                int(w.color[0] * ratio),
                int(w.color[1] * ratio),
                int(w.color[2] * ratio),
            )
            pygame.draw.circle(surface, color, (int(w.x), int(w.y)), int(w.radius), width=width)

        for p in self._particles:
            ratio = max(0.0, p.life / p.max_life)
            radius = max(1, int(p.size * ratio))
            color = (
                int(p.color[0] * ratio),
                int(p.color[1] * ratio),
                int(p.color[2] * ratio),
            )
            pygame.draw.rect(
                surface,
                color,
                pygame.Rect(int(p.x - radius), int(p.y - radius), radius * 2, radius * 2),
            )

        for t in self._texts:
            ratio = max(0.0, t.life / t.max_life)
            img = self._font.render(t.text, True, t.color)
            img.set_alpha(int(255 * ratio))
            rect = img.get_rect(center=(int(t.x), int(t.y)))
            surface.blit(img, rect)

    def clear(self) -> None:
        self._particles.clear()
        self._texts.clear()
        self._shockwaves.clear()
        self._shake_trauma = 0.0
