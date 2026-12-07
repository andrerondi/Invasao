from __future__ import annotations

import math
import pygame
from pygame.sprite import Sprite

from invasao.core.settings import BossKind, GameConfig
from invasao.core.sprites import AlienKind, SpriteAtlas
from invasao.entities.bullet import Bullet


ALIEN_STATS: dict[AlienKind, tuple[int, int, tuple[int, int, int]]] = {
    # kind: (hp, base_points, explosion_color)
    AlienKind.SCOUT: (1, 50, (74, 245, 148)),
    AlienKind.SHOOTER: (1, 100, (244, 92, 184)),
    AlienKind.TANK: (2, 180, (255, 196, 64)),
    AlienKind.DIVER: (1, 140, (255, 148, 56)),
    AlienKind.SPLITTER: (2, 200, (56, 224, 255)),
    AlienKind.SHIELD_BEARER: (2, 220, (74, 245, 148)),
}


class Alien(Sprite):
    """Inimigo da frota com animação, suporte a mergulho, divisão e aura de Escudeiro."""

    def __init__(
        self,
        kind: AlienKind,
        x: float,
        y: float,
        atlas: SpriteAtlas,
        extra_hp: int = 0,
    ) -> None:
        super().__init__()
        self.kind = kind
        self.atlas = atlas
        base_hp, self.points, self.color = ALIEN_STATS[kind]
        self.max_hp = base_hp + extra_hp
        self.hp = self.max_hp
        self.protected = False

        self._frames = atlas.aliens[kind]
        self._flash_frames = atlas.aliens_flash[kind]
        self._frame_idx = 0
        self._flash_timer = 0.0

        self.image = self._frames[0]
        self.rect = self.image.get_rect(topleft=(int(x), int(y)))
        self.x = float(self.rect.x)
        self.y = float(self.rect.y)

        # Estado de mergulho (para Diver)
        self.is_diving = False
        self.dive_vx = 0.0
        self.dive_vy = 0.0
        self.dive_phase = 0.0

    def start_dive(self, target_x: float) -> None:
        self.is_diving = True
        dx = target_x - self.rect.centerx
        self.dive_vx = max(-220.0, min(220.0, dx * 0.85))
        self.dive_vy = 250.0
        self.dive_phase = 0.0

    def update_dive(self, dt: float) -> None:
        self.dive_phase += dt * 7.0
        sway = math.sin(self.dive_phase) * 120.0
        self.x += (self.dive_vx + sway) * dt
        self.y += self.dive_vy * dt
        self.rect.x = round(self.x)
        self.rect.y = round(self.y)

    def sync_animation(self, frame_idx: int, dt: float) -> None:
        self._frame_idx = frame_idx % len(self._frames)
        self._flash_timer = max(0.0, self._flash_timer - dt)
        if self._flash_timer > 0.0:
            self.image = self._flash_frames[self._frame_idx]
        else:
            self.image = self._frames[self._frame_idx]

    def move(self, dx: float, dy: float = 0.0) -> None:
        self.x += dx
        self.y += dy
        self.rect.x = round(self.x)
        self.rect.y = round(self.y)

    def take_damage(self, damage: int = 1) -> bool:
        self.hp -= damage
        if self.hp <= 0:
            self.kill()
            return True
        self._flash_timer = 0.12
        return False


class Asteroid(Sprite):
    """Asteroide espacial destrutível que cruza o setor e dropa cristais."""

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        atlas: SpriteAtlas,
        large: bool = False,
    ) -> None:
        super().__init__()
        self.large = large
        self._normal_image = atlas.asteroid_large if large else atlas.asteroid_small
        self._flash_image = atlas.asteroid_large_flash if large else atlas.asteroid_small_flash
        self.image = self._normal_image
        self.rect = self.image.get_rect(center=(int(x), int(y)))
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.max_hp = 3 if large else 2
        self.hp = self.max_hp
        self.points = 130 if large else 80
        self._flash_timer = 0.0

    def update(self, dt: float, config: GameConfig) -> None:
        self._flash_timer = max(0.0, self._flash_timer - dt)
        self.image = self._flash_image if self._flash_timer > 0.0 else self._normal_image

        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rect.center = (int(self.x), int(self.y))

        if (
            self.rect.top > config.screen_height + 40
            or self.rect.right < -60
            or self.rect.left > config.screen_width + 60
        ):
            self.kill()

    def take_damage(self, damage: int = 1) -> bool:
        self.hp -= damage
        if self.hp <= 0:
            self.kill()
            return True
        self._flash_timer = 0.10
        return False


