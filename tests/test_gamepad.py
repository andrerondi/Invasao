from __future__ import annotations

from pathlib import Path
import pygame

from invasao.app import InvasaoApp
from invasao.core.gamepad import GamepadManager, PadAxisState
from invasao.core.persistence import PersistenceManager
from invasao.core.settings import GameState


class _FakeController:
    def __init__(self, cid: int = 10) -> None:
        self.id = cid
        self.name = "Xbox Series Controller"
        self.axis_x = 0
        self.rt = 0
        self.dpad_left = False
        self.dpad_right = False
        self.rumbles: list[tuple[float, float, int]] = []

    def get_axis(self, axis: int) -> int:
        if axis == pygame.CONTROLLER_AXIS_LEFTX:
            return self.axis_x
        if axis == pygame.CONTROLLER_AXIS_TRIGGERRIGHT:
            return self.rt
        return 0

    def get_button(self, btn: int) -> bool:
        if btn == pygame.CONTROLLER_BUTTON_DPAD_LEFT:
            return self.dpad_left
        if btn == pygame.CONTROLLER_BUTTON_DPAD_RIGHT:
            return self.dpad_right
        return False

    def rumble(self, low: float, high: float, duration_ms: int) -> None:
        self.rumbles.append((low, high, duration_ms))

    def quit(self) -> None:
        pass


def test_gamepad_deadzone_stops_movement_on_release(tmp_path: Path) -> None:
    app = InvasaoApp(persistence=PersistenceManager(tmp_path / "save.json"), headless_gamepad=True)
    fake = _FakeController()
    app.gamepad.enabled = True
    app.gamepad._controllers = [fake]
    app.gamepad._instance_to_slot = {fake.id: 0}

    app.world.start_new_game()

    # Inclina stick para esquerda
    fake.axis_x = -25000
    app._sync_player_inputs()
    assert app.world.player.moving_left is True
    assert app.world.player.moving_right is False

    # Solta stick para zona morta -> deve parar imediatamente (corrige bug anterior)
    fake.axis_x = 1200
    app._sync_player_inputs()
    assert app.world.player.moving_left is False
    assert app.world.player.moving_right is False

    # Gatilho RT dispara
    fake.rt = 28000
    app._sync_player_inputs()
    assert app.world.player.firing is True


def test_controller_menu_navigation_and_arcade_name_entry(tmp_path: Path) -> None:
    app = InvasaoApp(persistence=PersistenceManager(tmp_path / "save.json"), headless_gamepad=True)
    fake = _FakeController()
    app.gamepad.enabled = True
    app.gamepad._controllers = [fake]
    app.gamepad._instance_to_slot = {fake.id: 0}

    # No MENU: Y muda dificuldade, X liga Co-op, A inicia partida
    app._handle_controller_button(0, pygame.CONTROLLER_BUTTON_Y, True)
    app._handle_controller_button(0, pygame.CONTROLLER_BUTTON_X, True)
    assert app.world.coop_enabled is True

    app._handle_controller_button(0, pygame.CONTROLLER_BUTTON_A, True)
    assert app.world.state == GameState.PLAYING
    assert len(app.world.active_players()) == 2

    # Game Over com entrada de nome via D-Pad
    app.world.stats.score = 3200
    app.world._trigger_game_over()
    assert app.world.awaiting_initials is True

    app._handle_controller_button(0, pygame.CONTROLLER_BUTTON_DPAD_UP, True)    # A
    app._handle_controller_button(0, pygame.CONTROLLER_BUTTON_DPAD_RIGHT, True) # AA
    app._handle_controller_button(0, pygame.CONTROLLER_BUTTON_DPAD_UP, True)    # AB
    app._handle_controller_button(0, pygame.CONTROLLER_BUTTON_START, True)
    assert app.world.awaiting_initials is False
    assert app.world.save_data.leaderboard[0].initials == "AB"


def test_coop_two_players_fire_dash_emp_and_rumble(tmp_path: Path) -> None:
    app = InvasaoApp(persistence=PersistenceManager(tmp_path / "save.json"), headless_gamepad=True)
    p1_pad = _FakeController(1)
    p2_pad = _FakeController(2)
    app.gamepad.enabled = True
    app.gamepad._controllers = [p1_pad, p2_pad]
    app.gamepad._instance_to_slot = {1: 0, 2: 1}

    app.world.toggle_coop()
    app.world.start_new_game()
    assert len(app.world.active_players()) == 2
    assert app.world.players[0].x < app.world.players[1].x

    # P2 aciona Dash via botão B do controle 2 -> gera rumble no controle 2
    app._handle_controller_button(1, pygame.CONTROLLER_BUTTON_B, True)
    app._dispatch_rumbles()
    assert len(p2_pad.rumbles) == 1
    assert len(p1_pad.rumbles) == 0

    # EMP vibra ambos os controles
    app.world.stats.emp_charge = 100.0
    app._handle_controller_button(0, pygame.CONTROLLER_BUTTON_X, True)
    app._dispatch_rumbles()
    assert len(p1_pad.rumbles) >= 1
    assert len(p2_pad.rumbles) >= 2
