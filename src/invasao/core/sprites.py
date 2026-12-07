from __future__ import annotations

from enum import Enum
import pygame

from invasao.core.settings import ShipClass


class AlienKind(str, Enum):
    """Tipos de alienígenas disponíveis no jogo."""

    SCOUT = "scout"
    SHOOTER = "shooter"
    TANK = "tank"
    DIVER = "diver"
    SPLITTER = "splitter"
    SHIELD_BEARER = "shield_bearer"


class PowerUpKind(str, Enum):
    """Tipos de power-ups colecionáveis."""

    DOUBLE = "double"
    TRIPLE = "triple"
    RAPID = "rapid"
    SHIELD = "shield"
    LIFE = "life"
    LASER = "laser"
    MAGNET = "magnet"


_SHIP_GRIDS: dict[ShipClass, list[str]] = {
    ShipClass.INTERCEPTOR: [
        ".......CC.......",
        "......CCCC......",
        "......CWWC......",
        ".....CCWWCC.....",
        "....CCCWWCCC....",
        "...BCCCCCCCCB...",
        "..BBCCWWWWCCBB..",
        ".BBBCCWWWWCCBBB.",
        "BB..CCCCCCCC..BB",
        "B...CCOOOOCC...B",
        "......OOOO......",
    ],
    ShipClass.VANGUARD: [
        ".......GG.......",
        "......GGGG......",
        ".....GGWWGG.....",
        ".....GGGGGG.....",
        "...CCGGWWGGCC...",
        "...CGGGWWGGGC...",
        "..CCCCCCCCCCCC..",
        ".CCGGGGWWGGGGCC.",
        ".CGGGGGWWGGGGGC.",
        "CCGGGGGGGGGGGGCC",
        "C..GG.OOOO.GG..C",
        "......OOOO......",
    ],
    ShipClass.TITAN: [
        "......AAAA......",
        ".....AAWWAA.....",
        "....AAWWWWAA....",
        "..AAAAWWWWAAAA..",
        "..AARRRRRRRRAA..",
        ".AAARWWWWWWWRAA.",
        "AAAARWWWWWWWRAAA",
        "AAAARRRRRRRRAAAA",
        "AA..AAAAAAAA..AA",
        "AA..AAOOOOAA..AA",
        "......OOOO......",
    ],
}

_DRONE_GRID = [
    "..CC..",
    ".CWWC.",
    "CCCCCC",
    ".C..C.",
]

_SCOUT_FRAMES = [
    [
        "...GG....GG...",
        "....GG..GG....",
        "...GGGGGGGG...",
        "..GGWWGGWWGG..",
        "..GGGGGGGGGG..",
        ".GGGGGGGGGGGG.",
        ".GG.GGGGGG.GG.",
        ".GG.GG..GG.GG.",
        "....GG..GG....",
    ],
    [
        "...GG....GG...",
        ".GG..GGGG..GG.",
        ".GGGGGGGGGGGG.",
        "..GGWWGGWWGG..",
        "..GGGGGGGGGG..",
        "...GGGGGGGG...",
        "..GG.GGGG.GG..",
        ".GG........GG.",
        "..............",
    ],
]

_SHOOTER_FRAMES = [
    [
        "....MMMMMM....",
        "..MMMMMMMMMM..",
        ".MMMMMMMMMMMM.",
        "MMMWWMMMMWWMMM",
        "MMMMMMMMMMMMMM",
        "..MMM.MM.MMM..",
        ".MM...MM...MM.",
        "MM..........MM",
    ],
    [
        "....MMMMMM....",
        "..MMMMMMMMMM..",
        ".MMMMMMMMMMMM.",
        "MMMWWMMMMWWMMM",
        "MMMMMMMMMMMMMM",
        "..MMM.MM.MMM..",
        "..MM..MM..MM..",
        "...MM....MM...",
    ],
]