class Crystal(Sprite):
    """Cristal galáctico colecionável usado para comprar melhorias no Hangar."""

    def __init__(self, x: float, y: float, atlas: SpriteAtlas, value: int = 1) -> None:
        super().__init__()
        self.image = atlas.crystal
        self.rect = self.image.get_rect(center=(int(x), int(y)))
        self.x = float(x)
        self.y = float(y)
        self.value = value
        self.speed = 135.0

    def update(self, dt: float, screen_height: int) -> None:
        self.y += self.speed * dt
        self.rect.center = (int(self.x), int(self.y))
        if self.rect.top > screen_height + 24:
            self.kill()

    def pull_toward(self, target_x: float, target_y: float, pull_speed: float, dt: float) -> None:
        dx = target_x - self.x
        dy = target_y - self.y
        dist = math.hypot(dx, dy)
        if dist > 1.0:
            self.x += (dx / dist) * pull_speed * dt
            self.y += (dy / dist) * pull_speed * dt
            self.rect.center = (int(self.x), int(self.y))


class UFO(Sprite):
    """Disco voador bônus que atravessa o topo da tela periodicamente."""

    def __init__(self, config: GameConfig, atlas: SpriteAtlas, direction: int) -> None:
        super().__init__()
        self.config = config
        self.direction = 1 if direction >= 0 else -1
        self.image = atlas.ufo
        self.rect = self.image.get_rect()
        self.points = 350

        start_x = -self.rect.width / 2.0 if self.direction > 0 else config.screen_width + self.rect.width / 2.0
        self.x = float(start_x)
        self.base_y = 66.0
        self.y = self.base_y
        self._elapsed = 0.0
        self.rect.center = (int(self.x), int(self.y))

    def update(self, dt: float) -> None:
        self._elapsed += dt
        self.x += self.direction * self.config.ufo_speed * dt
        self.y = self.base_y + math.sin(self._elapsed * 4.0) * 6.0
        self.rect.center = (int(self.x), int(self.y))

        margin = self.rect.width + 20
        if (self.direction > 0 and self.rect.left > self.config.screen_width + margin) or (
            self.direction < 0 and self.rect.right < -margin
        ):
            self.kill()


