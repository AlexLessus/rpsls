"""Persistence layer - JSON file storage for profiles and settings."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
import logging

from domain.game import PlayerProfile

logger = logging.getLogger(__name__)


class JsonStorage:
    """Simple JSON file storage with atomic writes."""

    def __init__(self, base_path: Path | str):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _atomic_write(self, path: Path, data: dict) -> None:
        temp_path = path.with_suffix(".tmp")
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            temp_path.replace(path)
        except Exception as e:
            logger.error(f"Failed to write {path}: {e}")
            if temp_path.exists():
                temp_path.unlink()
            raise

    def save(self, key: str, data: dict) -> None:
        path = self.base_path / f"{key}.json"
        self._atomic_write(path, data)

    def load(self, key: str, default: dict | None = None) -> dict | None:
        path = self.base_path / f"{key}.json"
        if not path.exists():
            return default
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load {path}: {e}")
            return default

    def delete(self, key: str) -> None:
        path = self.base_path / f"{key}.json"
        if path.exists():
            path.unlink()

    def exists(self, key: str) -> bool:
        return (self.base_path / f"{key}.json").exists()

    def list_keys(self) -> list[str]:
        return [p.stem for p in self.base_path.glob("*.json")]


class ProfileRepository:
    """Repository for player profiles."""

    def __init__(self, storage: JsonStorage):
        self.storage = storage

    def save(self, profile: PlayerProfile) -> None:
        self.storage.save(f"profile_{profile.name}", profile.to_dict())

    def load(self, name: str) -> PlayerProfile | None:
        data = self.storage.load(f"profile_{name}")
        if data:
            return PlayerProfile.from_dict(data)
        return None

    def load_or_create(self, name: str) -> PlayerProfile:
        profile = self.load(name)
        if profile is None:
            profile = PlayerProfile(name=name)
            self.save(profile)
        return profile

    def list_profiles(self) -> list[str]:
        return [k.replace("profile_", "") for k in self.storage.list_keys() if k.startswith("profile_")]

    def delete(self, name: str) -> None:
        self.storage.delete(f"profile_{name}")


class SettingsRepository:
    """Repository for application settings."""

    DEFAULT_SETTINGS = {
        "difficulty": "normal",
        "player_name": "Jugador",
        "sound_enabled": True,
        "music_volume": 0.5,
        "sfx_volume": 0.7,
        "theme": "cyberpunk",
        "animations_enabled": True,
        "show_ai_thoughts": True,
        "language": "es",
        "window_geometry": None,
    }

    def __init__(self, storage: JsonStorage):
        self.storage = storage

    def load(self) -> dict:
        data = self.storage.load("settings", self.DEFAULT_SETTINGS.copy())
        # Merge with defaults for new keys
        merged = self.DEFAULT_SETTINGS.copy()
        if data:
            merged.update(data)
        return merged

    def save(self, settings: dict) -> None:
        self.storage.save("settings", settings)

    def get(self, key: str, default: Any = None) -> Any:
        settings = self.load()
        return settings.get(key, default)

    def set(self, key: str, value: Any) -> None:
        settings = self.load()
        settings[key] = value
        self.save(settings)


class HistoryRepository:
    """Repository for game history/replays."""

    def __init__(self, storage: JsonStorage):
        self.storage = storage

    def save_game(self, game_data: dict) -> str:
        """Save a complete game record. Returns game ID."""
        import uuid
        game_id = uuid.uuid4().hex[:12]
        self.storage.save(f"history_{game_id}", game_data)
        return game_id

    def load_game(self, game_id: str) -> dict | None:
        return self.storage.load(f"history_{game_id}")

    def list_games(self, limit: int = 50) -> list[dict]:
        keys = sorted(
            [k for k in self.storage.list_keys() if k.startswith("history_")],
            reverse=True
        )[:limit]
        games = []
        for key in keys:
            data = self.storage.load(key)
            if data:
                games.append({
                    "id": key.replace("history_", ""),
                    "date": data.get("profile", {}).get("last_played", ""),
                    "mode": data.get("tournament", {}).get("mode", "single") if data.get("tournament") else "single",
                    "result": "win" if data.get("final_stats", {}).get("player_wins", 0) > data.get("final_stats", {}).get("ai_wins", 0) else "loss",
                    "rounds": data.get("final_stats", {}).get("rounds", 0),
                })
        return games

    def delete_game(self, game_id: str) -> None:
        self.storage.delete(f"history_{game_id}")