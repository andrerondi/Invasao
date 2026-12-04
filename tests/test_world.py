from __future__ import annotations

import pygame

from invasao.core.settings import Difficulty, GameConfig, GameState, ShipClass
from invasao.core.sprites import AlienKind, PowerUpKind
from invasao.entities.alien import Alien, PowerUp
from invasao.entities.bullet import Bullet
from invasao.game.world import GameWorld
from invasao.ui.renderer import GameRenderer


def test_inactive_menu_does_not_update_gameplay(world: GameWorld) -> None:
    assert world.state == GameState.MENU
    world.player.firing = True
    world.player.moving_right = True
    initial_x = world.player.x

    world.update(0.03)
    assert len(world.player_bullets) == 0
    assert world.player.x == initial_x


def test_exact_three_lives_game_over_and_no_fleet_duplication(world: GameWorld) -> None:
    world.start_new_game()
    assert world.stats.lives == 3
    initial_aliens = len(world.aliens)
    assert initial_aliens > 0

    for expected_lives in (2, 1, 0):
        world.player.invuln_timer = 0.0
        enemy_bullet = Bullet(world.player.x, world.player.y, 0.0, 100.0, (255, 0, 0), is_enemy=True)
        world.enemy_bullets.add(enemy_bullet)
        world.update(0.016)
        assert world.stats.lives == expected_lives

    assert world.state == GameState.GAME_OVER
    assert len(world.aliens) == initial_aliens


def test_difficulty_and_ship_selection_affect_start(world: GameWorld) -> None:
    world.cycle_difficulty(1)  # PILOT -> ACE
    assert world.difficulty == Difficulty.ACE
    world.cycle_ship_class(2)  # INTERCEPTOR -> TITAN (+1 life)
    assert world.ship_class == ShipClass.TITAN

    world.start_new_game()
    # Base 3 - 1 (ACE) + 1 (TITAN) = 3
    assert world.stats.lives == 3


def test_emp_clears_enemy_bullets_and_unlocks_achievement(world: GameWorld) -> None:
    world.start_new_game()
    assert world.trigger_emp() is False  # Sem carga

    for idx in range(6):
        world.enemy_bullets.add(Bullet(200 + idx * 30, 300, 0.0, 100.0, (255, 0, 0), is_enemy=True))
    world.stats.emp_charge = 100.0

    assert world.trigger_emp() is True
    assert len(world.enemy_bullets) == 0
    assert world.stats.emp_charge == 0.0
    assert "emp_blast" in world.save_data.achievements


def test_splitter_spawns_two_scouts_on_death(world: GameWorld) -> None:
    world.start_new_game()
    world.aliens.empty()
    splitter = Alien(AlienKind.SPLITTER, 400, 200, world.atlas)
    splitter.hp = 1
    world.aliens.add(splitter)

    world.player_bullets.add(Bullet(splitter.rect.centerx, splitter.rect.centery, 0.0, -500.0, (0, 255, 255)))
    world.update(0.001)

    assert len(world.aliens) == 2
    assert all(a.kind == AlienKind.SCOUT for a in world.aliens)


def test_wave_three_triggers_roguelite_upgrade_choice(world: GameWorld) -> None:
    world.start_new_game()
    world._spawn_wave(3)
    aliens_list = list(world.aliens)
    for alien in aliens_list[:-1]:
        alien.kill()

    last = aliens_list[-1]
    last.hp = 1
    world.player_bullets.add(Bullet(last.rect.centerx, last.rect.centery, 0.0, -500.0, (0, 255, 255)))
    world.update(0.001)

    assert world.state == GameState.UPGRADE
    assert len(world.upgrade_choices) == 3
    assert "untouchable" in world.save_data.achievements

    assert world.select_upgrade(0) is True
    assert world.state == GameState.PLAYING
    assert world.stats.wave == 4


def test_wave_five_spawns_boss(world: GameWorld) -> None:
    world.start_new_game()
    world._spawn_wave(5)
    assert len(world.boss_group) == 1
    assert len(world.aliens) == 0


def test_combo_scales_and_unlocks_achievement(world: GameWorld) -> None:
    world.start_new_game()
    targets = list(world.aliens)[:5]
    for target in targets:
        target.hp = 1
        world.player_bullets.add(Bullet(target.rect.centerx, target.rect.centery, 0.0, 0.0, (0, 255, 255)))
        world.update(0.001)

    assert world.stats.combo == 5
    assert "combo_master" in world.save_data.achievements


def test_powerup_magnet_pulls_capsules(world: GameWorld) -> None:
    world.start_new_game()
    world.player.apply_powerup(PowerUpKind.MAGNET)
    pu = PowerUp(PowerUpKind.RAPID, world.player.x + 120, world.player.y - 120, world.atlas, 100.0)
    world.powerups.add(pu)

    initial_x = pu.x
    world.update(0.05)
    assert pu.x < initial_x


def test_game_over_leaderboard_initials_submission(world: GameWorld) -> None:
    world.start_new_game()
    world.stats.score = 1250
    world._trigger_game_over()

    assert world.awaiting_initials is True
    assert world.initials_buffer == ""
    world.initials_buffer = "ANDRE"
    assert world.submit_leaderboard_initials() is True
    assert world.awaiting_initials is False
    assert world.save_data.leaderboard[0].initials == "ANDRE"
    assert world.save_data.leaderboard[0].score == 1250


def test_game_over_typing_name_via_keydown_events(tmp_path) -> None:
    from invasao.app import InvasaoApp
    from invasao.core.persistence import PersistenceManager

    app = InvasaoApp(persistence=PersistenceManager(tmp_path / "save.json"))
    app.world.start_new_game()
    app.world.stats.score = 2500
    app.world._trigger_game_over()

    assert app.world.initials_buffer == ""
    for ch, key in [("a", pygame.K_a), ("n", pygame.K_n), ("d", pygame.K_d), ("x", pygame.K_x)]:
        app._handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=ch))
    app._handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, unicode=""))
    for ch, key in [("r", pygame.K_r), ("e", pygame.K_e)]:
        app._handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=ch))

    assert app.world.initials_buffer == "ANDRE"

    app._handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r"))
    assert app.world.awaiting_initials is False
    assert app.world.save_data.leaderboard[0].initials == "ANDRE"


def test_toggles_persist_settings(world: GameWorld) -> None:
    assert world.toggle_mute() is True
    assert world.toggle_music_mute() is True
    assert world.toggle_scanlines() is False

    loaded = world.persistence.load()
    assert loaded.muted is True
    assert loaded.music_muted is True
    assert loaded.scanlines is False


def test_renderer_renders_all_states(config: GameConfig, world: GameWorld) -> None:
    screen = pygame.Surface((config.screen_width, config.screen_height))
    renderer = GameRenderer(config)

    for state in (
        GameState.MENU,
        GameState.BESTIARY,
        GameState.PLAYING,
        GameState.PAUSED,
        GameState.UPGRADE,
        GameState.GAME_OVER,
    ):
        if state == GameState.PLAYING:
            world.start_new_game()
        elif state == GameState.UPGRADE:
            world.start_new_game()
            world._spawn_wave(3)
            world.aliens.empty()
            world._handle_wave_cleared()
        else:
            world.state = state
        renderer.render(screen, world)