class Boss(Sprite):
    """Chefe de onda com 3 variantes únicas: Nave-Mãe, Gêmeos Cibernéticos e Dreadnought."""

    def __init__(
        self,
        config: GameConfig,
        atlas: SpriteAtlas,
        wave: int,
        kind: BossKind = BossKind.MOTHERSHIP,
        twin_index: int = 0,
    ) -> None:
        super().__init__()
        self.config = config
        self.atlas = atlas
        self.wave = wave
        self.kind = kind
        self.twin_index = twin_index

        if kind == BossKind.TWIN_HUNTERS:
            self._normal_image = atlas.twin_boss
            self._flash_image = atlas.twin_boss_flash
            self.max_hp = 20 + (wave // config.boss_every_n_waves) * 8
            self.points = 1100 + wave * 120
            self.speed = 195.0 + wave * 6.0
            start_x = config.screen_width * (0.28 if twin_index == 0 else 0.72)
            self.direction = 1 if twin_index == 0 else -1
            self.label = "GÊMEOS CIBERNÉTICOS"
        elif kind == BossKind.DREADNOUGHT:
            self._normal_image = atlas.dreadnought
            self._flash_image = atlas.dreadnought_flash
            self.max_hp = 46 + (wave // config.boss_every_n_waves) * 14
            self.points = 2600 + wave * 200
            self.speed = 118.0 + wave * 4.0
            start_x = config.screen_width / 2.0
            self.direction = 1
            self.label = "DREADNOUGHT COLOSSAL"
        else:
            self._normal_image = atlas.boss
            self._flash_image = atlas.boss_flash
            self.max_hp = 26 + (wave // config.boss_every_n_waves) * 12
            self.points = 1500 + wave * 150
            self.speed = 150.0 + wave * 8.0
            start_x = config.screen_width / 2.0
            self.direction = 1
            self.label = "NAVE-MÃE"

        self.hp = self.max_hp
        self.image = self._normal_image
        self.rect = self.image.get_rect(midtop=(int(start_x), 108))

        self.x = float(self.rect.centerx)
        self.y = float(self.rect.centery)
        self._fire_timer = 1.1 if twin_index == 0 else 1.5
        self._flash_timer = 0.0
        self._pattern_index = 0

        # Mega-laser do Dreadnought
        self.laser_cooldown = 4.6
        self.laser_charge_timer = 0.0
        self.laser_active_timer = 0.0

    def laser_beam_rect(self) -> pygame.Rect | None:
        """Retorna a hitbox letal do Mega-Laser do Dreadnought quando ativo."""
        if self.kind != BossKind.DREADNOUGHT or self.laser_active_timer <= 0.0:
            return None
        width = 34
        return pygame.Rect(
            int(self.x - width // 2),
            self.rect.bottom - 4,
            width,
            self.config.screen_height - self.rect.bottom,
        )

    def update(self, dt: float) -> list[Bullet]:
        self._flash_timer = max(0.0, self._flash_timer - dt)
        self.image = self._flash_image if self._flash_timer > 0.0 else self._normal_image

        # Dreadnought desacelera durante carga/disparo do Mega-Laser
        move_mult = 0.28 if (self.laser_charge_timer > 0.0 or self.laser_active_timer > 0.0) else 1.0
        self.x += self.direction * self.speed * move_mult * dt
        half_w = self.rect.width / 2.0 + 32.0
        if self.x >= self.config.screen_width - half_w:
            self.x = self.config.screen_width - half_w
            self.direction = -1
        elif self.x <= half_w:
            self.x = half_w
            self.direction = 1
        self.rect.center = (int(self.x), int(self.y))

        # Ciclo de Mega-Laser para Dreadnought
        if self.kind == BossKind.DREADNOUGHT:
            if self.laser_active_timer > 0.0:
                self.laser_active_timer = max(0.0, self.laser_active_timer - dt)
            elif self.laser_charge_timer > 0.0:
                self.laser_charge_timer -= dt
                if self.laser_charge_timer <= 0.0:
                    self.laser_active_timer = 0.65
                    self.laser_cooldown = 4.8
            else:
                self.laser_cooldown -= dt
                if self.laser_cooldown <= 0.0:
                    self.laser_charge_timer = 1.15

        self._fire_timer -= dt
        bullets: list[Bullet] = []
        if self._fire_timer <= 0.0 and self.laser_active_timer <= 0.0:
            bullets = self._fire_pattern()
            rage = 0.72 if self.hp < self.max_hp * 0.45 else 1.0
            base_cd = 0.92 if self.kind == BossKind.TWIN_HUNTERS else 1.05
            self._fire_timer = base_cd * rage
        return bullets

    def _fire_pattern(self) -> list[Bullet]:
        self._pattern_index = (self._pattern_index + 1) % 2
        color = self.config.palette.accent_red
        origin_y = self.rect.bottom + 4
        speed_y = self.config.enemy_bullet_speed * 1.08

        if self.kind == BossKind.TWIN_HUNTERS:
            # Rajadas cruzadas diagonais
            vx_dir = 95.0 if self.twin_index == 0 else -95.0
            return [
                Bullet(self.x, origin_y, 0.0, speed_y, self.config.palette.accent_magenta, is_enemy=True, width=5, height=16),
                Bullet(self.x, origin_y, vx_dir, speed_y * 0.95, self.config.palette.accent_magenta, is_enemy=True, width=5, height=16),
            ]

        if self.kind == BossKind.DREADNOUGHT:
            if self._pattern_index == 0:
                angles = (-190.0, -95.0, 0.0, 95.0, 190.0)
                return [
                    Bullet(self.x, origin_y, vx, speed_y * 1.05, self.config.palette.accent_gold, is_enemy=True, width=6, height=16)
                    for vx in angles
                ]
            return [
                Bullet(self.x - 58, origin_y, -35.0, speed_y * 1.15, color, is_enemy=True, width=6, height=18),
                Bullet(self.x + 58, origin_y, 35.0, speed_y * 1.15, color, is_enemy=True, width=6, height=18),
            ]

        # MOTHERSHIP padrão
        if self._pattern_index == 0:
            angles = (-150.0, -75.0, 0.0, 75.0, 150.0)
            return [
                Bullet(self.x, origin_y, vx, speed_y, color, is_enemy=True, width=6, height=16)
                for vx in angles
            ]
        return [
            Bullet(self.x - 42, origin_y, 0.0, speed_y * 1.12, color, is_enemy=True, width=6, height=18),
            Bullet(self.x + 42, origin_y, 0.0, speed_y * 1.12, color, is_enemy=True, width=6, height=18),
        ]

    def take_damage(self, damage: int = 1) -> bool:
        self.hp -= damage
        if self.hp <= 0:
            self.kill()
            return True
        self._flash_timer = 0.08
        return False


class PowerUp(Sprite):
    """Cápsula de melhoria que cai em direção ao jogador."""

    def __init__(self, kind: PowerUpKind, x: float, y: float, atlas: SpriteAtlas, speed: float) -> None:
        super().__init__()
        self.kind = kind
        self.image = atlas.powerups[kind]
        self.rect = self.image.get_rect(center=(int(x), int(y)))
        self.x = float(x)
        self.y = float(y)
        self.speed = speed

    def update(self, dt: float, screen_height: int) -> None:
        self.y += self.speed * dt
        self.rect.center = (int(self.x), int(self.y))
        if self.rect.top > screen_height + 20:
            self.kill()

    def pull_toward(self, target_x: float, target_y: float, pull_speed: float, dt: float) -> None:
        dx = target_x - self.x
        dy = target_y - self.y
        dist = math.hypot(dx, dy)
        if dist > 1.0:
            self.x += (dx / dist) * pull_speed * dt
            self.y += (dy / dist) * pull_speed * dt
            self.rect.center = (int(self.x), int(self.y))