_TANK_FRAMES = [
    [
        "....AAAAAAAA....",
        "..AAAAAAAAAAAA..",
        ".AAARRRRRRRRAAA.",
        "AAARWWAAAARWWAAA",
        "AAAAAAAAAAAAAAAA",
        "AAAA.AAAAAA.AAAA",
        ".AA..AAAAAA..AA.",
        "..AA........AA..",
        ".AA..........AA.",
    ],
    [
        "....AAAAAAAA....",
        "..AAAAAAAAAAAA..",
        ".AAARRRRRRRRAAA.",
        "AAARWWAAAARWWAAA",
        "AAAAAAAAAAAAAAAA",
        "AAAA.AAAAAA.AAAA",
        ".AA..AAAAAA..AA.",
        ".AA..........AA.",
        "..AA........AA..",
    ],
]

_DIVER_FRAMES = [
    [
        "......OO......",
        ".....OOOO.....",
        "....OOWWOO....",
        "..OOOOOOOOOO..",
        ".OOORRRRRROOO.",
        "OO...OOOO...OO",
        "O.....OO.....O",
    ],
    [
        "......OO......",
        ".....OOOO.....",
        "....OOWWOO....",
        "..OOOOOOOOOO..",
        ".OOORRRRRROOO.",
        ".OO..OOOO..OO.",
        "..O...OO...O..",
    ],
]

_SPLITTER_FRAMES = [
    [
        "..CC......CC..",
        ".CCCC....CCCC.",
        "CCWWCC..CCWWCC",
        "CCCCCCCCCCCCCC",
        ".CCBBBBBBBBCC.",
        "..CC..BB..CC..",
        ".CC........CC.",
    ],
    [
        "..CC......CC..",
        ".CCCC....CCCC.",
        "CCWWCC..CCWWCC",
        "CCCCCCCCCCCCCC",
        ".CCBBBBBBBBCC.",
        "...CC.BB.CC...",
        "..CC......CC..",
    ],
]

_UFO_GRID = [
    "......RRRRRR......",
    "....RRRRRRRRRR....",
    "..RRRRWWWWWWWRRR..",
    ".RRRRRRRRRRRRRRRR.",
    "RRYYRRYYRRYYRRYYRR",
    ".RRRRRRRRRRRRRRRR.",
    "...RRR..RR..RRR...",
]

_BOSS_GRID = [
    "........RRRRRRRR........",
    "......RRRRRRRRRRRR......",
    "....RRRRRWWWWWRRRRR.....",
    "..RRRRRRWWWWWWWRRRRRR...",
    ".RRRRRGGGGGGGGGGGRRRRR..",
    "RRRRRGGWWWRRRRWWWGGGRRRR",
    "RRRRRRRRRRRRRRRRRRRRRRRR",
    "RRRR.RRRRRRRRRRRRRR.RRRR",
    "RRR..RRRR.RRRR.RRRR..RRR",
    ".RR...RR...RR...RR...RR.",
]

_SHIELD_BEARER_FRAMES = [
    [
        "....GGGGGG....",
        "..GGCCCCCCGG..",
        ".GCCCWWWWCCCG.",
        "GCCWWWWWWWWCCG",
        "GCCCCCCCCCCCCG",
        ".GGGG.GG.GGGG.",
        "..GG..GG..GG..",
    ],
    [
        "....CCCCCC....",
        "..CCGGGGGGCC..",
        ".CGGGWWWWGGGC.",
        "CGGWWWWWWWWGGC",
        "CGGGGGGGGGGGGC",
        ".CCCC.GG.CCCC.",
        "..CC..GG..CC..",
    ],
]

_ASTEROID_SMALL_GRID = [
    "...KKKK...",
    ".KKSSSSKK.",
    "KSSSWWSSSK",
    "KSSSSSSSSK",
    ".KSSSSSSK.",
    "..KKKKKK..",
]

