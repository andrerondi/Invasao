from __future__ import annotations

import pygame
from pygame.sprite import Sprite

from invasao.core.settings import GameConfig


class Bullet(Sprite):
    """Projétil vetorial com suporte a perfuração e disparos de jogador/inimigos."""

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        color: tuple[int, int, int],
        is_enemy: bool = False,
        width: int = 4,
        height: int = 16,
        pierce: int = 1,
    ) -> None:
        super().__init__()
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.is_enemy = is_enemy
        self.color = color
        self.pierce = max(1, pierce)
        self.hit_ids: set[int] = set()

        self.image = pygame.Surface((width + 4, height + 4), pygame.SRCALPHA)
        glow_color = (*color, 95)
        core_color = (255, 255, 255, 255)
        pygame.draw.rect(
            self.image,
            glow_color,
            pygame.Rect(0, 0, width + 4, height + 4),
            border_radius=3,
        )
        pygame.draw.rect(
            self.image,
            (*color, 255),
            pygame.Rect(2, 2, width, height),
            border_radius=2,
        )
        pygame.draw.rect(
            self.image,
            core_color,
            pygame.Rect(2 + max(0, width // 4), 3, max(2, width // 2), max(4, height - 4)),
            border_radius=1,
        )
        self.rect = self.image.get_rect(center=(int(self.x), int(self.y)))

    def register_hit(self, target_id: int) -> bool:
        """Registra acerto em um alvo; retorna False se já atingido (perfuração) ou True se válido."""
        if target_id in self.hit_ids:
            return False
        self.hit_ids.add(target_id)
        self.pierce -= 1
        if self.pierce <= 0:
            self.kill()
        return True

    def update(self, dt: float, config: GameConfig) -> None:
        """Move o projétil com delta time e remove se sair da tela."""
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rect.center = (int(self.x), int(self.y))

        if (
            self.rect.bottom < -20
            or self.rect.top > config.screen_height + 20
            or self.rect.right < -20
            or self.rect.left > config.screen_width + 20
        ):
            self.kill()
