from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class GameState(str, Enum):
    """Estados principais da máquina de estados do jogo."""

    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    UPGRADE = "upgrade"
    BESTIARY = "bestiary"
    GAME_OVER = "game_over"


class Difficulty(str, Enum):
    """Níveis de dificuldade selecionáveis no menu."""

    CADET = "cadet"
    PILOT = "pilot"
    ACE = "ace"


class ShipClass(str, Enum):
    """Classes de espaçonaves jogáveis."""

    INTERCEPTOR = "interceptor"
    VANGUARD = "vanguard"
    TITAN = "titan"


class UpgradeKind(str, Enum):
    """Melhorias táticas estilo roguelite entre ondas."""

    FIRE_RATE = "fire_rate"
    WINGMAN = "wingman"
    RECHARGE_SHIELD = "recharge_shield"
    PIERCING = "piercing"
    THRUSTERS = "thrusters"
    EMP_OVERCHARGE = "emp_overcharge"


@dataclass(frozen=True)
class DifficultyProfile:
    label: str
    speed_mult: float
    fire_rate_mult: float
    score_mult: float
    lives_delta: int


DIFFICULTY_PROFILES: dict[Difficulty, DifficultyProfile] = {
    Difficulty.CADET: DifficultyProfile("CADETE", 0.80, 0.78, 0.85, 1),
    Difficulty.PILOT: DifficultyProfile("PILOTO", 1.00, 1.00, 1.00, 0),
    Difficulty.ACE: DifficultyProfile("PESADELO", 1.24, 1.28, 1.40, -1),
}


@dataclass(frozen=True)
class ShipSpec:
    label: str
    subtitle: str
    speed: float
    fire_cooldown: float
    lives_bonus: int
    starts_with_shield: bool
    accent: tuple[int, int, int]


SHIP_SPECS: dict[ShipClass, ShipSpec] = {
    ShipClass.INTERCEPTOR: ShipSpec(
        "INTERCEPTADOR",
        "Alta velocidade e cadência rápida",
        speed=560.0,
        fire_cooldown=0.18,
        lives_bonus=0,
        starts_with_shield=False,
        accent=(56, 224, 255),
    ),
    ShipClass.VANGUARD: ShipSpec(
        "VANGUARD",
        "Equilibrada, inicia com Escudo",
        speed=480.0,
        fire_cooldown=0.22,
        lives_bonus=0,
        starts_with_shield=True,
        accent=(74, 245, 148),
    ),
    ShipClass.TITAN: ShipSpec(
        "TITÃ",
        "Blindagem pesada (+1 Vida)",
        speed=415.0,
        fire_cooldown=0.24,
        lives_bonus=1,
        starts_with_shield=False,
        accent=(255, 196, 64),
    ),
}


@dataclass(frozen=True)
class UpgradeSpec:
    title: str
    description: str
    accent: tuple[int, int, int]


UPGRADE_SPECS: dict[UpgradeKind, UpgradeSpec] = {
    UpgradeKind.FIRE_RATE: UpgradeSpec(
        "GATILHO TURBO",
        "-16% no intervalo entre disparos",
        (255, 206, 72),
    ),
    UpgradeKind.WINGMAN: UpgradeSpec(
        "DRONE ALIADO",
        "Adiciona +1 drone orbital que atira junto",
        (56, 224, 255),
    ),
    UpgradeKind.RECHARGE_SHIELD: UpgradeSpec(
        "ESCUDO REGENERATIVO",
        "Ativa escudo no início de cada onda",
        (74, 245, 148),
    ),
    UpgradeKind.PIERCING: UpgradeSpec(
        "MUNIÇÃO PERFURANTE",
        "Seus tiros atravessam +1 inimigo",
        (244, 92, 184),
    ),
    UpgradeKind.THRUSTERS: UpgradeSpec(
        "PROPULSORES MK.II",
        "+15% velocidade e Dash mais rápido",
        (130, 210, 255),
    ),
    UpgradeKind.EMP_OVERCHARGE: UpgradeSpec(
        "NÚCLEO EMP + VIDA",
        "+50% recarga EMP e +1 Vida imediata",
        (255, 92, 118),
    ),
}


@dataclass(frozen=True)
class Palette:
    """Paleta de cores arcade espacial."""

    bg_deep: tuple[int, int, int] = (7, 10, 22)
    bg_nebula: tuple[int, int, int] = (18, 24, 52)
    text_primary: tuple[int, int, int] = (238, 244, 255)
    text_muted: tuple[int, int, int] = (145, 162, 198)
    accent_cyan: tuple[int, int, int] = (56, 224, 255)
    accent_green: tuple[int, int, int] = (74, 245, 148)
    accent_gold: tuple[int, int, int] = (255, 206, 72)
    accent_magenta: tuple[int, int, int] = (244, 92, 184)
    accent_red: tuple[int, int, int] = (255, 82, 102)
    panel_bg: tuple[int, int, int] = (14, 20, 42)
    panel_border: tuple[int, int, int] = (62, 92, 158)


@dataclass
class GameConfig:
    """Configurações globais da engine e balanceamento do jogo."""

    title: str = "Invasão Alien"
    screen_width: int = 1280
    screen_height: int = 720
    target_fps: int = 60
    max_dt: float = 0.05

    # Jogador
    player_speed: float = 480.0
    player_lives: int = 3
    max_lives: int = 6
    fire_cooldown: float = 0.22
    rapid_fire_cooldown: float = 0.10
    player_invuln_duration: float = 2.0
    player_bullet_speed: float = 780.0
    max_player_bullets: int = 16

    # Dash e EMP
    dash_duration: float = 0.16
    dash_cooldown: float = 2.4
    dash_speed_mult: float = 2.65
    emp_charge_per_kill: float = 9.0
    emp_charge_boss_ufo: float = 30.0

    # Inimigos e ondas
    base_fleet_speed: float = 72.0
    fleet_speed_scale: float = 1.11
    fleet_drop_distance: float = 22.0
    enemy_bullet_speed: float = 340.0
    base_enemy_fire_interval: float = 1.35
    min_enemy_fire_interval: float = 0.32
    ufo_interval_min: float = 15.0
    ufo_interval_max: float = 25.0
    ufo_speed: float = 225.0
    boss_every_n_waves: int = 5
    upgrade_every_n_waves: int = 3
    diver_interval_base: float = 7.5

    # Combo & Power-ups
    combo_timeout: float = 2.6
    max_combo: int = 5
    powerup_drop_chance: float = 0.15
    powerup_fall_speed: float = 145.0
    powerup_duration: float = 9.0
    magnet_pull_speed: float = 380.0

    # Transições
    wave_banner_duration: float = 2.0

    palette: Palette = Palette()

    def fleet_speed_for_wave(self, wave: int, difficulty: Difficulty = Difficulty.PILOT) -> float:
        """Retorna a velocidade horizontal base da frota para onda e dificuldade."""
        exponent = max(0, wave - 1)
        base = min(260.0, self.base_fleet_speed * (self.fleet_speed_scale ** exponent))
        return base * DIFFICULTY_PROFILES[difficulty].speed_mult

    def enemy_fire_interval_for_wave(
        self,
        wave: int,
        difficulty: Difficulty = Difficulty.PILOT,
    ) -> float:
        """Retorna o intervalo médio entre disparos inimigos conforme onda e dificuldade."""
        reduction = max(0, wave - 1) * 0.10
        base = max(self.min_enemy_fire_interval, self.base_enemy_fire_interval - reduction)
        return max(0.24, base / DIFFICULTY_PROFILES[difficulty].fire_rate_mult)
