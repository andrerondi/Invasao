from __future__ import annotations

import math
import pygame
from pygame.sprite import Sprite

from invasao.core.settings import GameConfig, HangarUpgradeId, SHIP_SPECS, ShipClass, UpgradeKind
from invasao.core.sprites import PowerUpKind, SpriteAtlas
from invasao.entities.bullet import Bullet


class Player(Sprite):
    """Espaçonave do jogador com classes, Dash, power-ups, drones e upgrades permanentes."""

    def __init__(
        self,
        config: GameConfig,
        atlas: SpriteAtlas,
        ship_class: ShipClass = ShipClass.INTERCEPTOR,
        player_id: int = 1,
    ) -> None:
        super().__init__()
        self.config = config
        self.atlas = atlas
        self.ship_class = ship_class
        self.player_id = player_id
        self.image = atlas.p2_ship if player_id == 2 else atlas.ships[ship_class]
        self.rect = self.image.get_rect()
        self._tag_font = pygame.font.SysFont("monospace", 12, bold=True)

        self.x = float(config.screen_width // 2)
        self.y = float(config.screen_height - 46)
        self.rect.center = (int(self.x), int(self.y))

        self.moving_left = False
        self.moving_right = False
        self.firing = False
        self._last_direction = 1

        self.fire_timer = 0.0
        self.invuln_timer = 0.0
        self.has_shield = False

        # Power-ups temporários
        self.double_shot_timer = 0.0
        self.triple_shot_timer = 0.0
        self.rapid_fire_timer = 0.0
        self.laser_timer = 0.0
        self.magnet_timer = 0.0
        self.overdrive_timer = 0.0

        # Dash
        self.dash_timer = 0.0
        self.dash_cooldown_timer = 0.0
        self.dash_direction = 1

        # Upgrades permanentes da partida (Roguelite)
        self.fire_rate_mult = 1.0
        self.speed_mult = 1.0
        self.dash_cd_mult = 1.0
        self.bonus_pierce = 0
        self.wingmen_count = 0
        self.recharge_shield_each_wave = False
        self.emp_charge_mult = 1.0

        self._anim_timer = 0.0

    def set_ship_class(self, ship_class: ShipClass) -> None:
        self.ship_class = ship_class
        self.image = self.atlas.p2_ship if self.player_id == 2 else self.atlas.ships[ship_class]
        self.rect = self.image.get_rect(center=(int(self.x), int(self.y)))

    def reset_position(self, x_override: float | None = None) -> None:
        self.x = float(self.config.screen_width // 2 if x_override is None else x_override)
        self.y = float(self.config.screen_height - 46)
        self.rect.center = (int(self.x), int(self.y))

    def reset_full(self, ship_class: ShipClass | None = None, x_override: float | None = None) -> None:
        if ship_class is not None:
            self.set_ship_class(ship_class)
        self.reset_position(x_override=x_override)
        self.moving_left = False
        self.moving_right = False
        self.firing = False
        self._last_direction = 1

        self.fire_timer = 0.0
        self.invuln_timer = 0.0
        spec = SHIP_SPECS[self.ship_class]
        self.has_shield = spec.starts_with_shield

        self.double_shot_timer = 0.0
        self.triple_shot_timer = 0.0
        self.rapid_fire_timer = 0.0
        self.laser_timer = 0.0
        self.magnet_timer = 0.0
        self.overdrive_timer = 0.0

        self.dash_timer = 0.0
        self.dash_cooldown_timer = 0.0
        self.dash_direction = 1

        self.fire_rate_mult = 1.0
        self.speed_mult = 1.0
        self.dash_cd_mult = 1.0
        self.bonus_pierce = 0
        self.wingmen_count = 0
        self.recharge_shield_each_wave = False
        self.emp_charge_mult = 1.0

    def trigger_dash(self) -> bool:
        """Ativa Dash tático se disponível; retorna True se ativado."""
        if self.dash_cooldown_timer > 0.0 or self.dash_timer > 0.0:
            return False
        direction = (1 if self.moving_right else 0) - (1 if self.moving_left else 0)
        if direction == 0:
            direction = self._last_direction
        self.dash_direction = direction
        self.dash_timer = self.config.dash_duration
        self.dash_cooldown_timer = self.config.dash_cooldown * self.dash_cd_mult
        self.invuln_timer = max(self.invuln_timer, self.config.dash_duration + 0.08)
        return True

    def update(self, dt: float) -> None:
        self._anim_timer += dt
        self.fire_timer = max(0.0, self.fire_timer - dt)
        self.invuln_timer = max(0.0, self.invuln_timer - dt)
        self.double_shot_timer = max(0.0, self.double_shot_timer - dt)
        self.triple_shot_timer = max(0.0, self.triple_shot_timer - dt)
        self.rapid_fire_timer = max(0.0, self.rapid_fire_timer - dt)
        self.laser_timer = max(0.0, self.laser_timer - dt)
        self.magnet_timer = max(0.0, self.magnet_timer - dt)
        self.overdrive_timer = max(0.0, self.overdrive_timer - dt)
        self.dash_cooldown_timer = max(0.0, self.dash_cooldown_timer - dt)

        spec = SHIP_SPECS[self.ship_class]
        base_speed = spec.speed * self.speed_mult

        if self.dash_timer > 0.0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            self.x += self.dash_direction * base_speed * self.config.dash_speed_mult * dt
        else:
            direction = (1 if self.moving_right else 0) - (1 if self.moving_left else 0)
            if direction != 0:
                self._last_direction = direction
                self.x += direction * base_speed * dt

        half_w = self.rect.width / 2.0 + 12.0
        self.x = max(half_w, min(self.config.screen_width - half_w, self.x))
        self.rect.center = (int(self.x), int(self.y))

    def can_fire(self, current_bullet_count: int) -> bool:
        return self.fire_timer <= 0.0 and current_bullet_count < self.config.max_player_bullets

    def drone_positions(self) -> list[tuple[float, float]]:
        """Calcula posições orbitais dos drones aliados."""
        if self.wingmen_count <= 0:
            return []
        offsets = [-46.0, 46.0] if self.wingmen_count >= 2 else [-44.0]
        bob = math.sin(self._anim_timer * 5.0) * 4.0
        return [(self.x + ox, self.y + 4.0 + bob) for ox in offsets[: self.wingmen_count]]

    def spawn_bullets(self) -> list[Bullet]:
        spec = SHIP_SPECS[self.ship_class]
        base_cd = (
            self.config.rapid_fire_cooldown
            if (self.rapid_fire_timer > 0.0 or self.overdrive_timer > 0.0)
            else spec.fire_cooldown
        )
        od_mult = 0.80 if self.overdrive_timer > 0.0 else 1.0
        self.fire_timer = max(0.06, base_cd * self.fire_rate_mult * od_mult)
        speed = -self.config.player_bullet_speed
        top_y = self.rect.top - 4

        is_laser = self.laser_timer > 0.0
        pierce = (4 if is_laser else 1) + self.bonus_pierce
        b_width = 6 if is_laser else 4
        b_height = 24 if is_laser else 16

        bullets: list[Bullet] = []
        if self.overdrive_timer > 0.0:
            items.append(("OVERDRIVE", self.overdrive_timer, p.accent_gold))
        if self.triple_shot_timer > 0.0:
            color = (150, 255, 255) if is_laser else self.config.palette.accent_magenta
            bullets.extend(
                [
                    Bullet(self.x, top_y, 0.0, speed, color, width=b_width, height=b_height, pierce=pierce),
                    Bullet(self.x - 14, top_y + 4, -95.0, speed * 0.96, color, width=b_width, height=b_height, pierce=pierce),
                    Bullet(self.x + 14, top_y + 4, 95.0, speed * 0.96, color, width=b_width, height=b_height, pierce=pierce),
                ]
            )
        elif self.double_shot_timer > 0.0:
            color = (150, 255, 255) if is_laser else spec.accent
            bullets.extend(
                [
                    Bullet(self.x - 14, top_y + 4, 0.0, speed, color, width=b_width, height=b_height, pierce=pierce),
                    Bullet(self.x + 14, top_y + 4, 0.0, speed, color, width=b_width, height=b_height, pierce=pierce),
                ]
            )
        else:
            color = (150, 255, 255) if is_laser else spec.accent
            bullets.append(
                Bullet(self.x, top_y, 0.0, speed, color, width=b_width, height=b_height, pierce=pierce)
            )

        for dx, dy in self.drone_positions():
            bullets.append(
                Bullet(dx, dy - 10, 0.0, speed * 0.95, self.config.palette.accent_cyan, width=3, height=12, pierce=1 + self.bonus_pierce)
            )

        return bullets

    def apply_powerup(self, kind: PowerUpKind) -> None:
        duration = self.config.powerup_duration
        if kind == PowerUpKind.DOUBLE:
            self.double_shot_timer = duration
        elif kind == PowerUpKind.TRIPLE:
            self.triple_shot_timer = duration
        elif kind == PowerUpKind.RAPID:
            self.rapid_fire_timer = duration
        elif kind == PowerUpKind.SHIELD:
            self.has_shield = True
        elif kind == PowerUpKind.LASER:
            self.laser_timer = duration
        elif kind == PowerUpKind.MAGNET:
            self.magnet_timer = duration + 3.0

    def apply_hangar_bonuses(self, hangar_levels: dict[str, int]) -> None:
        """Aplica melhorias permanentes compradas no Hangar ao iniciar partida."""
        emp_lv = hangar_levels.get(HangarUpgradeId.EMP_CAPACITOR.value, 0)
        wpn_lv = hangar_levels.get(HangarUpgradeId.WEAPON_CORE.value, 0)
        dash_lv = hangar_levels.get(HangarUpgradeId.DASH_THRUSTER.value, 0)
        if emp_lv > 0:
            self.emp_charge_mult *= 1.0 + 0.15 * emp_lv
        if wpn_lv > 0:
            self.fire_rate_mult *= max(0.75, 1.0 - 0.07 * wpn_lv)
        if dash_lv > 0:
            self.dash_cd_mult *= max(0.55, 1.0 - 0.14 * dash_lv)

    def apply_upgrade(self, kind: UpgradeKind) -> None:
        """Aplica melhoria permanente Roguelite para a partida atual."""
        if kind == UpgradeKind.FIRE_RATE:
            self.fire_rate_mult = max(0.50, self.fire_rate_mult * 0.84)
        elif kind == UpgradeKind.WINGMAN:
            self.wingmen_count = min(2, self.wingmen_count + 1)
        elif kind == UpgradeKind.RECHARGE_SHIELD:
            self.recharge_shield_each_wave = True
            self.has_shield = True
        elif kind == UpgradeKind.PIERCING:
            self.bonus_pierce += 1
        elif kind == UpgradeKind.THRUSTERS:
            self.speed_mult = min(1.6, self.speed_mult * 1.15)
            self.dash_cd_mult = max(0.45, self.dash_cd_mult * 0.75)
        elif kind == UpgradeKind.EMP_OVERCHARGE:
            self.emp_charge_mult += 0.50

    def active_powerups(self) -> list[tuple[str, float, tuple[int, int, int]]]:
        items: list[tuple[str, float, tuple[int, int, int]]] = []
        p = self.config.palette
        if self.overdrive_timer > 0.0:
            items.append(("OVERDRIVE", self.overdrive_timer, p.accent_gold))
        if self.triple_shot_timer > 0.0:
            items.append(("3X", self.triple_shot_timer, p.accent_magenta))
        elif self.double_shot_timer > 0.0:
            items.append(("2X", self.double_shot_timer, p.accent_cyan))
        if self.rapid_fire_timer > 0.0:
            items.append(("RF", self.rapid_fire_timer, p.accent_gold))
        if self.laser_timer > 0.0:
            items.append(("LASER", self.laser_timer, (150, 255, 255)))
        if self.magnet_timer > 0.0:
            items.append(("ÍMÃ", self.magnet_timer, (180, 140, 255)))
        return items

    def draw(self, surface: pygame.Surface, show_tag: bool = False) -> None:
        if self.invuln_timer > 0.0 and self.dash_timer <= 0.0 and int(self.invuln_timer * 14) % 2 == 0:
            return

        # Drones aliados
        for dx, dy in self.drone_positions():
            drone_rect = self.atlas.drone.get_rect(center=(int(dx), int(dy)))
            surface.blit(self.atlas.drone, drone_rect)

        flame_len = 8 + int((self._anim_timer * 24) % 2) * 5
        if self.dash_timer > 0.0:
            flame_len += 10
        flame_pts = [
            (self.rect.centerx - 6, self.rect.bottom - 2),
            (self.rect.centerx + 6, self.rect.bottom - 2),
            (self.rect.centerx, self.rect.bottom + flame_len),
        ]
        pygame.draw.polygon(surface, (255, 168, 56), flame_pts)

        surface.blit(self.image, self.rect)

        if self.overdrive_timer > 0.0:
            pygame.draw.circle(
                surface,
                self.config.palette.accent_gold,
                self.rect.center,
                max(self.rect.width, self.rect.height) // 2 + 11,
                width=2,
            )

        if self.has_shield:
            pygame.draw.circle(
                surface,
                self.config.palette.accent_green,
                self.rect.center,
                max(self.rect.width, self.rect.height) // 2 + 7,
                width=2,
            )

        if show_tag:
            tag_color = self.config.palette.accent_magenta if self.player_id == 2 else self.config.palette.accent_cyan
            tag = self._tag_font.render(f"P{self.player_id}", True, tag_color)
            surface.blit(tag, tag.get_rect(midtop=(self.rect.centerx, self.rect.bottom + 4)))
