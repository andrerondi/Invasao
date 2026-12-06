from __future__ import annotations

from dataclasses import dataclass, field
import random
import pygame
from pygame.sprite import Group

from invasao.core.audio import SoundBank
from invasao.core.persistence import (
    ACHIEVEMENT_BY_ID,
    AchievementDef,
    LeaderboardEntry,
    PersistenceManager,
    SaveData,
)
from invasao.core.settings import (
    DIFFICULTY_PROFILES,
    Difficulty,
    GameConfig,
    GameState,
    SHIP_SPECS,
    ShipClass,
    UpgradeKind,
)
from invasao.core.sprites import AlienKind, PowerUpKind, SpriteAtlas
from invasao.core.vfx import Starfield, VFXManager
from invasao.entities.alien import Alien, Boss, PowerUp, UFO
from invasao.entities.barrier import create_barriers
from invasao.entities.bullet import Bullet
from invasao.entities.player import Player


@dataclass
class MatchStats:
    """Estatísticas dinâmicas da partida atual."""

    score: int = 0
    wave: int = 1
    lives: int = 3
    kills: int = 0
    combo: int = 1
    max_combo: int = 1
    combo_timer: float = 0.0
    emp_charge: float = 0.0
    is_new_high_score: bool = False
    wave_damage_taken: bool = False
    applied_upgrades: list[UpgradeKind] = field(default_factory=list)


