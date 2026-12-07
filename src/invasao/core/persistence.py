from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path

from invasao.core.settings import Difficulty, GameMode, HANGAR_CATALOG, ShipClass


@dataclass(frozen=True)
class AchievementDef:
    id: str
    title: str
    description: str


ACHIEVEMENT_CATALOG: tuple[AchievementDef, ...] = (
    AchievementDef("first_blood", "PRIMEIRO ABATE", "Destrua seu primeiro invasor"),
    AchievementDef("combo_master", "MESTRE DO COMBO", "Alcance Combo x5 em uma partida"),
    AchievementDef("untouchable", "INTOCÁVEL", "Complete uma onda inteira sem sofrer dano"),
    AchievementDef("ufo_hunter", "CAÇADOR DE ÓVNIS", "Destrua um disco voador bônus"),
    AchievementDef("boss_slayer", "EXTERMINADOR DE CHEFE", "Derrote uma Nave-Mãe"),
    AchievementDef("emp_blast", "PULSO ELETROMAGNÉTICO", "Use a Bomba EMP para limpar 5+ tiros"),
    AchievementDef("wave_10", "SOBREVIVENTE GALÁCTICO", "Alcance a Onda 10"),
    AchievementDef("meteor_crusher", "DESTRUIDOR DE METEOROS", "Destrua 10 asteroides espaciais"),
    AchievementDef("dreadnought_slayer", "CAÇADOR DE COLOSSOS", "Derrote o Dreadnought (Onda 15+)"),
    AchievementDef("hangar_upgrade", "ENGENHEIRO ESTELAR", "Compre uma melhoria no Hangar"),
)

ACHIEVEMENT_BY_ID: dict[str, AchievementDef] = {a.id: a for a in ACHIEVEMENT_CATALOG}


@dataclass
class LeaderboardEntry:
    initials: str
    score: int
    wave: int
    difficulty: str = "PILOTO"


@dataclass
class SaveData:
    """Dados persistentes do jogador: recordes, top 5, conquistas e preferências."""

    high_score: int = 0
    best_wave: int = 1
    total_kills: int = 0
    crystals: int = 0
    asteroids_destroyed: int = 0
    muted: bool = False
    music_muted: bool = False
    music_volume: float = 0.75
    sfx_volume: float = 1.0
    scanlines: bool = True
    coop_enabled: bool = False
    game_mode: str = GameMode.ARCADE.value
    difficulty: str = Difficulty.PILOT.value
    ship_class: str = ShipClass.INTERCEPTOR.value
    hangar_levels: dict[str, int] = field(default_factory=dict)
    achievements: list[str] = field(default_factory=list)
    leaderboard: list[LeaderboardEntry] = field(default_factory=list)

    def qualifies_for_leaderboard(self, score: int, max_entries: int = 5) -> bool:
        if score <= 0:
            return False
        if len(self.leaderboard) < max_entries:
            return True
        return score > self.leaderboard[-1].score

    def insert_leaderboard(self, entry: LeaderboardEntry, max_entries: int = 5) -> None:
        cleaned = (entry.initials.strip().upper()[:10] or "AAA")
        normalized = LeaderboardEntry(
            initials=cleaned,
            score=max(0, int(entry.score)),
            wave=max(1, int(entry.wave)),
            difficulty=entry.difficulty,
        )
        self.leaderboard.append(normalized)
        self.leaderboard.sort(key=lambda item: (item.score, item.wave), reverse=True)
        self.leaderboard = self.leaderboard[:max_entries]
        if self.leaderboard:
            self.high_score = max(self.high_score, self.leaderboard[0].score)


class PersistenceManager:
    """Gerencia leitura e gravação atômica de recordes, conquistas e preferências."""

    def __init__(self, save_path: Path | None = None) -> None:
        self.save_path = save_path or (Path.home() / ".invasao" / "save.json")

    def load(self) -> SaveData:
        """Carrega o arquivo de progresso ou retorna valores padrão se inválido/ausente."""
        try:
            if not self.save_path.exists():
                return SaveData()
            raw = json.loads(self.save_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return SaveData()

            raw_lb = raw.get("leaderboard", [])
            leaderboard: list[LeaderboardEntry] = []
            if isinstance(raw_lb, list):
                for item in raw_lb:
                    if isinstance(item, dict):
                        leaderboard.append(
                            LeaderboardEntry(
                                initials=str(item.get("initials", "AAA")).strip()[:10].upper() or "AAA",
                                score=max(0, int(item.get("score", 0))),
                                wave=max(1, int(item.get("wave", 1))),
                                difficulty=str(item.get("difficulty", "PILOTO")),
                            )
                        )
            leaderboard.sort(key=lambda e: (e.score, e.wave), reverse=True)
            leaderboard = leaderboard[:5]

            raw_ach = raw.get("achievements", [])
            achievements = [
                str(a) for a in raw_ach if isinstance(a, str) and a in ACHIEVEMENT_BY_ID
            ] if isinstance(raw_ach, list) else []

            diff = str(raw.get("difficulty", Difficulty.PILOT.value))
            if diff not in {d.value for d in Difficulty}:
                diff = Difficulty.PILOT.value

            ship = str(raw.get("ship_class", ShipClass.INTERCEPTOR.value))
            if ship not in {s.value for s in ShipClass}:
                ship = ShipClass.INTERCEPTOR.value

            mode = str(raw.get("game_mode", GameMode.ARCADE.value))
            if mode not in {m.value for m in GameMode}:
                mode = GameMode.ARCADE.value

            raw_hangar = raw.get("hangar_levels", {})
            valid_hangar = {spec.id.value: spec.max_level for spec in HANGAR_CATALOG}
            hangar_levels: dict[str, int] = {}
            if isinstance(raw_hangar, dict):
                for k, v in raw_hangar.items():
                    if k in valid_hangar:
                        hangar_levels[k] = max(0, min(valid_hangar[k], int(v)))

            return SaveData(
                high_score=max(0, int(raw.get("high_score", 0))),
                best_wave=max(1, int(raw.get("best_wave", 1))),
                total_kills=max(0, int(raw.get("total_kills", 0))),
                crystals=max(0, int(raw.get("crystals", 0))),
                asteroids_destroyed=max(0, int(raw.get("asteroids_destroyed", 0))),
                muted=bool(raw.get("muted", False)),
                music_muted=bool(raw.get("music_muted", False)),
                music_volume=max(0.0, min(1.0, float(raw.get("music_volume", 0.75)))),
                sfx_volume=max(0.0, min(1.0, float(raw.get("sfx_volume", 1.0)))),
                scanlines=bool(raw.get("scanlines", True)),
                coop_enabled=bool(raw.get("coop_enabled", False)),
                game_mode=mode,
                difficulty=diff,
                ship_class=ship,
                hangar_levels=hangar_levels,
                achievements=achievements,
                leaderboard=leaderboard,
            )
        except (OSError, ValueError, TypeError):
            return SaveData()

    def save(self, data: SaveData) -> None:
        """Grava o progresso de forma atômica evitando corrupção."""
        try:
            self.save_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.save_path.with_suffix(".tmp")
            payload = asdict(data)
            tmp_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp_path.replace(self.save_path)
        except OSError:
            pass
