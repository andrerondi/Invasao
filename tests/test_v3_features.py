from __future__ import annotations

import pygame

from invasao.core.settings import (
    BossKind,
    GameConfig,
    GameMode,
    GameState,
    HangarUpgradeId,
    SectorBiome,
    biome_for_wave,
)
from invasao.core.sprites import AlienKind
from invasao.entities.alien import Asteroid, Crystal
from invasao.entities.bullet import Bullet
from invasao.game.world import GameWorld
from invasao.ui.renderer import GameRenderer


def test_biomes_rotate_across_sectors(world: GameWorld) -> None:
    assert biome_for_wave(1) == SectorBiome.ORBIT
    assert biome_for_wave(6) == SectorBiome.ASTEROID_BELT
    assert biome_for_wave(11) == SectorBiome.CRIMSON_NEBULA
    assert biome_for_wave(16) == SectorBiome.CYBER_CITADEL

    world.start_new_game()
    world._spawn_wave(6)
    assert world.starfield.biome == SectorBiome.ASTEROID_BELT


def test_wave_two_v_formation_and_wave_four_asteroid_field(world: GameWorld) -> None:
    world.start_new_game()
    world._spawn_wave(2)
    assert len(world.aliens) > 0

    world._spawn_wave(4)
    assert len(world.aliens) == 0
    assert world._asteroid_wave_remaining > 0


def test_shield_bearer_protects_nearby_aliens_until_destroyed(world: GameWorld) -> None:
    world.start_new_game()
    world._spawn_wave(3)
    supporters = [a for a in world.aliens if a.kind == AlienKind.SHIELD_BEARER]
    assert len(supporters) >= 1
    supporter = supporters[0]

    protected_allies = [a for a in world.aliens if a.protected]
    assert len(protected_allies) >= 1
    protected = protected_allies[0]
    hp_before = protected.hp

    # Tiro no aliado protegido não reduz HP enquanto Escudeiro estiver vivo
    world.player_bullets.add(Bullet(protected.rect.centerx, protected.rect.centery, 0.0, 0.0, (0, 255, 255)))
    world.update(0.001)
    assert protected.hp == hp_before

    # Destrói o Escudeiro -> proteção dos aliados cai imediatamente
    supporter.hp = 1
    world.player_bullets.add(Bullet(supporter.rect.centerx, supporter.rect.centery, 0.0, 0.0, (0, 255, 255)))
    world.update(0.001)
    assert not supporter.alive()
    assert protected.protected is False


def test_three_unique_bosses_and_dreadnought_laser(world: GameWorld) -> None:
    world.start_new_game()

    world._spawn_wave(5)
    assert len(world.boss_group) == 1
    assert next(iter(world.boss_group)).kind == BossKind.MOTHERSHIP

    world._spawn_wave(10)
    assert len(world.boss_group) == 2
    assert all(b.kind == BossKind.TWIN_HUNTERS for b in world.boss_group)

    world._spawn_wave(15)
    assert len(world.boss_group) == 1
    dread = next(iter(world.boss_group))
    assert dread.kind == BossKind.DREADNOUGHT

    # Avança até o Mega-Laser disparar
    dread.laser_cooldown = 0.02
    for _ in range(30):
        dread.update(0.05)
    assert dread.laser_active_timer > 0.0
    assert dread.laser_beam_rect() is not None


def test_boss_rush_jumps_between_bosses(world: GameWorld) -> None:
    world.toggle_game_mode()
    assert world.game_mode == GameMode.BOSS_RUSH
    world.start_new_game()
    assert world.stats.wave == 5
    assert len(world.boss_group) == 1

    world.boss_group.empty()
    world._handle_wave_cleared()
    assert world.state == GameState.UPGRADE
    assert world.select_upgrade(0) is True
    assert world.stats.wave == 10
    assert len(world.boss_group) == 2


def test_crystals_hangar_purchase_and_bonuses(world: GameWorld) -> None:
    world.start_new_game()
    ast = Asteroid(world.player.x, 220.0, 0.0, 0.0, world.atlas, large=False)
    ast.hp = 1
    world.asteroids.add(ast)
    world.player_bullets.add(Bullet(ast.x, ast.y, 0.0, 0.0, (0, 255, 255)))
    world.update(0.001)
    assert len(world.crystals) == 1

    # Dá cristais suficientes e compra upgrades permanentes no Hangar
    world.save_data.crystals = 30
    assert world.buy_hangar_upgrade(HangarUpgradeId.HULL_PLATING) is True
    assert world.buy_hangar_upgrade(HangarUpgradeId.EMP_CAPACITOR) is True
    assert "hangar_upgrade" in world.save_data.achievements

    world.start_new_game()
    assert world.stats.lives == 4  # 3 base + 1 Hull Plating
    assert world.stats.emp_charge == 25.0


def test_overdrive_activates_on_combo5_streak(world: GameWorld) -> None:
    world.start_new_game()
    targets = list(world.aliens)[:9]
    for alien in targets:
        alien.hp = 1
        alien.protected = False
        world.player_bullets.add(Bullet(alien.rect.centerx, alien.rect.centery, 0.0, 0.0, (0, 255, 255)))
        world.update(0.001)

    assert world.player.overdrive_timer > 0.0
    # Garante que atirar durante o Overdrive funciona sem erros e aumenta cadência
    spawned = world.player.spawn_bullets()
    assert len(spawned) >= 1
    assert any(label == "OVERDRIVE" for label, _, _ in world.player.active_powerups())


def test_renderer_renders_hangar_and_dreadnought(config: GameConfig, world: GameWorld) -> None:
    screen = pygame.Surface((config.screen_width, config.screen_height))
    renderer = GameRenderer(config)

    world.state = GameState.HANGAR
    renderer.render(screen, world)

    world.start_new_game()
    world._spawn_wave(15)
    dread = next(iter(world.boss_group))
    dread.laser_active_timer = 0.4
    world.crystals.add(Crystal(300, 300, world.atlas))
    world.asteroids.add(Asteroid(500, 260, 0, 0, world.atlas, large=True))
    renderer.render(screen, world)
