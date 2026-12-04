from __future__ import annotations

import sys
import pygame

from invasao.core.audio import SoundBank
from invasao.core.persistence import PersistenceManager
from invasao.core.settings import GameConfig, GameState
from invasao.core.sprites import SpriteAtlas
from invasao.game.world import GameWorld
from invasao.ui.renderer import GameRenderer


class InvasaoApp:
    """Controlador principal de janela, eventos, teclado, mouse, gamepad e áudio."""

    def __init__(
        self,
        config: GameConfig | None = None,
        persistence: PersistenceManager | None = None,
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
        self.joysticks: list[pygame.joystick.JoystickType] = []
        self._init_joysticks()
        self.running = True

    def _create_display(self, fullscreen: bool) -> pygame.Surface:
        flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
        return pygame.display.set_mode((self.config.screen_width, self.config.screen_height), flags)

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self.screen = self._create_display(fullscreen=self.fullscreen)

    def _init_joysticks(self) -> None:
        try:
            pygame.joystick.init()
            self.joysticks = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]
        except pygame.error:
            self.joysticks = []

    def run(self) -> None:
        """Executa o loop principal do jogo até encerramento limpo."""
        try:
            while self.running:
                dt = self.clock.tick(self.config.target_fps) / 1000.0
                self._process_events()
                self._poll_gamepad()
                self.renderer.update_hover(self.world.state, pygame.mouse.get_pos())
                self.world.update(dt)
                self.renderer.render(self.screen, self.world)
                pygame.display.flip()
        finally:
            self.sound.stop_music()
            pygame.quit()

    def _poll_gamepad(self) -> None:
        if not self.joysticks or self.world.state != GameState.PLAYING:
            return
        joy = self.joysticks[0]
        try:
            axis_x = joy.get_axis(0)
            hat_x = joy.get_hat(0)[0] if joy.get_numhats() > 0 else 0
            if axis_x < -0.35 or hat_x < 0:
                self.world.player.moving_left = True
                self.world.player.moving_right = False
            elif axis_x > 0.35 or hat_x > 0:
                self.world.player.moving_right = True
                self.world.player.moving_left = False
        except pygame.error:
            pass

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
            elif event.type == pygame.JOYBUTTONDOWN:
                self._handle_joy_button(event.button, pressed=True)
            elif event.type == pygame.JOYBUTTONUP:
                self._handle_joy_button(event.button, pressed=False)

    def _handle_joy_button(self, button: int, pressed: bool) -> None:
        state = self.world.state
        if button == 0:  # A / Cross
            if state == GameState.PLAYING:
                self.world.player.firing = pressed
            elif pressed and state == GameState.MENU:
                self.sound.play("ui_click")
                self.world.start_new_game()
        elif button == 1 and pressed and state == GameState.PLAYING:  # B / Circle -> Dash
            self.world.trigger_dash()
        elif button == 2 and pressed and state == GameState.PLAYING:  # X / Square -> EMP
            self.world.trigger_emp()
        elif button in (7, 9) and pressed:  # Start
            if state in (GameState.PLAYING, GameState.PAUSED):
                self.world.toggle_pause()

    def _handle_keydown(self, event: pygame.event.Event) -> None:
        key = event.key
        state = self.world.state

        # Entrada de nome/iniciais no Top 5 tem prioridade no GAME_OVER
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
            elif key == pygame.K_g:
                self.sound.play("ui_click")
                self.world.state = GameState.BESTIARY
                self.world.sync_music()
            elif key in (pygame.K_ESCAPE, pygame.K_q):
                self.running = False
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

        # Estado PLAYING
        if key in (pygame.K_RIGHT, pygame.K_d):
            self.world.player.moving_right = True
        elif key in (pygame.K_LEFT, pygame.K_a):
            self.world.player.moving_left = True
        elif key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
            self.world.player.firing = True
        elif key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
            self.world.trigger_dash()
        elif key in (pygame.K_e, pygame.K_b):
            self.world.trigger_emp()
        elif key in (pygame.K_p, pygame.K_ESCAPE):
            self.sound.play("ui_click")
            self.world.toggle_pause()

    def _handle_keyup(self, key: int) -> None:
        if key in (pygame.K_RIGHT, pygame.K_d):
            self.world.player.moving_right = False
        elif key in (pygame.K_LEFT, pygame.K_a):
            self.world.player.moving_left = False
        elif key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
            self.world.player.firing = False

    def _handle_click(self, pos: tuple[int, int]) -> None:
        state = self.world.state
        if state == GameState.MENU:
            if self.renderer.menu_ship_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.cycle_ship_class()
            elif self.renderer.menu_diff_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.cycle_difficulty()
            elif self.renderer.menu_play_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.start_new_game()
            elif self.renderer.menu_bestiary_btn.is_clicked(pos):
                self.sound.play("ui_click")
                self.world.state = GameState.BESTIARY
                self.world.sync_music()
            elif self.renderer.menu_quit_btn.is_clicked(pos):
                self.running = False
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
