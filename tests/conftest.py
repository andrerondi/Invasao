from __future__ import annotations

import os
from pathlib import Path
import pytest
import pygame

from invasao.core.persistence import PersistenceManager
from invasao.core.settings import GameConfig
from invasao.game.world import GameWorld


os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


@pytest.fixture(scope="session", autouse=True)
def pygame_session():
    pygame.init()
    yield
    pygame.quit()


@pytest.fixture
def config() -> GameConfig:
    return GameConfig()


@pytest.fixture
def world(tmp_path: Path, config: GameConfig) -> GameWorld:
    persistence = PersistenceManager(tmp_path / "save.json")
    return GameWorld(config=config, persistence=persistence, rng_seed=123)