_ASTEROID_LARGE_GRID = [
    "....KKKKKK....",
    "..KKSSSSSSKK..",
    ".KSSSWWWWSSSK.",
    "KSSSWWSSSSSSSK",
    "KSSSSSSSSKKKKK",
    "KSSSSSSKKSSSSK",
    ".KSSSSSSSSSSK.",
    "..KKSSSSSSKK..",
    "....KKKKKK....",
]

_CRYSTAL_GRID = [
    "...CC...",
    "..CWWC..",
    ".CWWWWC.",
    "CCWWWWCC",
    ".CCCCCC.",
    "..CCCC..",
    "...CC...",
]

_TWIN_BOSS_GRID = [
    "....MMMMMMMM....",
    "..MMWWWWWWWWMM..",
    ".MMMWWMMMMWWMMM.",
    "MMMRRRRRRRRRRMMM",
    "MM..MMMMMMMM..MM",
    "M....MM..MM....M",
]

_DREADNOUGHT_GRID = [
    "..........AAAAAAAA..........",
    ".......AAAAAAAAAAAAAA.......",
    "....AAARRRRRRRRRRRRAAA......",
    "..AAARRRWWWWWWWWWWWRRRAAA...",
    ".AARRRWWWWWWWWWWWWWWWRRRAA..",
    "AARRRRRRGGGGGGGGGGGRRRRRRAA.",
    "AAAAARRRRRRRRRRRRRRRRRRAAAAA",
    "AAA..RRRRR..RRRR..RRRRR..AAA",
    "AA...RRR.....RR.....RRR...AA",
]

_COLOR_MAP: dict[str, tuple[int, int, int, int]] = {
    "C": (56, 224, 255, 255),
    "B": (32, 132, 225, 255),
    "W": (240, 248, 255, 255),
    "O": (255, 148, 56, 255),
    "G": (74, 245, 148, 255),
    "M": (244, 92, 184, 255),
    "A": (255, 196, 64, 255),
    "R": (255, 74, 98, 255),
    "Y": (255, 240, 120, 255),
    "K": (110, 98, 124, 255),
    "S": (162, 148, 178, 255),
}


def _render_grid(
    grid: list[str],
    pixel_size: int = 4,
    flash_white: bool = False,
) -> pygame.Surface:
    rows = len(grid)
    cols = max(len(row) for row in grid)
    surface = pygame.Surface((cols * pixel_size, rows * pixel_size), pygame.SRCALPHA)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            color = (255, 255, 255, 255) if flash_white else _COLOR_MAP[ch]
            pygame.draw.rect(
                surface,
                color,
                pygame.Rect(x * pixel_size, y * pixel_size, pixel_size, pixel_size),
            )
    return surface


def _build_powerup_icon(kind: PowerUpKind) -> pygame.Surface:
    colors = {
        PowerUpKind.DOUBLE: (56, 224, 255),
        PowerUpKind.TRIPLE: (244, 92, 184),
        PowerUpKind.RAPID: (255, 206, 72),
        PowerUpKind.SHIELD: (74, 245, 148),
        PowerUpKind.LIFE: (255, 92, 118),
        PowerUpKind.LASER: (150, 255, 255),
        PowerUpKind.MAGNET: (180, 140, 255),
    }
    labels = {
        PowerUpKind.DOUBLE: "2X",
        PowerUpKind.TRIPLE: "3X",
        PowerUpKind.RAPID: "RF",
        PowerUpKind.SHIELD: "SH",
        PowerUpKind.LIFE: "+1",
        PowerUpKind.LASER: "LZ",
        PowerUpKind.MAGNET: "MG",
    }
    base = colors[kind]
    surf = pygame.Surface((34, 22), pygame.SRCALPHA)
    pygame.draw.rect(surf, (18, 26, 48, 235), surf.get_rect(), border_radius=8)
    pygame.draw.rect(surf, (*base, 255), surf.get_rect(), width=2, border_radius=8)
    font = pygame.font.SysFont("monospace", 13, bold=True)
    text = font.render(labels[kind], True, base)
    surf.blit(text, text.get_rect(center=surf.get_rect().center))
    return surf


