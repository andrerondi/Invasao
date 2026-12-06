from __future__ import annotations

import pygame

from invasao.core.persistence import ACHIEVEMENT_CATALOG
from invasao.core.settings import (
    DIFFICULTY_PROFILES,
    GameConfig,
    GameState,
    SHIP_SPECS,
    UPGRADE_SPECS,
)
from invasao.core.sprites import AlienKind, PowerUpKind
from invasao.core.vfx import create_scanline_surface
from invasao.entities.alien import ALIEN_STATS
from invasao.game.world import GameWorld
from invasao.ui.components import UIButton


class GameRenderer:
    """Renderiza mundo, HUD completa, seletores do menu, upgrades, bestiário e overlays."""

    def __init__(self, config: GameConfig) -> None:
        self.config = config
        self.scene_surface = pygame.Surface((config.screen_width, config.screen_height))
        self.scanlines_surface = create_scanline_surface(config.screen_width, config.screen_height)

        self.font_title = pygame.font.SysFont("sans", 60, bold=True)
        self.font_subtitle = pygame.font.SysFont("sans", 20, bold=True)
        self.font_hud = pygame.font.SysFont("monospace", 19, bold=True)
        self.font_small = pygame.font.SysFont("monospace", 14, bold=True)
        self.font_banner = pygame.font.SysFont("sans", 36, bold=True)

        cx = config.screen_width // 2
        cy = config.screen_height // 2

        self.connected_pads = 0
        self.pause_focus = 0
        self.upgrade_focus = 0
        self.gameover_focus = 0

        # Menu principal
        self.menu_ship_btn = UIButton(
            pygame.Rect(cx - 375, 336, 240, 44),
            "NAVE",
            accent=config.palette.accent_cyan,
            font_size=16,
        )
        self.menu_diff_btn = UIButton(
            pygame.Rect(cx - 120, 336, 240, 44),
            "DIFICULDADE",
            accent=config.palette.accent_gold,
            font_size=16,
        )
        self.menu_coop_btn = UIButton(
            pygame.Rect(cx + 135, 336, 240, 44),
            "1P SOLO",
            accent=config.palette.accent_magenta,
            font_size=16,
        )
        self.menu_play_btn = UIButton(
            pygame.Rect(cx - 145, 530, 290, 50),
            "JOGAR  [ENTER]",
            accent=config.palette.accent_green,
            font_size=22,
        )
        self.menu_bestiary_btn = UIButton(
            pygame.Rect(cx - 310, 594, 290, 44),
            "GUIA & CONQUISTAS  [G]",
            accent=config.palette.accent_cyan,
            font_size=17,
        )
        self.menu_quit_btn = UIButton(
            pygame.Rect(cx + 20, 594, 290, 44),
            "SAIR  [ESC]",
            accent=config.palette.accent_red,
            font_size=18,
        )

        # Bestiário / Guia
        self.bestiary_back_btn = UIButton(
            pygame.Rect(cx - 135, config.screen_height - 74, 270, 44),
            "VOLTAR AO MENU  [ESC]",
            accent=config.palette.accent_cyan,
            font_size=18,
        )

        # Pausa
        self.pause_resume_btn = UIButton(
            pygame.Rect(cx - 135, cy - 34, 270, 46),
            "CONTINUAR  [P]",
            accent=config.palette.accent_cyan,
            font_size=20,
        )
        self.pause_restart_btn = UIButton(
            pygame.Rect(cx - 135, cy + 24, 270, 46),
            "REINICIAR  [R]",
            accent=config.palette.accent_gold,
            font_size=20,
        )
        self.pause_menu_btn = UIButton(
            pygame.Rect(cx - 135, cy + 82, 270, 46),
            "MENU PRINCIPAL",
            accent=config.palette.accent_red,
            font_size=20,
        )

        # Cards de Upgrade (3 colunas)
        card_w, card_h = 300, 210
        gap = 28
        start_x = cx - (card_w * 3 + gap * 2) // 2
        self.upgrade_buttons: list[UIButton] = [
            UIButton(
                pygame.Rect(start_x + i * (card_w + gap), cy - 85, card_w, card_h),
                f"[{i + 1}]",
                accent=config.palette.accent_cyan,
                font_size=18,
            )
            for i in range(3)
        ]

        # Game Over
        self.gameover_retry_btn = UIButton(
            pygame.Rect(cx - 300, config.screen_height - 108, 280, 46),
            "JOGAR NOVAMENTE  [ENTER]",
            accent=config.palette.accent_green,
            font_size=18,
        )
        self.gameover_menu_btn = UIButton(
            pygame.Rect(cx + 20, config.screen_height - 108, 280, 46),
            "MENU PRINCIPAL  [ESC]",
            accent=config.palette.accent_cyan,
            font_size=18,
        )

    def update_hover(self, state: GameState, mouse_pos: tuple[int, int]) -> None:
        if state == GameState.MENU:
            for btn in (
                self.menu_ship_btn,
                self.menu_diff_btn,
                self.menu_coop_btn,
                self.menu_play_btn,
                self.menu_bestiary_btn,
                self.menu_quit_btn,
            ):
                btn.update_hover(mouse_pos)
        elif state == GameState.BESTIARY:
            self.bestiary_back_btn.update_hover(mouse_pos)
        elif state == GameState.PAUSED:
            for idx, btn in enumerate((self.pause_resume_btn, self.pause_restart_btn, self.pause_menu_btn)):
                btn.update_hover(mouse_pos)
                if idx == self.pause_focus and self.connected_pads > 0:
                    btn.hovered = True
        elif state == GameState.UPGRADE:
            for idx, btn in enumerate(self.upgrade_buttons):
                btn.update_hover(mouse_pos)
                if idx == self.upgrade_focus and self.connected_pads > 0:
                    btn.hovered = True
        elif state == GameState.GAME_OVER:
            for idx, btn in enumerate((self.gameover_retry_btn, self.gameover_menu_btn)):
                btn.update_hover(mouse_pos)
                if idx == self.gameover_focus and self.connected_pads > 0:
                    btn.hovered = True

    def render(self, screen: pygame.Surface, world: GameWorld) -> None:
        p = self.config.palette
        self.scene_surface.fill(p.bg_deep)
        world.starfield.draw(self.scene_surface)

        if world.state == GameState.MENU:
            self._draw_menu(self.scene_surface, world)
            self._draw_audio_footer(self.scene_surface, world)
            self._blit_final(screen, self.scene_surface, world, shake=(0, 0))
            return

        if world.state == GameState.BESTIARY:
            self._draw_bestiary(self.scene_surface, world)
            self._blit_final(screen, self.scene_surface, world, shake=(0, 0))
            return

        # Entidades da partida
        world.barriers.draw(self.scene_surface)
        world.powerups.draw(self.scene_surface)
        world.player_bullets.draw(self.scene_surface)
        world.enemy_bullets.draw(self.scene_surface)
        world.aliens.draw(self.scene_surface)
        world.divers.draw(self.scene_surface)
        world.ufo_group.draw(self.scene_surface)
        world.boss_group.draw(self.scene_surface)

        if world.state != GameState.GAME_OVER:
            for actor in world.active_players():
                actor.draw(self.scene_surface, show_tag=world.coop_enabled)

        world.vfx.draw(self.scene_surface)
        self._draw_hud(self.scene_surface, world)
        self._draw_wave_banner(self.scene_surface, world)
        self._draw_achievement_toast(self.scene_surface, world)

        shake = world.vfx.shake_offset() if world.state == GameState.PLAYING else (0, 0)
        self._blit_final(screen, self.scene_surface, world, shake=shake)

        if world.state == GameState.PAUSED:
            self._draw_pause_overlay(screen, world)
        elif world.state == GameState.UPGRADE:
            self._draw_upgrade_overlay(screen, world)
        elif world.state == GameState.GAME_OVER:
            self._draw_game_over_overlay(screen, world)

    def _blit_final(
        self,
        screen: pygame.Surface,
        scene: pygame.Surface,
        world: GameWorld,
        shake: tuple[int, int],
    ) -> None:
        screen.fill(self.config.palette.bg_deep)
        screen.blit(scene, shake)
        if world.scanlines_enabled:
            screen.blit(self.scanlines_surface, (0, 0))

    def _draw_hud(self, surface: pygame.Surface, world: GameWorld) -> None:
        p = self.config.palette
        hud_bar = pygame.Surface((self.config.screen_width, 54), pygame.SRCALPHA)
        hud_bar.fill((10, 14, 30, 195))
        surface.blit(hud_bar, (0, 0))
        pygame.draw.line(surface, p.panel_border, (0, 54), (self.config.screen_width, 54), 1)

        # Vidas + Escudo + Power-ups ativos
        life_icon = world.atlas.ship_icons[world.ship_class]
        for idx in range(world.stats.lives):
            surface.blit(life_icon, (14 + idx * 33, 17))

        offset_x = 22 + max(1, world.stats.lives) * 33
        if world.player.has_shield:
            shield_badge = self.font_small.render("[ESCUDO]", True, p.accent_green)
            surface.blit(shield_badge, (offset_x, 19))
            offset_x += shield_badge.get_width() + 10

        for label, remaining, color in world.player.active_powerups():
            txt = self.font_small.render(f"{label} {remaining:0.1f}s", True, color)
            surface.blit(txt, (offset_x, 19))
            offset_x += txt.get_width() + 12

        # Centro: Onda + Recorde
        wave_surf = self.font_hud.render(f"ONDA {world.stats.wave}", True, p.accent_cyan)
        surface.blit(wave_surf, wave_surf.get_rect(midtop=(self.config.screen_width // 2 - 120, 15)))

        hi_surf = self.font_hud.render(
            f"RECORDE {world.save_data.high_score:,}".replace(",", "."),
            True,
            p.accent_gold,
        )
        surface.blit(hi_surf, hi_surf.get_rect(midtop=(self.config.screen_width // 2 + 120, 15)))

        # Direita: Pontos + Áudio
        score_str = f"{world.stats.score:,}".replace(",", ".")
        score_surf = self.font_hud.render(f"PTS {score_str}", True, p.text_primary)
        surface.blit(score_surf, score_surf.get_rect(topright=(self.config.screen_width - 110, 15)))

        mute_label = "[M] OFF" if world.sound.muted else "[M] SOM"
        mute_color = p.text_muted if world.sound.muted else p.accent_green
        mute_surf = self.font_small.render(mute_label, True, mute_color)
        surface.blit(mute_surf, mute_surf.get_rect(topright=(self.config.screen_width - 14, 18)))

        # Medidor de EMP e Dash na barra inferior esquerda
        emp_pct = int(world.stats.emp_charge)
        emp_ready = emp_pct >= 100
        emp_color = p.accent_cyan if emp_ready else p.panel_border
        emp_rect = pygame.Rect(16, self.config.screen_height - 26, 150, 12)
        pygame.draw.rect(surface, (16, 24, 46), emp_rect, border_radius=4)
        fill_w = int(150 * (emp_pct / 100.0))
        if fill_w > 0:
            pygame.draw.rect(surface, emp_color, (16, emp_rect.y, fill_w, 12), border_radius=4)
        pygame.draw.rect(surface, emp_color, emp_rect, width=1, border_radius=4)
        emp_lbl = self.font_small.render(
            "EMP PRONTO [E]!" if emp_ready else f"EMP {emp_pct}%",
            True,
            p.accent_cyan if emp_ready else p.text_muted,
        )
        surface.blit(emp_lbl, (174, self.config.screen_height - 28))

        dash_ready = world.player.dash_cooldown_timer <= 0.0
        dash_lbl = self.font_small.render(
            "DASH [SHIFT]" if dash_ready else f"DASH {world.player.dash_cooldown_timer:0.1f}s",
            True,
            p.accent_gold if dash_ready else p.text_muted,
        )
        surface.blit(dash_lbl, (330, self.config.screen_height - 28))

        if world.stats.combo > 1:
            combo_surf = self.font_hud.render(f"COMBO x{world.stats.combo}", True, p.accent_magenta)
            combo_rect = combo_surf.get_rect(topright=(self.config.screen_width - 16, 62))
            surface.blit(combo_surf, combo_rect)
            ratio = max(0.0, world.stats.combo_timer / self.config.combo_timeout)
            bar_w = int(120 * ratio)
            pygame.draw.rect(surface, (40, 26, 60), (combo_rect.right - 120, combo_rect.bottom + 4, 120, 5))
            pygame.draw.rect(surface, p.accent_magenta, (combo_rect.right - bar_w, combo_rect.bottom + 4, bar_w, 5))

        if len(world.boss_group) > 0:
            boss = next(iter(world.boss_group))
            bar_w = 420
            bar_x = (self.config.screen_width - bar_w) // 2
            bar_y = 64
            ratio = max(0.0, boss.hp / boss.max_hp)
            pygame.draw.rect(surface, (45, 16, 24), (bar_x, bar_y, bar_w, 14), border_radius=6)
            pygame.draw.rect(surface, p.accent_red, (bar_x, bar_y, int(bar_w * ratio), 14), border_radius=6)
            pygame.draw.rect(surface, p.text_primary, (bar_x, bar_y, bar_w, 14), width=1, border_radius=6)
            boss_lbl = self.font_small.render(f"NAVE-MÃE  {boss.hp}/{boss.max_hp}", True, p.text_primary)
            surface.blit(boss_lbl, boss_lbl.get_rect(midtop=(self.config.screen_width // 2, bar_y + 18)))

    def _draw_wave_banner(self, surface: pygame.Surface, world: GameWorld) -> None:
        if world.state != GameState.PLAYING or world.wave_banner_timer <= 0.0 or not world.wave_banner_text:
            return
        alpha = min(1.0, world.wave_banner_timer * 1.5)
        color = (
            self.config.palette.accent_red
            if "ALERTA" in world.wave_banner_text
            else self.config.palette.accent_cyan
        )
        banner = self.font_banner.render(world.wave_banner_text, True, color)
        banner.set_alpha(int(255 * alpha))
        surface.blit(banner, banner.get_rect(center=(self.config.screen_width // 2, 145)))

    def _draw_achievement_toast(self, surface: pygame.Surface, world: GameWorld) -> None:
        if world.achievement_toast is None:
            return
        ach, _ = world.achievement_toast
        p = self.config.palette
        box = pygame.Rect(self.config.screen_width - 370, self.config.screen_height - 78, 350, 58)
        pygame.draw.rect(surface, (18, 28, 56), box, border_radius=10)
        pygame.draw.rect(surface, p.accent_gold, box, width=2, border_radius=10)

        head = self.font_small.render("CONQUISTA DESBLOQUEADA!", True, p.accent_gold)
        title = self.font_hud.render(ach.title, True, p.text_primary)
        surface.blit(head, (box.x + 14, box.y + 8))
        surface.blit(title, (box.x + 14, box.y + 28))

    def _draw_audio_footer(self, surface: pygame.Surface, world: GameWorld) -> None:
        p = self.config.palette
        pad_txt = (
            f"CONTROLE: {self.connected_pads} PAD(S) OK"
            if self.connected_pads > 0
            else "CONTROLE: NENHUM PAD"
        )
        flags = [
            f"[N] MÚSICA: {'OFF' if (world.sound.muted or world.sound.music_muted) else 'ON'}",
            f"[M] SOM: {'OFF' if world.sound.muted else 'ON'}",
            f"[C] CRT: {'ON' if world.scanlines_enabled else 'OFF'}",
            "[F11] TELA CHEIA",
            pad_txt,
        ]
        footer = self.font_small.render("  |  ".join(flags), True, p.accent_green if self.connected_pads > 0 else p.text_muted)
        surface.blit(footer, footer.get_rect(center=(self.config.screen_width // 2, self.config.screen_height - 26)))

    def _draw_menu(self, surface: pygame.Surface, world: GameWorld) -> None:
        p = self.config.palette
        cx = self.config.screen_width // 2

        title = self.font_title.render("INVASÃO ALIEN", True, p.accent_cyan)
        surface.blit(title, title.get_rect(center=(cx, 94)))
        sub = self.font_subtitle.render("EDIÇÃO ARCADE PROFISSIONAL", True, p.accent_gold)
        surface.blit(sub, sub.get_rect(center=(cx, 140)))

        # Painel de seleção de Nave + Dificuldade
        ship_spec = SHIP_SPECS[world.ship_class]
        diff_prof = DIFFICULTY_PROFILES[world.difficulty]

        panel = pygame.Rect(cx - 355, 174, 710, 146)
        pygame.draw.rect(surface, p.panel_bg, panel, border_radius=14)
        pygame.draw.rect(surface, p.panel_border, panel, width=2, border_radius=14)

        ship_img = world.atlas.ships[world.ship_class]
        surface.blit(ship_img, ship_img.get_rect(center=(cx - 265, 232)))
        ship_title = self.font_hud.render(ship_spec.label, True, ship_spec.accent)
        ship_desc = self.font_small.render(ship_spec.subtitle, True, p.text_primary)
        surface.blit(ship_title, (cx - 210, 204))
        surface.blit(ship_desc, (cx - 210, 234))

        hi_text = f"RECORDE: {world.save_data.high_score:,}  |  ONDA MÁX: {world.save_data.best_wave}".replace(",", ".")
        hi_surf = self.font_small.render(hi_text, True, p.accent_gold)
        surface.blit(hi_surf, (cx - 210, 274))

        self.menu_ship_btn.label = f"NAVE: {ship_spec.label} [TAB]"
        self.menu_ship_btn.accent = ship_spec.accent
        self.menu_diff_btn.label = f"MODO: {diff_prof.label} [D]"
        self.menu_coop_btn.label = "2P CO-OP [F2]" if world.coop_enabled else "1P SOLO [F2]"
        self.menu_coop_btn.accent = p.accent_green if world.coop_enabled else p.accent_magenta
        self.menu_ship_btn.draw(surface)
        self.menu_diff_btn.draw(surface)
        self.menu_coop_btn.draw(surface)

        # Mini Placar Top 3 + Controles resumidos
        lb_panel = pygame.Rect(cx - 375, 394, 750, 120)
        pygame.draw.rect(surface, p.panel_bg, lb_panel, border_radius=12)
        pygame.draw.rect(surface, p.panel_border, lb_panel, width=1, border_radius=12)

        ctrl_line = (
            "P1: A/D/W/LShift/E (ou Pad 1)  |  P2: J/L/I/RShift/O (ou Pad 2)  |  Pausa: P / Start"
            if world.coop_enabled
            else "Mover: Setas/A-D/Pad  |  Atirar: Espaço/RT/A  |  Dash: Shift/B  |  EMP: E/X  |  Pausa: P/Start"
        )
        ctrl_title = self.font_small.render(ctrl_line, True, p.accent_cyan)
        surface.blit(ctrl_title, ctrl_title.get_rect(center=(cx, 416)))

        if world.save_data.leaderboard:
            top_str = "   |   ".join(
                f"#{idx + 1} {entry.initials} {entry.score:,}".replace(",", ".")
                for idx, entry in enumerate(world.save_data.leaderboard[:3])
            )
            lb_surf = self.font_hud.render(f"TOP 3:  {top_str}", True, p.accent_gold)
        else:
            lb_surf = self.font_small.render("Nenhum recorde registrado ainda — conquiste o #1 lugar!", True, p.text_muted)
        surface.blit(lb_surf, lb_surf.get_rect(center=(cx, 456)))

        ach_count = len(world.save_data.achievements)
        ach_surf = self.font_small.render(
            f"Conquistas: {ach_count}/{len(ACHIEVEMENT_CATALOG)}   |   Abates totais: {world.save_data.total_kills}",
            True,
            p.text_muted,
        )
        surface.blit(ach_surf, ach_surf.get_rect(center=(cx, 490)))

        self.menu_play_btn.draw(surface)
        self.menu_bestiary_btn.draw(surface)
        self.menu_quit_btn.draw(surface)

    def _draw_bestiary(self, surface: pygame.Surface, world: GameWorld) -> None:
        p = self.config.palette
        cx = self.config.screen_width // 2

        title = self.font_banner.render("GUIA DE COMBATE & CONQUISTAS", True, p.accent_cyan)
        surface.blit(title, title.get_rect(center=(cx, 46)))

        # Coluna esquerda: Inimigos
        left_box = pygame.Rect(55, 86, 560, 530)
        pygame.draw.rect(surface, p.panel_bg, left_box, border_radius=12)
        pygame.draw.rect(surface, p.panel_border, left_box, width=2, border_radius=12)
        surface.blit(self.font_hud.render("INVASORES & POWER-UPS", True, p.accent_gold), (76, 102))

        enemy_rows = [
            (world.atlas.aliens[AlienKind.SCOUT][0], "SCOUT (1 HP · 50 pts)", "Formação frontal rápida", p.accent_green),
            (world.atlas.aliens[AlienKind.SHOOTER][0], "ATIRADOR (1 HP · 100 pts)", "Dispara plasma contra barreiras", p.accent_magenta),
            (world.atlas.aliens[AlienKind.DIVER][0], "MERGULHADOR (1 HP · 140 pts)", "Desgarra e mergulha em zigue-zague", (255, 148, 56)),
            (world.atlas.aliens[AlienKind.TANK][0], "COMANDANTE (2+ HP · 180 pts)", "Blindagem reforçada", p.accent_gold),
            (world.atlas.aliens[AlienKind.SPLITTER][0], "DIVISOR (2 HP · 200 pts)", "Se divide em 2 Scouts ao morrer", p.accent_cyan),
            (world.atlas.ufo, "ÓVNI BÔNUS (350 pts)", "Derruba Power-up garantido", p.accent_red),
        ]
        for idx, (spr, name, desc, color) in enumerate(enemy_rows):
            y = 144 + idx * 54
            surface.blit(spr, spr.get_rect(center=(110, y + 12)))
            surface.blit(self.font_small.render(name, True, color), (156, y))
            surface.blit(self.font_small.render(desc, True, p.text_muted), (156, y + 18))

        # Mini linha de Power-ups
        pu_y = 482
        surface.blit(self.font_small.render("CÁPSULAS:", True, p.text_primary), (76, pu_y))
        pu_list = [
            (PowerUpKind.DOUBLE, "2X"),
            (PowerUpKind.TRIPLE, "3X"),
            (PowerUpKind.RAPID, "Rápido"),
            (PowerUpKind.SHIELD, "Escudo"),
            (PowerUpKind.LASER, "Laser"),
            (PowerUpKind.MAGNET, "Ímã"),
            (PowerUpKind.LIFE, "+1 Vida"),
        ]
        for idx, (kind, lbl) in enumerate(pu_list):
            px = 76 + idx * 74
            surface.blit(world.atlas.powerups[kind], (px, pu_y + 26))
            surface.blit(self.font_small.render(lbl, True, p.text_muted), (px, pu_y + 52))

        # Coluna direita: Conquistas + Top 5
        right_box = pygame.Rect(655, 86, 570, 530)
        pygame.draw.rect(surface, p.panel_bg, right_box, border_radius=12)
        pygame.draw.rect(surface, p.panel_border, right_box, width=2, border_radius=12)
        surface.blit(self.font_hud.render("CONQUISTAS", True, p.accent_gold), (676, 102))

        for idx, ach in enumerate(ACHIEVEMENT_CATALOG):
            unlocked = ach.id in world.save_data.achievements
            y = 140 + idx * 42
            badge_col = p.accent_green if unlocked else p.text_muted
            status = "[OK]" if unlocked else "[  ]"
            surface.blit(self.font_small.render(f"{status} {ach.title}", True, badge_col), (676, y))
            surface.blit(self.font_small.render(ach.description, True, p.text_muted), (718, y + 17))

        surface.blit(self.font_hud.render("TOP 5 RECORDES", True, p.accent_cyan), (676, 444))
        if world.save_data.leaderboard:
            for idx, entry in enumerate(world.save_data.leaderboard[:5]):
                line = f"#{idx + 1}  {entry.initials:<10}  {entry.score:,} pts  Onda {entry.wave} ({entry.difficulty})".replace(",", ".")
                surface.blit(self.font_small.render(line, True, p.text_primary), (676, 476 + idx * 24))
        else:
            surface.blit(self.font_small.render("Sem pontuações salvas ainda.", True, p.text_muted), (676, 480))

        self.bestiary_back_btn.draw(surface)

    def _draw_upgrade_overlay(self, surface: pygame.Surface, world: GameWorld) -> None:
        p = self.config.palette
        overlay = pygame.Surface((self.config.screen_width, self.config.screen_height), pygame.SRCALPHA)
        overlay.fill((5, 8, 20, 195))
        surface.blit(overlay, (0, 0))

        cx = self.config.screen_width // 2
        title = self.font_banner.render("ONDA CONCLUÍDA — ESCOLHA UMA MELHORIA", True, p.accent_gold)
        surface.blit(title, title.get_rect(center=(cx, 150)))

        for idx, kind in enumerate(world.upgrade_choices):
            btn = self.upgrade_buttons[idx]
            spec = UPGRADE_SPECS[kind]
            btn.accent = spec.accent
            bg = (28, 42, 84) if btn.hovered else (14, 22, 46)
            border = (255, 255, 255) if btn.hovered else spec.accent
            pygame.draw.rect(surface, bg, btn.rect, border_radius=14)
            pygame.draw.rect(surface, border, btn.rect, width=2, border_radius=14)

            key_badge = self.font_hud.render(f"TECLA [{idx + 1}]", True, spec.accent)
            surface.blit(key_badge, key_badge.get_rect(center=(btn.rect.centerx, btn.rect.y + 38)))

            name_surf = self.font_hud.render(spec.title, True, p.text_primary)
            surface.blit(name_surf, name_surf.get_rect(center=(btn.rect.centerx, btn.rect.y + 92)))

            # Quebra simples em até 2 linhas
            words = spec.description.split()
            mid = max(1, len(words) // 2)
            l1 = " ".join(words[:mid])
            l2 = " ".join(words[mid:])
            for li, line in enumerate((l1, l2)):
                lsurf = self.font_small.render(line, True, p.text_muted)
                surface.blit(lsurf, lsurf.get_rect(center=(btn.rect.centerx, btn.rect.y + 142 + li * 22)))

    def _draw_pause_overlay(self, surface: pygame.Surface, world: GameWorld) -> None:
        p = self.config.palette
        overlay = pygame.Surface((self.config.screen_width, self.config.screen_height), pygame.SRCALPHA)
        overlay.fill((4, 6, 16, 175))
        surface.blit(overlay, (0, 0))

        cx = self.config.screen_width // 2
        cy = self.config.screen_height // 2

        panel = pygame.Rect(cx - 210, cy - 155, 420, 330)
        pygame.draw.rect(surface, p.panel_bg, panel, border_radius=14)
        pygame.draw.rect(surface, p.panel_border, panel, width=2, border_radius=14)

        title = self.font_banner.render("PAUSADO", True, p.accent_cyan)
        surface.blit(title, title.get_rect(center=(cx, cy - 96)))

        self.pause_resume_btn.draw(surface)
        self.pause_restart_btn.draw(surface)
        self.pause_menu_btn.draw(surface)

    def _draw_game_over_overlay(self, surface: pygame.Surface, world: GameWorld) -> None:
        p = self.config.palette
        overlay = pygame.Surface((self.config.screen_width, self.config.screen_height), pygame.SRCALPHA)
        overlay.fill((12, 4, 12, 190))
        surface.blit(overlay, (0, 0))

        cx = self.config.screen_width // 2
        panel = pygame.Rect(cx - 320, 62, 640, 520)
        pygame.draw.rect(surface, p.panel_bg, panel, border_radius=16)
        pygame.draw.rect(surface, p.accent_red, panel, width=2, border_radius=16)

        title = self.font_banner.render("GAME OVER", True, p.accent_red)
        surface.blit(title, title.get_rect(center=(cx, 108)))

        if world.stats.is_new_high_score:
            badge = self.font_subtitle.render("NOVO RECORDE!", True, p.accent_gold)
            surface.blit(badge, badge.get_rect(center=(cx, 148)))

        rows = [
            f"PONTUAÇÃO: {world.stats.score:,}   |   RECORDE: {world.save_data.high_score:,}".replace(",", "."),
            f"ONDA: {world.stats.wave}   |   ABATES: {world.stats.kills}   |   MAIOR COMBO: x{world.stats.max_combo}",
        ]
        for idx, line in enumerate(rows):
            row_surf = self.font_hud.render(line, True, p.text_primary)
            surface.blit(row_surf, row_surf.get_rect(center=(cx, 190 + idx * 30)))

        if world.awaiting_initials:
            prompt = self.font_subtitle.render("VOCÊ ENTROU NO TOP 5! DIGITE SEU NOME:", True, p.accent_gold)
            surface.blit(prompt, prompt.get_rect(center=(cx, 272)))

            box = pygame.Rect(cx - 170, 298, 340, 52)
            pygame.draw.rect(surface, (24, 34, 68), box, border_radius=10)
            pygame.draw.rect(surface, p.accent_cyan, box, width=2, border_radius=10)
            cursor = "_" if (pygame.time.get_ticks() // 450) % 2 == 0 else " "
            display_text = (world.initials_buffer + cursor) if world.initials_buffer else ("DIGITE AQUI" + cursor)
            text_color = p.text_primary if world.initials_buffer else p.text_muted
            ini_surf = self.font_banner.render(display_text, True, text_color)
            surface.blit(ini_surf, ini_surf.get_rect(center=box.center))

            hint = self.font_small.render("Teclado ou Pad (↑/↓ letra · → prox · Enter/Start salvar)", True, p.text_muted)
            surface.blit(hint, hint.get_rect(center=(cx, 370)))
        else:
            surface.blit(self.font_hud.render("TOP 5 RECORDES", True, p.accent_gold), (cx - 90, 260))
            for idx, entry in enumerate(world.save_data.leaderboard[:5]):
                line = f"#{idx + 1}  {entry.initials:<10}  {entry.score:,} pts  (Onda {entry.wave})".replace(",", ".")
                surface.blit(self.font_small.render(line, True, p.text_primary), (cx - 210, 294 + idx * 26))

        self.gameover_retry_btn.draw(surface)
        self.gameover_menu_btn.draw(surface)
