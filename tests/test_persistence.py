from __future__ import annotations

from pathlib import Path

from invasao.core.persistence import LeaderboardEntry, PersistenceManager, SaveData
from invasao.core.settings import Difficulty, ShipClass


def test_persistence_roundtrip_with_leaderboard_and_achievements(tmp_path: Path) -> None:
    save_file = tmp_path / "save.json"
    manager = PersistenceManager(save_file)
    assert manager.load() == SaveData()

    data = SaveData(
        high_score=4200,
        best_wave=7,
        total_kills=99,
        muted=True,
        music_muted=True,
        scanlines=False,
        difficulty=Difficulty.ACE.value,
        ship_class=ShipClass.TITAN.value,
        achievements=["first_blood", "combo_master"],
    )
    data.insert_leaderboard(LeaderboardEntry("and", 4200, 7, "PESADELO"))
    data.insert_leaderboard(LeaderboardEntry("pro", 1500, 3, "PILOTO"))
    manager.save(data)

    loaded = manager.load()
    assert loaded.high_score == 4200
    assert loaded.music_muted is True
    assert loaded.scanlines is False
    assert loaded.difficulty == Difficulty.ACE.value
    assert loaded.ship_class == ShipClass.TITAN.value
    assert loaded.achievements == ["first_blood", "combo_master"]
    assert len(loaded.leaderboard) == 2
    assert loaded.leaderboard[0].initials == "AND"


def test_leaderboard_keeps_top_5_sorted(tmp_path: Path) -> None:
    data = SaveData()
    for idx, score in enumerate([100, 500, 300, 900, 700, 400]):
        data.insert_leaderboard(LeaderboardEntry(f"P{idx}", score, idx + 1, "PILOTO"))

    assert len(data.leaderboard) == 5
    assert [e.score for e in data.leaderboard] == [900, 700, 500, 400, 300]
    assert data.qualifies_for_leaderboard(350) is True
    assert data.qualifies_for_leaderboard(200) is False


def test_persistence_handles_corrupted_json(tmp_path: Path) -> None:
    save_file = tmp_path / "save.json"
    save_file.write_text("{corrompido", encoding="utf-8")

    manager = PersistenceManager(save_file)
    assert manager.load() == SaveData()
