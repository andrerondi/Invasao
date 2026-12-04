from __future__ import annotations

import pygame
from pygame.sprite import Group, Sprite

from invasao.core.settings import GameConfig


_SHIELD_TEMPLATE = [
    "..XXXXXXXXX..",
    ".XXXXXXXXXXX.",
    "XXXXXXXXXXXXX",
    "XXXXXXXXXXXXX",
    "XXXX.....XXXX",
    "XXX.......XXX",
]


class BarrierBlock(Sprite):
    """Bloco individual destrutível pertencente a uma barreira defensiva."""

    def __init__(self, x: int, y: int, size: int = 8) -> None:
        super().__init__()
        self.max_hp = 2
        self.hp = self.max_hp
        self.size = size
        self.image = pygame.Surface((size, size))
        self.image.fill((74, 245, 148))
        self.rect = self.image.get_rect(topleft=(x, y))

    def hit(self) -> bool:
        """Danifica o bloco e retorna True se ele foi destruído."""
        self.hp -= 1
        if self.hp <= 0:
            self.kill()
            return True
        self.image.fill((40, 145, 92))
        return False


def create_barriers(config: GameConfig, count: int = 4) -> Group:
    """Cria uma linha de barreiras destrutíveis acima da espaçonave."""
    group = Group()
    block_size = 8
    cols = len(_SHIELD_TEMPLATE[0])
    shield_width = cols * block_size
    y_start = config.screen_height - 155
    spacing = config.screen_width / (count + 1)

    for idx in range(count):
        center_x = int(spacing * (idx + 1))
        x_start = center_x - shield_width // 2
        for row_idx, row in enumerate(_SHIELD_TEMPLATE):
            for col_idx, ch in enumerate(row):
                if ch == "X":
                    group.add(
                        BarrierBlock(
                            x_start + col_idx * block_size,
                            y_start + row_idx * block_size,
                            size=block_size,
                        )
                    )
    return group
