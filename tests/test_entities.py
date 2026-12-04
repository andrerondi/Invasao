from __future__ import annotations

from invasao.core.settings import GameConfig, ShipClass, UpgradeKind
from invasao.core.sprites import AlienKind, PowerUpKind, SpriteAtlas
from invasao.entities.alien import Alien, Boss
from invasao.entities.barrier import BarrierBlock
from invasao.entities.bullet import Bullet
from invasao.entities.player import Player


def test_player_movement_and_reset_sync(config: GameConfig) -> None:
    atlas = SpriteAtlas()
    player = Player(config, atlas)

    player.moving_right = True
    player.update(0.5)
    assert player.x > config.screen_width // 2
    assert player.rect.centerx == int(player.x)

    player.reset_position()
    assert player.x == float(config.screen_width // 2)
    assert player.rect.centerx == config.screen_width // 2


def test_player_dash_and_cooldown(config: GameConfig) -> None:
    atlas = SpriteAtlas()
    player = Player(config, atlas)
    start_x = player.x
    player.moving_right = True

    assert player.trigger_dash() is True
    assert player.trigger_dash() is False  # Em cooldown
    player.update(0.08)
    assert player.x > start_x
    assert player.invuln_timer > 0.0


def test_player_ship_classes_and_wingmen(config: GameConfig) -> None:
    atlas = SpriteAtlas()
    vanguard = Player(config, atlas, ShipClass.VANGUARD)
    vanguard.reset_full(ShipClass.VANGUARD)
    assert vanguard.has_shield is True

    vanguard.apply_upgrade(UpgradeKind.WINGMAN)
    bullets = vanguard.spawn_bullets()
    assert len(bullets) == 2  # Tiro principal + 1 drone


def test_piercing_laser_bullet_survives_first_hit() -> None:
    bullet = Bullet(100, 100, 0, -500, (150, 255, 255), pierce=3)
    assert bullet.register_hit(1) is True
    assert bullet.register_hit(1) is False  # Mesmo alvo não consome novo hit
    assert bullet.pierce == 2
    assert bullet.register_hit(2) is True
    assert bullet.register_hit(3) is True
    assert not bullet.alive()


def test_player_powerup_weapon_modes(config: GameConfig) -> None:
    atlas = SpriteAtlas()
    player = Player(config, atlas)

    assert len(player.spawn_bullets()) == 1

    player.apply_powerup(PowerUpKind.DOUBLE)
    assert len(player.spawn_bullets()) == 2

    player.apply_powerup(PowerUpKind.TRIPLE)
    bullets = player.spawn_bullets()
    assert len(bullets) == 3
    assert any(b.vx < 0 for b in bullets)
    assert any(b.vx > 0 for b in bullets)


def test_alien_tank_and_diver_behavior() -> None:
    atlas = SpriteAtlas()
    tank = Alien(AlienKind.TANK, 100, 100, atlas)
    assert tank.hp == 2
    assert tank.take_damage(1) is False
    assert tank.take_damage(1) is True

    diver = Alien(AlienKind.DIVER, 200, 100, atlas)
    diver.start_dive(400)
    diver.update_dive(0.2)
    assert diver.y > 100


def test_barrier_block_erosion() -> None:
    block = BarrierBlock(50, 50)
    assert block.hit() is False
    assert block.hit() is True


def test_boss_fires_and_takes_damage(config: GameConfig) -> None:
    atlas = SpriteAtlas()
    boss = Boss(config, atlas, wave=5)
    initial_hp = boss.hp

    fired: list = []
    for _ in range(40):
        fired.extend(boss.update(0.05))
    assert len(fired) > 0

    assert boss.take_damage(1) is False
    assert boss.hp == initial_hp - 1
