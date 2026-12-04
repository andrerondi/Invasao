from __future__ import annotations

import pygame


class UIButton:
    """Botão interativo com estado de hover, foco visual e bordas arredondadas."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        accent: tuple[int, int, int] = (56, 224, 255),
        font_size: int = 24,
    ) -> None:
        self.rect = rect
        self.label = label
        self.accent = accent
        self.font = pygame.font.SysFont("sans", font_size, bold=True)
        self.hovered = False

    def update_hover(self, mouse_pos: tuple[int, int]) -> None:
        self.hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, mouse_pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(mouse_pos)

    def draw(self, surface: pygame.Surface) -> None:
        bg = (26, 38, 76) if self.hovered else (14, 20, 44)
        border = (255, 255, 255) if self.hovered else self.accent
        pygame.draw.rect(surface, bg, self.rect, border_radius=10)
        pygame.draw.rect(surface, border, self.rect, width=2, border_radius=10)

        text_color = (255, 255, 255) if self.hovered else self.accent
        img = self.font.render(self.label, True, text_color)
        surface.blit(img, img.get_rect(center=self.rect.center))