class SpriteAtlas:
    """Cache central de sprites para todas as naves, inimigos, drones e cápsulas."""

    def __init__(self) -> None:
        self.ships: dict[ShipClass, pygame.Surface] = {
            ship_cls: _render_grid(grid, pixel_size=4)
            for ship_cls, grid in _SHIP_GRIDS.items()
        }
        self.ship_icons: dict[ShipClass, pygame.Surface] = {
            ship_cls: pygame.transform.smoothscale(surf, (28, 20))
            for ship_cls, surf in self.ships.items()
        }
        # Compatibilidade direta caso algo acesse atlas.ship / ship_icon
        self.ship = self.ships[ShipClass.INTERCEPTOR]
        self.ship_icon = self.ship_icons[ShipClass.INTERCEPTOR]
        self.p2_ship = _render_grid(
            [
                ".......MM.......",
                "......MMMM......",
                "......MWWM......",
                ".....MMWWMM.....",
                "....MMMWWMMM....",
                "...BMMMMMMMMB...",
                "..BBMMWWWWMMBB..",
                ".BBBMMWWWWMMBBB.",
                "BB..MMMMMMMM..BB",
                "B...MMOOOOMM...B",
                "......OOOO......",
            ],
            pixel_size=4,
        )
        self.drone = _render_grid(_DRONE_GRID, pixel_size=3)

        raw_aliens = {
            AlienKind.SCOUT: _SCOUT_FRAMES,
            AlienKind.SHOOTER: _SHOOTER_FRAMES,
            AlienKind.TANK: _TANK_FRAMES,
            AlienKind.DIVER: _DIVER_FRAMES,
            AlienKind.SPLITTER: _SPLITTER_FRAMES,
            AlienKind.SHIELD_BEARER: _SHIELD_BEARER_FRAMES,
        }
        self.aliens: dict[AlienKind, list[pygame.Surface]] = {
            kind: [_render_grid(f, pixel_size=3) for f in frames]
            for kind, frames in raw_aliens.items()
        }
        self.aliens_flash: dict[AlienKind, list[pygame.Surface]] = {
            kind: [_render_grid(f, pixel_size=3, flash_white=True) for f in frames]
            for kind, frames in raw_aliens.items()
        }

        self.ufo = _render_grid(_UFO_GRID, pixel_size=4)
        self.boss = _render_grid(_BOSS_GRID, pixel_size=6)
        self.boss_flash = _render_grid(_BOSS_GRID, pixel_size=6, flash_white=True)
        self.twin_boss = _render_grid(_TWIN_BOSS_GRID, pixel_size=5)
        self.twin_boss_flash = _render_grid(_TWIN_BOSS_GRID, pixel_size=5, flash_white=True)
        self.dreadnought = _render_grid(_DREADNOUGHT_GRID, pixel_size=6)
        self.dreadnought_flash = _render_grid(_DREADNOUGHT_GRID, pixel_size=6, flash_white=True)
        self.asteroid_small = _render_grid(_ASTEROID_SMALL_GRID, pixel_size=4)
        self.asteroid_small_flash = _render_grid(_ASTEROID_SMALL_GRID, pixel_size=4, flash_white=True)
        self.asteroid_large = _render_grid(_ASTEROID_LARGE_GRID, pixel_size=4)
        self.asteroid_large_flash = _render_grid(_ASTEROID_LARGE_GRID, pixel_size=4, flash_white=True)
        self.crystal = _render_grid(_CRYSTAL_GRID, pixel_size=3)
        self.powerups: dict[PowerUpKind, pygame.Surface] = {
            kind: _build_powerup_icon(kind) for kind in PowerUpKind
        }