class GameWorld:
    """Núcleo de simulação do jogo com dificuldades, naves, EMP, upgrades e conquistas."""

    def __init__(
        self,
        config: GameConfig | None = None,
        atlas: SpriteAtlas | None = None,
        sound: SoundBank | None = None,
        persistence: PersistenceManager | None = None,
        rng_seed: int | None = None,
    ) -> None:
        self.config = config or GameConfig()
        self.atlas = atlas or SpriteAtlas()
        self.sound = sound or SoundBank(enabled=False)
        self.persistence = persistence or PersistenceManager()
        self.save_data: SaveData = self.persistence.load()
        self.sound.muted = self.save_data.muted
        self.sound.music_muted = self.save_data.music_muted

        self.difficulty = Difficulty(self.save_data.difficulty)
        self.ship_class = ShipClass(self.save_data.ship_class)
        self.scanlines_enabled = self.save_data.scanlines
        self.coop_enabled = self.save_data.coop_enabled

        self.rng = random.Random(rng_seed)
        self.state = GameState.MENU
        self.stats = MatchStats(lives=self.config.player_lives)

        self.starfield = Starfield(self.config.screen_width, self.config.screen_height)
        self.vfx = VFXManager()
        self.players: list[Player] = [
            Player(self.config, self.atlas, self.ship_class, player_id=1),
            Player(self.config, self.atlas, self.ship_class, player_id=2),
        ]
        self.pending_rumbles: list[tuple[int | None, float, float, int]] = []

        self.player_bullets = Group()
        self.enemy_bullets = Group()
        self.aliens = Group()
        self.divers = Group()
        self.barriers = Group()
        self.powerups = Group()
        self.ufo_group = Group()
        self.boss_group = Group()

        self.fleet_direction = 1
        self._fleet_anim_timer = 0.0
        self._fleet_anim_frame = 0
        self._initial_fleet_count = 1

        self._enemy_fire_timer = self.config.base_enemy_fire_interval
        self._diver_timer = self.config.diver_interval_base
        self._ufo_timer = self.rng.uniform(self.config.ufo_interval_min, self.config.ufo_interval_max)
        self.wave_banner_timer = 0.0
        self.wave_banner_text = ""

        # Upgrades e Conquistas
        self.upgrade_choices: list[UpgradeKind] = []
        self._pending_wave_after_upgrade: int | None = None
        self.achievement_toast: tuple[AchievementDef, float] | None = None
        self._achievement_queue: list[AchievementDef] = []

        # Leaderboard entry (Game Over)
        self.awaiting_initials = False
        self.initials_buffer = ""
        self._score_submitted = False

        self.sync_music()

    @property
    def player(self) -> Player:
        return self.players[0]

    def active_players(self) -> list[Player]:
        return self.players if self.coop_enabled else self.players[:1]

    def consume_rumbles(self) -> list[tuple[int | None, float, float, int]]:
        events = list(self.pending_rumbles)
        self.pending_rumbles.clear()
        return events

    def _queue_rumble(self, slot: int | None, low: float, high: float, duration_ms: int) -> None:
        self.pending_rumbles.append((slot, low, high, duration_ms))

    def toggle_coop(self) -> bool:
        self.coop_enabled = not self.coop_enabled
        self.save_data.coop_enabled = self.coop_enabled
        self.persistence.save(self.save_data)
        return self.coop_enabled

    def sync_music(self) -> None:
        """Sincroniza a faixa musical adequada ao estado atual."""
        if self.state in (GameState.MENU, GameState.BESTIARY):
            self.sound.play_music("menu", ducked=False)
        elif self.state == GameState.PLAYING:
            track = "boss" if len(self.boss_group) > 0 else "gameplay"
            self.sound.play_music(track, ducked=False)
        elif self.state in (GameState.PAUSED, GameState.UPGRADE):
            track = "boss" if len(self.boss_group) > 0 else "gameplay"
            self.sound.play_music(track, ducked=True)
        elif self.state == GameState.GAME_OVER:
            self.sound.play_music("menu", ducked=True)

    def cycle_difficulty(self, step: int = 1) -> Difficulty:
        order = list(Difficulty)
        idx = (order.index(self.difficulty) + step) % len(order)
        self.difficulty = order[idx]
        self.save_data.difficulty = self.difficulty.value
        self.persistence.save(self.save_data)
        return self.difficulty

    def cycle_ship_class(self, step: int = 1) -> ShipClass:
        order = list(ShipClass)
        idx = (order.index(self.ship_class) + step) % len(order)
        self.ship_class = order[idx]
        self.player.set_ship_class(self.ship_class)
        self.save_data.ship_class = self.ship_class.value
        self.persistence.save(self.save_data)
        return self.ship_class

    def start_new_game(self) -> None:
        """Inicia uma nova partida limpa aplicando dificuldade, classe da nave e modo 1P/2P."""
        diff_profile = DIFFICULTY_PROFILES[self.difficulty]
        ship_spec = SHIP_SPECS[self.ship_class]
        coop_bonus = 1 if self.coop_enabled else 0
        start_lives = max(
            1,
            min(
                self.config.max_lives,
                self.config.player_lives + diff_profile.lives_delta + ship_spec.lives_bonus + coop_bonus,
            ),
        )

        self.stats = MatchStats(lives=start_lives)
        if self.coop_enabled:
            self.players[0].reset_full(self.ship_class, x_override=self.config.screen_width * 0.38)
            self.players[1].reset_full(self.ship_class, x_override=self.config.screen_width * 0.62)
        else:
            self.players[0].reset_full(self.ship_class)
            self.players[1].reset_full(self.ship_class)
        self.pending_rumbles.clear()
        self.player_bullets.empty()
        self.enemy_bullets.empty()
        self.aliens.empty()
        self.divers.empty()
        self.powerups.empty()
        self.ufo_group.empty()
        self.boss_group.empty()
        self.vfx.clear()
        self.upgrade_choices = []
        self._pending_wave_after_upgrade = None
        self.awaiting_initials = False
        self._score_submitted = False

        self.barriers = create_barriers(self.config, count=4)
        self._ufo_timer = self.rng.uniform(self.config.ufo_interval_min, self.config.ufo_interval_max)
        self.state = GameState.PLAYING
        self._spawn_wave(1)
        self.sync_music()

    def _spawn_wave(self, wave: int) -> None:
        self.stats.wave = wave
        self.stats.wave_damage_taken = False
        self.fleet_direction = 1
        self.player_bullets.empty()
        self.enemy_bullets.empty()
        self.aliens.empty()
        self.divers.empty()
        self.boss_group.empty()

        for p in self.active_players():
            if p.recharge_shield_each_wave:
                p.has_shield = True

        if wave >= 10:
            self._unlock_achievement("wave_10")

        self.wave_banner_timer = self.config.wave_banner_duration
        if wave % self.config.boss_every_n_waves == 0:
            boss = Boss(self.config, self.atlas, wave)
            self.boss_group.add(boss)
            self._initial_fleet_count = 1
            self.wave_banner_text = f"ONDA {wave} — ALERTA: NAVE-MÃE!"
            self.sound.play("boss_warn")
            self.sync_music()
            return

        self.wave_banner_text = f"ONDA {wave}"
        rows = min(5, 3 + (wave - 1) // 2)
        cols = min(11, 8 + (wave - 1) // 2)

        sample_width = 48
        spacing_x = 64
        spacing_y = 48
        total_width = (cols - 1) * spacing_x + sample_width
        start_x = (self.config.screen_width - total_width) // 2
        start_y = 92
        extra_tank_hp = max(0, (wave - 1) // 4)

        for row in range(rows):
            if row == 0 and wave >= 3:
                kind = AlienKind.SPLITTER
            elif row == 0 and wave >= 2:
                kind = AlienKind.TANK
            elif row == 1 and wave >= 2:
                kind = AlienKind.DIVER
            elif row <= 1:
                kind = AlienKind.SHOOTER
            else:
                kind = AlienKind.SCOUT

            for col in range(cols):
                x = start_x + col * spacing_x
                y = start_y + row * spacing_y
                extra = extra_tank_hp if kind == AlienKind.TANK else 0
                self.aliens.add(Alien(kind, x, y, self.atlas, extra_hp=extra))

        self._initial_fleet_count = max(1, len(self.aliens))
        self._enemy_fire_timer = self.config.enemy_fire_interval_for_wave(wave, self.difficulty)
        self._diver_timer = max(3.5, self.config.diver_interval_base - wave * 0.35)
        self.sync_music()

    def trigger_dash(self, player_idx: int = 0) -> bool:
        """Aciona o Dash da nave indicada com feedback sonoro, visual e vibração."""
        if self.state != GameState.PLAYING:
            return False
        active = self.active_players()
        if not (0 <= player_idx < len(active)):
            return False
        actor = active[player_idx]
        if not actor.trigger_dash():
            return False
        self.sound.play("dash")
        self._queue_rumble(player_idx, 0.20, 0.35, 90)
        self.vfx.spawn_explosion(actor.x, actor.y, self.config.palette.accent_cyan, count=10, speed_max=140.0)
        return True

    def trigger_emp(self, player_idx: int = 0) -> bool:
        """Dispara a Bomba EMP se energia == 100%, limpando projéteis e causando dano."""
        if self.state != GameState.PLAYING or self.stats.emp_charge < 100.0:
            return False

        active = self.active_players()
        actor = active[player_idx] if 0 <= player_idx < len(active) else self.player
        self.stats.emp_charge = 0.0
        cleared_bullets = len(self.enemy_bullets)
        for bullet in list(self.enemy_bullets):
            self.vfx.spawn_explosion(bullet.x, bullet.y, self.config.palette.accent_cyan, count=4, speed_max=70.0)
            bullet.kill()

        self.sound.play("emp")
        self.vfx.add_shake(0.55)
        self._queue_rumble(None, 0.70, 0.90, 260)
        self.vfx.spawn_shockwave(actor.x, actor.y, self.config.palette.accent_cyan, max_radius=620.0, duration=0.55)
        self.vfx.spawn_floating_text(actor.x, actor.rect.top - 22, "PULSO EMP!", self.config.palette.accent_cyan, life=1.1)

        if cleared_bullets >= 5:
            self._unlock_achievement("emp_blast")

        # Causa 1 de dano em mergulhadores e aliens próximos (metade inferior da tela)
        for diver in list(self.divers):
            if diver.take_damage(1):
                self._on_enemy_destroyed(diver.rect.centerx, diver.rect.centery, diver.points, diver.color)

        for alien in list(self.aliens):
            if alien.rect.centery >= self.config.screen_height * 0.45:
                if alien.take_damage(1):
                    self._on_enemy_destroyed(alien.rect.centerx, alien.rect.centery, alien.points, alien.color)
        return True

    def select_upgrade(self, index: int) -> bool:
        """Aplica a escolha de upgrade roguelite em todos os jogadores ativos."""
        if self.state != GameState.UPGRADE or not (0 <= index < len(self.upgrade_choices)):
            return False
        chosen = self.upgrade_choices[index]
        for p in self.active_players():
            p.apply_upgrade(chosen)
        self.stats.applied_upgrades.append(chosen)
        if chosen == UpgradeKind.EMP_OVERCHARGE:
            self.stats.lives = min(self.config.max_lives, self.stats.lives + 1)

        self.sound.play("upgrade")
        next_wave = self._pending_wave_after_upgrade or (self.stats.wave + 1)
        self.upgrade_choices = []
        self._pending_wave_after_upgrade = None
        self.state = GameState.PLAYING
        self._spawn_wave(next_wave)
        return True

    def update(self, dt: float) -> None:
        """Avança um passo da simulação com delta time seguro."""
        dt = min(dt, self.config.max_dt)
        self.starfield.update(dt)
        self.vfx.update(dt)
        self._update_achievement_toast(dt)

        if self.state != GameState.PLAYING:
            return

        if self.wave_banner_timer > 0.0:
            self.wave_banner_timer = max(0.0, self.wave_banner_timer - dt)

        if self.stats.combo > 1:
            self.stats.combo_timer -= dt
            if self.stats.combo_timer <= 0.0:
                self.stats.combo = 1
                self.stats.combo_timer = 0.0

        max_bullets = self.config.max_player_bullets * len(self.active_players())
        for p in self.active_players():
            p.update(dt)
            if p.firing and p.can_fire(len(self.player_bullets)) and len(self.player_bullets) < max_bullets:
                for bullet in p.spawn_bullets():
                    self.player_bullets.add(bullet)
                self.sound.play("shoot")

        self.player_bullets.update(dt, self.config)
        self.enemy_bullets.update(dt, self.config)

        for powerup in list(self.powerups):
            magnet_holders = [p for p in self.active_players() if p.magnet_timer > 0.0]
            if magnet_holders:
                target = min(magnet_holders, key=lambda p: abs(p.x - powerup.x))
                powerup.pull_toward(target.x, target.y, self.config.magnet_pull_speed, dt)
            else:
                powerup.update(dt, self.config.screen_height)

        self.ufo_group.update(dt)
        self._update_ufo_spawner(dt)
        self._update_fleet(dt)
        self._update_divers(dt)
        self._update_boss(dt)
        self._update_enemy_firing(dt)
        self._handle_collisions()

        if self.state == GameState.PLAYING and len(self.aliens) == 0 and len(self.divers) == 0 and len(self.boss_group) == 0:
            self._handle_wave_cleared()

    def _handle_wave_cleared(self) -> None:
        self.sound.play("wave_clear")
        if not self.stats.wave_damage_taken:
            self._unlock_achievement("untouchable")

        next_wave = self.stats.wave + 1
        was_boss = self.stats.wave % self.config.boss_every_n_waves == 0
        if was_boss or (self.stats.wave % self.config.upgrade_every_n_waves == 0):
            self.wave_banner_timer = 0.0
            pool = list(UpgradeKind)
            if self.player.wingmen_count >= 2:
                pool.remove(UpgradeKind.WINGMAN)
            if self.player.recharge_shield_each_wave:
                pool.remove(UpgradeKind.RECHARGE_SHIELD)
            self.upgrade_choices = self.rng.sample(pool, min(3, len(pool)))
            self._pending_wave_after_upgrade = next_wave
            for p in self.players:
                p.moving_left = False
                p.moving_right = False
                p.firing = False
            self.state = GameState.UPGRADE
            self.sync_music()
            return

        self._spawn_wave(next_wave)

    def _update_ufo_spawner(self, dt: float) -> None:
        if len(self.ufo_group) > 0 or len(self.boss_group) > 0:
            return
        self._ufo_timer -= dt
        if self._ufo_timer <= 0.0:
            direction = self.rng.choice([-1, 1])
            self.ufo_group.add(UFO(self.config, self.atlas, direction))
            self._ufo_timer = self.rng.uniform(self.config.ufo_interval_min, self.config.ufo_interval_max)

    def _update_fleet(self, dt: float) -> None:
        if len(self.aliens) == 0:
            return

        remaining_ratio = len(self.aliens) / self._initial_fleet_count
        panic_boost = 1.0 + (1.0 - remaining_ratio) * 0.65
        speed = self.config.fleet_speed_for_wave(self.stats.wave, self.difficulty) * panic_boost

        self._fleet_anim_timer += dt * panic_boost
        if self._fleet_anim_timer >= 0.35:
            self._fleet_anim_timer = 0.0
            self._fleet_anim_frame = 1 - self._fleet_anim_frame

        dx = self.fleet_direction * speed * dt
        margin = 24
        hit_edge = False
        for alien in self.aliens:
            next_left = alien.rect.left + dx
            next_right = alien.rect.right + dx
            if (self.fleet_direction > 0 and next_right >= self.config.screen_width - margin) or (
                self.fleet_direction < 0 and next_left <= margin
            ):
                hit_edge = True
                break

        if hit_edge:
            self.fleet_direction *= -1
            dy = self.config.fleet_drop_distance
            for alien in self.aliens:
                alien.move(0.0, dy)
                alien.sync_animation(self._fleet_anim_frame, dt)
        else:
            for alien in self.aliens:
                alien.move(dx, 0.0)
                alien.sync_animation(self._fleet_anim_frame, dt)

        for alien in self.aliens:
            if alien.rect.bottom >= self.player.rect.top + 8:
                self._handle_fleet_breach()
                break

    def _update_divers(self, dt: float) -> None:
        # Lança um mergulhador periodicamente
        if len(self.aliens) > 0 and len(self.divers) < 2:
            self._diver_timer -= dt
            if self._diver_timer <= 0.0:
                diver_candidates = [a for a in self.aliens if a.kind == AlienKind.DIVER]
                if diver_candidates:
                    chosen = self.rng.choice(diver_candidates)
                    self.aliens.remove(chosen)
                    self.divers.add(chosen)
                    chosen.start_dive(self.player.x)
                self._diver_timer = max(3.5, self.config.diver_interval_base - self.stats.wave * 0.35)

        for diver in list(self.divers):
            diver.update_dive(dt)
            diver.sync_animation(self._fleet_anim_frame, dt)
            if diver.rect.top > self.config.screen_height + 24:
                diver.kill()

    def _handle_fleet_breach(self) -> None:
        self._damage_player(force_bypass_shield=True)
        if self.state != GameState.PLAYING:
            return
        min_y = min(a.rect.top for a in self.aliens) if len(self.aliens) else 92
        shift_up = min_y - 92
        if shift_up > 0:
            for alien in self.aliens:
                alien.move(0.0, -shift_up)

    def _update_boss(self, dt: float) -> None:
        for boss in self.boss_group:
            new_bullets = boss.update(dt)
            if new_bullets:
                self.sound.play("enemy_shoot")
                for b in new_bullets:
                    self.enemy_bullets.add(b)

    def _update_enemy_firing(self, dt: float) -> None:
        if len(self.aliens) == 0:
            return
        self._enemy_fire_timer -= dt
        if self._enemy_fire_timer > 0.0:
            return

        interval = self.config.enemy_fire_interval_for_wave(self.stats.wave, self.difficulty)
        self._enemy_fire_timer = interval * self.rng.uniform(0.7, 1.25)

        shooters = [a for a in self.aliens if a.kind == AlienKind.SHOOTER]
        pool = shooters if shooters else list(self.aliens)
        if not pool:
            return

        columns: dict[int, Alien] = {}
        for alien in pool:
            col_key = alien.rect.centerx // 48
            existing = columns.get(col_key)
            if existing is None or alien.rect.bottom > existing.rect.bottom:
                columns[col_key] = alien

        shooter = self.rng.choice(list(columns.values()))
        bullet = Bullet(
            shooter.rect.centerx,
            shooter.rect.bottom + 4,
            0.0,
            self.config.enemy_bullet_speed * DIFFICULTY_PROFILES[self.difficulty].speed_mult,
            self.config.palette.accent_magenta,
            is_enemy=True,
            width=4,
            height=14,
        )
        self.enemy_bullets.add(bullet)
        self.sound.play("enemy_shoot")

    def _handle_collisions(self) -> None:
        # 1. Projéteis x Barreiras
        for group in (self.player_bullets, self.enemy_bullets):
            barrier_hits = pygame.sprite.groupcollide(group, self.barriers, True, False)
            for _, blocks in barrier_hits.items():
                for block in blocks:
                    if block.hit():
                        self.vfx.spawn_explosion(
                            block.rect.centerx,
                            block.rect.centery,
                            self.config.palette.accent_green,
                            count=4,
                            speed_max=80.0,
                        )

        pygame.sprite.groupcollide(self.aliens, self.barriers, False, True)
        pygame.sprite.groupcollide(self.divers, self.barriers, False, True)

        # 2. Projéteis do jogador x Aliens (frota + mergulhadores) com suporte a perfuração
        for target_group in (self.aliens, self.divers):
            alien_hits = pygame.sprite.groupcollide(self.player_bullets, target_group, False, False)
            for bullet, hit_aliens in alien_hits.items():
                for alien in hit_aliens:
                    if not alien.alive() or not bullet.alive():
                        continue
                    if not bullet.register_hit(id(alien)):
                        continue
                    destroyed = alien.take_damage(1)
                    if destroyed:
                        self._on_enemy_destroyed(alien.rect.centerx, alien.rect.centery, alien.points, alien.color)
                        if alien.kind == AlienKind.SPLITTER:
                            self._split_enemy(alien.rect.centerx, alien.rect.centery)
                        self._maybe_drop_powerup(alien.rect.centerx, alien.rect.centery)
                    else:
                        self.sound.play("alien_hit")
                        self.vfx.spawn_explosion(bullet.x, bullet.y, (255, 255, 255), count=5, speed_max=100.0)

        # 3. Mergulhadores x Jogadores
        for actor in self.active_players():
            if pygame.sprite.spritecollide(actor, self.divers, True):
                self.vfx.spawn_explosion(actor.x, actor.y, self.config.palette.accent_gold, count=14, speed_max=180.0)
                self._damage_player(actor, force_bypass_shield=False)

        # 4. Projéteis do jogador x UFO
        ufo_hits = pygame.sprite.groupcollide(self.player_bullets, self.ufo_group, True, True)
        for _, ufos in ufo_hits.items():
            for ufo in ufos:
                self.sound.play("ufo_explode")
                self.vfx.add_shake(0.35)
                self._queue_rumble(None, 0.30, 0.45, 140)
                self._charge_emp(self.config.emp_charge_boss_ufo)
                self._award_points(ufo.points, ufo.rect.centerx, ufo.rect.centery, self.config.palette.accent_gold)
                self._unlock_achievement("ufo_hunter")
                self.vfx.spawn_explosion(ufo.rect.centerx, ufo.rect.centery, self.config.palette.accent_red, count=26, speed_max=260.0)
                self._spawn_specific_powerup(ufo.rect.centerx, ufo.rect.centery)

        # 5. Projéteis do jogador x Boss
        boss_hits = pygame.sprite.groupcollide(self.player_bullets, self.boss_group, False, False)
        for bullet, bosses in boss_hits.items():
            for boss in bosses:
                if not boss.alive() or not bullet.alive():
                    continue
                if not bullet.register_hit(id(boss)):
                    continue
                destroyed = boss.take_damage(1)
                self.vfx.spawn_explosion(bullet.x, bullet.y, self.config.palette.accent_gold, count=6, speed_max=110.0)
                if destroyed:
                    self.sound.play("ufo_explode")
                    self.vfx.add_shake(0.75)
                    self._queue_rumble(None, 0.90, 1.0, 420)
                    self._charge_emp(self.config.emp_charge_boss_ufo)
                    self._award_points(boss.points, boss.rect.centerx, boss.rect.centery, self.config.palette.accent_gold)
                    self._unlock_achievement("boss_slayer")
                    self.vfx.spawn_explosion(boss.rect.centerx, boss.rect.centery, self.config.palette.accent_red, count=48, speed_max=340.0)
                    self._spawn_specific_powerup(boss.rect.centerx, boss.rect.centery, PowerUpKind.LIFE)
                else:
                    self.sound.play("alien_hit")

        # 6. Power-ups x Jogadores
        for actor in self.active_players():
            for powerup in pygame.sprite.spritecollide(actor, self.powerups, True):
                self._collect_powerup(powerup, actor)

        # 7. Projéteis inimigos x Jogadores
        for actor in self.active_players():
            if pygame.sprite.spritecollide(actor, self.enemy_bullets, True):
                self._damage_player(actor, force_bypass_shield=False)

    def _split_enemy(self, cx: float, cy: float) -> None:
        """Divide um Splitter destruído em 2 Scouts velozes."""
        for offset in (-22, 22):
            mini = Alien(AlienKind.SCOUT, cx + offset - 18, cy, self.atlas)
            self.aliens.add(mini)

    def _on_enemy_destroyed(self, x: float, y: float, base_points: int, color: tuple[int, int, int]) -> None:
        self.sound.play("alien_explode")
        self.stats.kills += 1
        self._unlock_achievement("first_blood")
        self._charge_emp(self.config.emp_charge_per_kill)
        self._award_points(base_points, x, y, color)
        self.vfx.spawn_explosion(x, y, color, count=14, speed_max=190.0)
        self.vfx.add_shake(0.12)

    def _charge_emp(self, amount: float) -> None:
        self.stats.emp_charge = min(100.0, self.stats.emp_charge + amount * self.player.emp_charge_mult)

    def _award_points(self, base_points: int, x: float, y: float, color: tuple[int, int, int]) -> None:
        if self.stats.combo_timer > 0.0:
            self.stats.combo = min(self.config.max_combo, self.stats.combo + 1)
        else:
            self.stats.combo = 1
        self.stats.combo_timer = self.config.combo_timeout
        self.stats.max_combo = max(self.stats.max_combo, self.stats.combo)
        if self.stats.combo >= 5:
            self._unlock_achievement("combo_master")

        diff_mult = DIFFICULTY_PROFILES[self.difficulty].score_mult
        gained = int(round(base_points * self.stats.combo * diff_mult))
        self.stats.score += gained

        label = f"+{gained}" if self.stats.combo == 1 else f"+{gained} (x{self.stats.combo})"
        self.vfx.spawn_floating_text(x, y - 10, label, color)

        if self.stats.score > self.save_data.high_score:
            self.save_data.high_score = self.stats.score
            self.stats.is_new_high_score = True

    def _maybe_drop_powerup(self, x: float, y: float) -> None:
        if self.rng.random() <= self.config.powerup_drop_chance:
            self._spawn_specific_powerup(x, y)

    def _spawn_specific_powerup(
        self,
        x: float,
        y: float,
        forced_kind: PowerUpKind | None = None,
    ) -> None:
        if forced_kind is None:
            choices = [
                PowerUpKind.DOUBLE,
                PowerUpKind.TRIPLE,
                PowerUpKind.RAPID,
                PowerUpKind.SHIELD,
                PowerUpKind.LASER,
                PowerUpKind.MAGNET,
                PowerUpKind.LIFE,
            ]
            weights = [24, 15, 20, 16, 12, 8, 5]
            kind = self.rng.choices(choices, weights=weights, k=1)[0]
        else:
            kind = forced_kind
        self.powerups.add(PowerUp(kind, x, y, self.atlas, self.config.powerup_fall_speed))

    def _collect_powerup(self, powerup: PowerUp, actor: Player | None = None) -> None:
        target = actor or self.player
        self.sound.play("powerup")
        labels = {
            PowerUpKind.DOUBLE: ("TIRO DUPLO!", self.config.palette.accent_cyan),
            PowerUpKind.TRIPLE: ("TIRO TRIPLO!", self.config.palette.accent_magenta),
            PowerUpKind.RAPID: ("TIRO RÁPIDO!", self.config.palette.accent_gold),
            PowerUpKind.SHIELD: ("ESCUDO ATIVO!", self.config.palette.accent_green),
            PowerUpKind.LASER: ("LASER PERFURANTE!", (150, 255, 255)),
            PowerUpKind.MAGNET: ("ÍMÃ DE CÁPSULAS!", (180, 140, 255)),
            PowerUpKind.LIFE: ("+1 VIDA!", self.config.palette.accent_red),
        }
        if powerup.kind == PowerUpKind.LIFE:
            self.stats.lives = min(self.config.max_lives, self.stats.lives + 1)
        else:
            target.apply_powerup(powerup.kind)

        text, color = labels[powerup.kind]
        self.vfx.spawn_floating_text(target.x, target.rect.top - 16, text, color, life=1.1)

    def _damage_player(self, actor: Player | None = None, force_bypass_shield: bool = False) -> None:
        target = actor or self.player
        slot = target.player_id - 1
        if target.invuln_timer > 0.0:
            return

        if target.has_shield and not force_bypass_shield:
            target.has_shield = False
            target.invuln_timer = 1.0
            self.sound.play("shield_hit")
            self.vfx.add_shake(0.28)
            self._queue_rumble(slot, 0.40, 0.60, 160)
            self.vfx.spawn_explosion(target.x, target.y, self.config.palette.accent_green, count=22, speed_max=220.0)
            self.vfx.spawn_floating_text(target.x, target.rect.top - 14, "ESCUDO QUEBRADO!", self.config.palette.accent_green)
            return

        self.stats.lives -= 1
        self.stats.wave_damage_taken = True
        self.stats.combo = 1
        self.stats.combo_timer = 0.0
        self.sound.play("player_hit")
        self.vfx.add_shake(0.60)
        self._queue_rumble(slot, 0.85, 0.90, 320)
        self.vfx.spawn_explosion(target.x, target.y, self.config.palette.accent_cyan, count=30, speed_max=280.0)

        if self.stats.lives <= 0:
            self.stats.lives = 0
            self._trigger_game_over()
            return

        target.invuln_timer = self.config.player_invuln_duration

    def _trigger_game_over(self) -> None:
        self.state = GameState.GAME_OVER
        for p in self.players:
            p.moving_left = False
            p.moving_right = False
            p.firing = False
        self.sound.play("game_over")
        self.initials_buffer = ""
        self.awaiting_initials = self.save_data.qualifies_for_leaderboard(self.stats.score)
        self._score_submitted = False
        self._persist_progress()
        self.sync_music()

    def arcade_cycle_char(self, delta: int) -> str:
        """Altera a última letra do nome estilo fliperama (para controle Xbox)."""
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        if not self.initials_buffer:
            self.initials_buffer = alphabet[0] if delta >= 0 else alphabet[-1]
            return self.initials_buffer
        last = self.initials_buffer[-1]
        idx = alphabet.index(last) if last in alphabet else 0
        next_char = alphabet[(idx + delta) % len(alphabet)]
        self.initials_buffer = self.initials_buffer[:-1] + next_char
        return self.initials_buffer

    def arcade_advance_char(self) -> None:
        if len(self.initials_buffer) < 10:
            if not self.initials_buffer:
                self.initials_buffer = "AA"
            else:
                self.initials_buffer += "A"

    def arcade_backspace(self) -> None:
        self.initials_buffer = self.initials_buffer[:-1]

    def submit_leaderboard_initials(self, initials: str | None = None) -> bool:
        """Registra a pontuação atual no Top 5 local."""
        if self._score_submitted or self.stats.score <= 0:
            return False
        tag = (initials if initials is not None else self.initials_buffer).strip().upper()[:10] or "AAA"
        self.save_data.insert_leaderboard(
            LeaderboardEntry(
                initials=tag,
                score=self.stats.score,
                wave=self.stats.wave,
                difficulty=DIFFICULTY_PROFILES[self.difficulty].label,
            )
        )
        self.awaiting_initials = False
        self._score_submitted = True
        self.persistence.save(self.save_data)
        return True

    def _unlock_achievement(self, ach_id: str) -> None:
        if ach_id in self.save_data.achievements or ach_id not in ACHIEVEMENT_BY_ID:
            return
        self.save_data.achievements.append(ach_id)
        ach = ACHIEVEMENT_BY_ID[ach_id]
        self._achievement_queue.append(ach)
        self.sound.play("achievement")
        self.persistence.save(self.save_data)

    def _update_achievement_toast(self, dt: float) -> None:
        if self.achievement_toast is not None:
            ach, remaining = self.achievement_toast
            remaining -= dt
            if remaining <= 0.0:
                self.achievement_toast = None
            else:
                self.achievement_toast = (ach, remaining)

        if self.achievement_toast is None and self._achievement_queue:
            next_ach = self._achievement_queue.pop(0)
            self.achievement_toast = (next_ach, 3.2)

    def _persist_progress(self) -> None:
        self.save_data.high_score = max(self.save_data.high_score, self.stats.score)
        self.save_data.best_wave = max(self.save_data.best_wave, self.stats.wave)
        self.save_data.total_kills += self.stats.kills
        self.save_data.muted = self.sound.muted
        self.save_data.music_muted = self.sound.music_muted
        self.save_data.scanlines = self.scanlines_enabled
        self.persistence.save(self.save_data)

    def toggle_pause(self) -> None:
        if self.state == GameState.PLAYING:
            self.state = GameState.PAUSED
            for p in self.players:
                p.moving_left = False
                p.moving_right = False
                p.firing = False
        elif self.state == GameState.PAUSED:
            self.state = GameState.PLAYING
        self.sync_music()

    def toggle_mute(self) -> bool:
        muted = self.sound.toggle_mute()
        self.save_data.muted = muted
        self.persistence.save(self.save_data)
        return muted

    def toggle_music_mute(self) -> bool:
        music_muted = self.sound.toggle_music_mute()
        self.save_data.music_muted = music_muted
        self.persistence.save(self.save_data)
        return music_muted

    def toggle_scanlines(self) -> bool:
        self.scanlines_enabled = not self.scanlines_enabled
        self.save_data.scanlines = self.scanlines_enabled
        self.persistence.save(self.save_data)
        return self.scanlines_enabled
