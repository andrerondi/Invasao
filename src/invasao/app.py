from __future__ import annotations

import sys
import pygame

from invasao.core.audio import SoundBank
from invasao.core.gamepad import GamepadManager
from invasao.core.persistence import PersistenceManager
from invasao.core.settings import GameConfig, GameState, HANGAR_CATALOG
from invasao.core.sprites import SpriteAtlas
from invasao.game.world import GameWorld
from invasao.ui.renderer import GameRenderer


class InvasaoApp:
    """Controlador principal de janela, eventos, teclado, mouse, gamepad SDL2 e rumble."""

    def __init__(
        self,
        config: GameConfig | None = None,
        persistence: PersistenceManager | None = None,
        headless_gamepad: bool = False,
    ) -> None:
        pygame.init()
        self.config = config or GameConfig()
        self.fullscreen = False
        self.screen = self._create_display(fullscreen=False)
        pygame.display.set_caption(self.config.title)
        self.clock = pygame.time.Clock()

        self.atlas = SpriteAtlas()
        self.sound = SoundBank(enabled=True)
        self.persistence = persistence or PersistenceManager()
        self.world = GameWorld(
            config=self.config,
            atlas=self.atlas,
            sound=self.sound,
            persistence=self.persistence,
        )
        self.renderer = GameRenderer(self.config)
        self.gamepad = GamepadManager(enabled=not headless_gamepad)

        # Estado separado de teclado vs controle para evitar travamento ao soltar o stick
        self._kbd = [
            {"left": False, "right": False, "fire": False},
            {"left": False, "right": False, "fire": False},
        ]
        self._pad_fire_btn = [False, False]
        self.running = True

    def _create_display(self, fullscreen: bool) -> pygame.Surface:
        flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
        return pygame.display.set_mode((self.config.screen_width, self.config.screen_height), flags)

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self.screen = self._create_display(fullscreen=self.fullscreen)

    def run(self) -> None:
        """Executa o loop principal do jogo até encerramento limpo."""
        try:
            while self.running:
                dt = self.clock.tick(self.config.target_fps) / 1000.0
                self._process_events()
                self._sync_player_inputs()
                self.renderer.connected_pads = self.gamepad.connected_count
                self.renderer.update_hover(self.world.state, pygame.mouse.get_pos())
                self.world.update(dt)
                self._dispatch_rumbles()
                self.renderer.render(self.screen, self.world)
                pygame.display.flip()
        finally:
            self.sound.stop_music()
            pygame.quit()

    def _dispatch_rumbles(self) -> None:
        for slot, low, high, duration_ms in self.world.consume_rumbles():
            target_slot = self._resolve_rumble_slot(slot)
            self.gamepad.rumble(target_slot, low, high, duration_ms)

    def _resolve_rumble_slot(self, player_idx: int | None) -> int | None:
        if player_idx is None:
            return None
        if self.world.coop_enabled and self.gamepad.connected_count == 1:
            return 0 if player_idx == 1 else None
        return player_idx

    def _slot_to_player_index(self, slot: int) -> int:
        if self.world.coop_enabled:
            if self.gamepad.connected_count == 1:
                return 1  # 1 controle + 1 teclado: controle joga como P2!
            return 0 if slot == 0 else 1
        return 0

    def _sync_player_inputs(self) -> None:
        if self.world.state != GameState.PLAYING:
            self._pad_fire_btn = [False, False]
            return

        active = self.world.active_players()
        pad_axes = [self.gamepad.poll_slot(0), self.gamepad.poll_slot(1)]

        for p_idx, actor in enumerate(active):
            kbd = self._kbd[p_idx]
            pad_slot = None
            if not self.world.coop_enabled:
                pad_slot = 0 if self.gamepad.connected_count > 0 else None
            elif self.gamepad.connected_count >= 2:
                pad_slot = p_idx
            elif self.gamepad.connected_count == 1 and p_idx == 1:
                pad_slot = 0

            if pad_slot is not None:
                pad = pad_axes[pad_slot]
                pad_fire = self._pad_fire_btn[pad_slot] or pad.fire_trigger
                actor.moving_left = kbd["left"] or pad.move_left
                actor.moving_right = kbd["right"] or pad.move_right
                actor.firing = kbd["fire"] or pad_fire
            else:
                actor.moving_left = kbd["left"]
                actor.moving_right = kbd["right"]
                actor.firing = kbd["fire"]

    def _process_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.KEYDOWN:
                self._handle_keydown(event)
            elif event.type == pygame.KEYUP:
                self._handle_keyup(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_click(event.pos)
            elif event.type == pygame.CONTROLLERDEVICEADDED:
                self.gamepad.add_device(event.device_index)
            elif event.type == pygame.CONTROLLERDEVICEREMOVED:
                self.gamepad.remove_device(event.instance_id)
            elif event.type == pygame.CONTROLLERBUTTONDOWN:
                slot = self.gamepad.slot_for_instance(event.instance_id)
                if slot is not None:
                    self._handle_controller_button(slot, event.button, pressed=True)
            elif event.type == pygame.CONTROLLERBUTTONUP:
                slot = self.gamepad.slot_for_instance(event.instance_id)
                if slot is not None:
                    self._handle_controller_button(slot, event.button, pressed=False)

    def _handle_controller_button(self, slot: int, button: int, pressed: bool) -> None:
        state = self.world.state
        if state == GameState.PLAYING:
            p_idx = self._slot_to_player_index(slot)
            if button == pygame.CONTROLLER_BUTTON_A:
                self._pad_fire_btn[slot] = pressed
            elif button == pygame.CONTROLLER_BUTTON_B and pressed:
                self.world.trigger_dash(p_idx)
            elif button == pygame.CONTROLLER_BUTTON_X and pressed:
                self.world.trigger_emp(p_idx)
            elif button == pygame.CONTROLLER_BUTTON_START and pressed:
                self.sound.play("ui_click")
                self.world.toggle_pause()
            return

        if not pressed:
            return

        if state == GameState.MENU:
            if button in (pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_START):
                self.sound.play("ui_click")
                self.world.start_new_game()
            elif button in (pygame.CONTROLLER_BUTTON_DPAD_LEFT, pygame.CONTROLLER_BUTTON_LEFTSHOULDER):
                self.sound.play("ui_click")
                self.world.cycle_ship_class(-1)
            elif button in (pygame.CONTROLLER_BUTTON_DPAD_RIGHT, pygame.CONTROLLER_BUTTON_RIGHTSHOULDER):
                self.sound.play("ui_click")
                self.world.cycle_ship_class(1)
            elif button == pygame.CONTROLLER_BUTTON_Y:
                self.sound.play("ui_click")
                self.world.cycle_difficulty(1)
            elif button == pygame.CONTROLLER_BUTTON_X:
                self.sound.play("ui_click")
                self.world.toggle_coop()
            elif button == pygame.CONTROLLER_BUTTON_BACK:
                self.sound.play("ui_click")
                self.world.toggle_game_mode()
            elif button == pygame.CONTROLLER_BUTTON_B:
                self.sound.play("ui_click")
                self.world.state = GameState.HANGAR
                self.world.sync_music()
            return

        if state == GameState.HANGAR:
            if button == pygame.CONTROLLER_BUTTON_DPAD_UP:
                self.renderer.hangar_focus = (self.renderer.hangar_focus - 1) % len(HANGAR_CATALOG)
                self.sound.play("ui_click")
            elif button == pygame.CONTROLLER_BUTTON_DPAD_DOWN:
                self.renderer.hangar_focus = (self.renderer.hangar_focus + 1) % len(HANGAR_CATALOG)
                self.sound.play("ui_click")
            elif button == pygame.CONTROLLER_BUTTON_A:
                self.world.buy_hangar_upgrade(HANGAR_CATALOG[self.renderer.hangar_focus].id)
            elif button in (pygame.CONTROLLER_BUTTON_B, pygame.CONTROLLER_BUTTON_START):
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()
            return

        if state == GameState.BESTIARY:
            if button in (pygame.CONTROLLER_BUTTON_B, pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_START):
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()
            return

        if state == GameState.UPGRADE:
            if button == pygame.CONTROLLER_BUTTON_DPAD_LEFT:
                self.renderer.upgrade_focus = (self.renderer.upgrade_focus - 1) % max(1, len(self.world.upgrade_choices))
                self.sound.play("ui_click")
            elif button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT:
                self.renderer.upgrade_focus = (self.renderer.upgrade_focus + 1) % max(1, len(self.world.upgrade_choices))
                self.sound.play("ui_click")
            elif button == pygame.CONTROLLER_BUTTON_LEFTSHOULDER:
                self.world.select_upgrade(0)
            elif button == pygame.CONTROLLER_BUTTON_RIGHTSHOULDER:
                self.world.select_upgrade(min(2, len(self.world.upgrade_choices) - 1))
            elif button in (pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_START):
                self.world.select_upgrade(self.renderer.upgrade_focus)
            return

        if state == GameState.PAUSED:
            if button == pygame.CONTROLLER_BUTTON_DPAD_UP:
                self.renderer.pause_focus = (self.renderer.pause_focus - 1) % 3
                self.sound.play("ui_click")
            elif button == pygame.CONTROLLER_BUTTON_DPAD_DOWN:
                self.renderer.pause_focus = (self.renderer.pause_focus + 1) % 3
                self.sound.play("ui_click")
            elif button in (pygame.CONTROLLER_BUTTON_START, pygame.CONTROLLER_BUTTON_B):
                self.sound.play("ui_click")
                self.world.toggle_pause()
            elif button == pygame.CONTROLLER_BUTTON_A:
                self.sound.play("ui_click")
                if self.renderer.pause_focus == 0:
                    self.world.toggle_pause()
                elif self.renderer.pause_focus == 1:
                    self.world.start_new_game()
                else:
                    self.world.state = GameState.MENU
                    self.world.sync_music()
            return

        if state == GameState.GAME_OVER:
            if self.world.awaiting_initials:
                if button == pygame.CONTROLLER_BUTTON_DPAD_UP:
                    self.world.arcade_cycle_char(1)
                elif button == pygame.CONTROLLER_BUTTON_DPAD_DOWN:
                    self.world.arcade_cycle_char(-1)
                elif button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT:
                    self.world.arcade_advance_char()
                elif button in (pygame.CONTROLLER_BUTTON_DPAD_LEFT, pygame.CONTROLLER_BUTTON_X):
                    self.world.arcade_backspace()
                elif button in (pygame.CONTROLLER_BUTTON_START, pygame.CONTROLLER_BUTTON_A):
                    self.sound.play("ui_click")
                    self.world.submit_leaderboard_initials()
                return

            if button in (pygame.CONTROLLER_BUTTON_DPAD_LEFT, pygame.CONTROLLER_BUTTON_DPAD_RIGHT):
                self.renderer.gameover_focus = 1 - self.renderer.gameover_focus
                self.sound.play("ui_click")
            elif button == pygame.CONTROLLER_BUTTON_A:
                self.sound.play("ui_click")
                if self.renderer.gameover_focus == 0:
                    self.world.start_new_game()
                else:
                    self.world.state = GameState.MENU
                    self.world.sync_music()
            elif button == pygame.CONTROLLER_BUTTON_START:
                self.sound.play("ui_click")
                self.world.start_new_game()
            elif button == pygame.CONTROLLER_BUTTON_B:
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()

    def _handle_keydown(self, event: pygame.event.Event) -> None:
        key = event.key
        state = self.world.state

        if state == GameState.GAME_OVER and self.world.awaiting_initials:
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.sound.play("ui_click")
                self.world.submit_leaderboard_initials()
            elif key == pygame.K_BACKSPACE:
                self.world.initials_buffer = self.world.initials_buffer[:-1]
            elif key == pygame.K_ESCAPE:
                self.sound.play("ui_click")
                if self.world.initials_buffer.strip():
                    self.world.submit_leaderboard_initials()
                self.world.awaiting_initials = False
            else:
                char = event.unicode
                if not char:
                    key_name = pygame.key.name(key)
                    if len(key_name) == 1 and key_name.isalnum():
                        char = key_name
                if char and (char.isalnum() or char in (" ", "-", "_")) and len(self.world.initials_buffer) < 10:
                    if not (char == " " and not self.world.initials_buffer):
                        self.world.initials_buffer += char.upper()
            return

        if key == pygame.K_F11:
            self._toggle_fullscreen()
            return
        if key == pygame.K_m:
            self.world.toggle_mute()
            return
        if key == pygame.K_n:
            self.world.toggle_music_mute()
            return
        if key == pygame.K_c:
            self.world.toggle_scanlines()
            return

        if state == GameState.MENU:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.sound.play("ui_click")
                self.world.start_new_game()
            elif key == pygame.K_TAB:
                self.sound.play("ui_click")
                self.world.cycle_ship_class()
            elif key == pygame.K_d:
                self.sound.play("ui_click")
                self.world.cycle_difficulty()
            elif key == pygame.K_F2:
                self.sound.play("ui_click")
                self.world.toggle_coop()
            elif key == pygame.K_b:
                self.sound.play("ui_click")
                self.world.toggle_game_mode()
            elif key == pygame.K_h:
                self.sound.play("ui_click")
                self.world.state = GameState.HANGAR
                self.world.sync_music()
            elif key == pygame.K_g:
                self.sound.play("ui_click")
                self.world.state = GameState.BESTIARY
                self.world.sync_music()
            elif key in (pygame.K_ESCAPE, pygame.K_q):
                self.running = False
            return

        if state == GameState.HANGAR:
            if key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                idx = key - pygame.K_1
                if idx < len(HANGAR_CATALOG):
                    self.world.buy_hangar_upgrade(HANGAR_CATALOG[idx].id)
            elif key in (pygame.K_ESCAPE, pygame.K_h, pygame.K_RETURN):
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()
            return

        if state == GameState.BESTIARY:
            if key in (pygame.K_ESCAPE, pygame.K_g, pygame.K_RETURN):
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()
            return

        if state == GameState.UPGRADE:
            if key == pygame.K_1:
                self.world.select_upgrade(0)
            elif key == pygame.K_2:
                self.world.select_upgrade(1)
            elif key == pygame.K_3:
                self.world.select_upgrade(2)
            return

        if state == GameState.PAUSED:
            if key in (pygame.K_p, pygame.K_ESCAPE):
                self.sound.play("ui_click")
                self.world.toggle_pause()
            elif key == pygame.K_r:
                self.sound.play("ui_click")
                self.world.start_new_game()
            return

        if state == GameState.GAME_OVER:
            if key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                self.sound.play("ui_click")
                self.world.start_new_game()
            elif key == pygame.K_ESCAPE:
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()
            return

        # Estado PLAYING — P1 + P2 Co-op
        if key in (pygame.K_p, pygame.K_ESCAPE):
            self.sound.play("ui_click")
            self.world.toggle_pause()
            return

        if not self.world.coop_enabled:
            if key in (pygame.K_RIGHT, pygame.K_d):
                self._kbd[0]["right"] = True
            elif key in (pygame.K_LEFT, pygame.K_a):
                self._kbd[0]["left"] = True
            elif key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                self._kbd[0]["fire"] = True
            elif key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                self.world.trigger_dash(0)
            elif key in (pygame.K_e, pygame.K_b):
                self.world.trigger_emp(0)
        else:
            # P1: A/D/W/Espaço/LShift/E
            if key == pygame.K_d:
                self._kbd[0]["right"] = True
            elif key == pygame.K_a:
                self._kbd[0]["left"] = True
            elif key in (pygame.K_w, pygame.K_SPACE):
                self._kbd[0]["fire"] = True
            elif key == pygame.K_LSHIFT:
                self.world.trigger_dash(0)
            elif key == pygame.K_e:
                self.world.trigger_emp(0)
            # P2: Setas ou J/L/I/RShift/O
            elif key in (pygame.K_RIGHT, pygame.K_l):
                self._kbd[1]["right"] = True
            elif key in (pygame.K_LEFT, pygame.K_j):
                self._kbd[1]["left"] = True
            elif key in (pygame.K_UP, pygame.K_i):
                self._kbd[1]["fire"] = True
            elif key == pygame.K_RSHIFT:
                self.world.trigger_dash(1)
            elif key == pygame.K_o:
                self.world.trigger_emp(1)

    def _handle_keyup(self, key: int) -> None:
        if not self.world.coop_enabled:
            if key in (pygame.K_RIGHT, pygame.K_d):
                self._kbd[0]["right"] = False
            elif key in (pygame.K_LEFT, pygame.K_a):
                self._kbd[0]["left"] = False
            elif key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                self._kbd[0]["fire"] = False
        else:
            if key == pygame.K_d:
                self._kbd[0]["right"] = False
            elif key == pygame.K_a:
                self._kbd[0]["left"] = False
            elif key in (pygame.K_w, pygame.K_SPACE):
                self._kbd[0]["fire"] = False
            elif key in (pygame.K_RIGHT, pygame.K_l):
                self._kbd[1]["right"] = False
            elif key in (pygame.K_LEFT, pygame.K_j):
                self._kbd[1]["left"] = False
            elif key in (pygame.K_UP, pygame.K_i):
                self._kbd[1]["fire"] = False

    def _handle_click(self, pos: tuple[int, int]) -> None:
        state = self.world.state
        if state == GameState.MENU:
            if self.renderer.menu_ship_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.cycle_ship_class()
            elif self.renderer.menu_diff_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.cycle_difficulty()
            elif self.renderer.menu_coop_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.toggle_coop()
            elif self.renderer.menu_mode_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.toggle_game_mode()
            elif self.renderer.menu_play_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.start_new_game()
            elif self.renderer.menu_hangar_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.state = GameState.HANGAR
                self.world.sync_music()
            elif self.renderer.menu_bestiary_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.state = GameState.BESTIARY
                self.world.sync_music()
            elif self.renderer.menu_quit_btn.is_clicked(pos):
                self.running = False
        elif state == GameState.HANGAR:
            if self.renderer.hangar_back_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()
            else:
                for idx, btn in enumerate(self.renderer.hangar_buttons):
                    if btn.is_clicked(pos):
                        self.world.buy_hangar_upgrade(HANGAR_CATALOG[idx].id)
                        break
        elif state == GameState.BESTIARY:
            if self.renderer.bestiary_back_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()
        elif state == GameState.UPGRADE:
            for idx, btn in enumerate(self.renderer.upgrade_buttons):
                if idx < len(self.world.upgrade_choices) and btn.is_clicked(pos):
                    self.world.select_upgrade(idx)
                    break
        elif state == GameState.PAUSED:
            if self.renderer.pause_resume_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.toggle_pause()
            elif self.renderer.pause_restart_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.start_new_game()
            elif self.renderer.pause_menu_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()
        elif state == GameState.GAME_OVER:
            if self.renderer.gameover_retry_btn.is_clicked(pos):
                if self.world.awaiting_initials and self.world.initials_buffer.strip():
                    self.world.submit_leaderboard_initials()
                self.sound.play("ui_click")
                self.world.start_new_game()
            elif self.renderer.gameover_menu_btn.is_clicked(pos):
                if self.world.awaiting_initials and self.world.initials_buffer.strip():
                    self.world.submit_leaderboard_initials()
                self.sound.play("ui_click")
                self.world.state = GameState.MENU
                self.world.sync_music()


def main() -> None:
    """Ponto de entrada CLI/script para iniciar o jogo."""
    app = InvasaoApp()
    app.run()


if __name__ == "__main__":
    sys.exit(main())
