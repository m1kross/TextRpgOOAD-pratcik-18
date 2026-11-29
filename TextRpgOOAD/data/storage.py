"""File-system JSON persistence repository storing saves and custom characters in OS app data."""

from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path

from core.config import GameConfig, IPersistenceRepository
from core.models import Ability, CharacterProfile, DamageType, Item
from data.serializer import GameJsonSerializer


def get_default_data_dir(app_name: str = "TextRpgOOAD") -> Path:
    """
    Resolve an OS-appropriate user storage directory:
    - Windows: %LOCALAPPDATA%\\<app_name> (AppData\\Local)
    - Linux/macOS: ~/.<app_name_lowercase>
    """
    local_app_data = os.environ.get("LOCALAPPDATA")
    if os.name == "nt" and local_app_data:
        return Path(local_app_data) / app_name
    return Path.home() / f".{app_name.lower()}"


def _default_catalog() -> dict[str, CharacterProfile]:
    """Built-in starter characters available before any custom ones are created."""
    return {
        "knight": CharacterProfile(
            name="Knight",
            max_health=120.0,
            damage=24.0,
            armor=8.0,
            phys_resist=0.15,
            magic_resist=0.10,
            speed=100,
            items=[Item("Iron Blade", bonus_flat=4.0, bonus_armor=2.0)],
            abilities=[
                Ability("Shield Bash", damage_type=DamageType.PHYSICAL, base_power=28.0),
            ],
        ),
        "mage": CharacterProfile(
            name="Mage",
            max_health=90.0,
            damage=14.0,
            armor=3.0,
            phys_resist=0.05,
            magic_resist=0.25,
            speed=150,
            items=[Item("Arcane Staff", bonus_flat=5.0, bonus_prof=0.15)],
            abilities=[
                Ability(
                    "Arcane Bolt",
                    damage_type=DamageType.MAGIC,
                    base_power=30.0,
                    res_pen=0.10,
                ),
                Ability("Mend", base_power=20.0, is_heal=True),
            ],
        ),
        "assassin": CharacterProfile(
            name="Assassin",
            max_health=85.0,
            damage=20.0,
            armor=4.0,
            phys_resist=0.10,
            magic_resist=0.10,
            speed=200,
            abilities=[
                Ability("Shadow Strike", damage_type=DamageType.PHYSICAL, base_power=25.0),
            ],
        ),
    }


class JsonFilePersistence(IPersistenceRepository):
    """Persists GameConfig saves and custom CharacterProfile files as JSON on disk."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir: Path = (base_dir or get_default_data_dir()).resolve()
        self.saves_dir: Path = self.base_dir / "saves"
        self.characters_dir: Path = self.base_dir / "characters"
        self.metadata_file: Path = self.saves_dir / "metadata.json"

        self.saves_dir.mkdir(parents=True, exist_ok=True)
        self.characters_dir.mkdir(parents=True, exist_ok=True)
        self._builtin_catalog = _default_catalog()

    @staticmethod
    def _sanitize_name(raw: str) -> str:
        cleaned = "".join(ch for ch in raw.strip().lower() if ch.isalnum() or ch in ("_", "-"))
        if not cleaned:
            raise ValueError(f"Invalid storage key: '{raw}'")
        return cleaned

    def _character_path(self, key: str) -> Path:
        return self.characters_dir / f"{self._sanitize_name(key)}.json"

    def _save_path(self, slot: str) -> Path:
        return self.saves_dir / f"{self._sanitize_name(slot)}.json"

    def save_character_profile(self, key: str, profile: CharacterProfile) -> None:
        path = self._character_path(key)
        path.write_text(GameJsonSerializer.serialize_profile(profile), encoding="utf-8")

    def fetch_character_profile(self, key: str) -> CharacterProfile:
        custom_path = self._character_path(key)
        if custom_path.exists():
            return GameJsonSerializer.deserialize_profile(custom_path.read_text(encoding="utf-8"))

        normalized = self._sanitize_name(key)
        if normalized in self._builtin_catalog:
            return deepcopy(self._builtin_catalog[normalized])

        raise KeyError(f"Character profile '{key}' not found in custom files or catalog.")

    def list_character_keys(self) -> list[str]:
        custom_keys = {p.stem for p in self.characters_dir.glob("*.json")}
        return sorted(custom_keys | set(self._builtin_catalog.keys()))

    def save_config(self, slot: str, config: GameConfig) -> None:
        safe_slot = self._sanitize_name(slot)
        target = self._save_path(safe_slot)
        target.write_text(GameJsonSerializer.serialize_config(config), encoding="utf-8")

        meta = {"last_save": safe_slot}
        self.metadata_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    def load_config(self, slot: str) -> GameConfig:
        target = self._save_path(slot)
        if not target.exists():
            raise FileNotFoundError(f"Save slot '{slot}' not found at {target}")
        return GameJsonSerializer.deserialize_config(target.read_text(encoding="utf-8"))

    def has_last_save(self) -> bool:
        if not self.metadata_file.exists():
            return False
        meta = json.loads(self.metadata_file.read_text(encoding="utf-8"))
        last_slot = meta.get("last_save")
        return bool(last_slot) and self._save_path(str(last_slot)).exists()

    def load_last_config(self) -> tuple[str, GameConfig]:
        if not self.has_last_save():
            raise FileNotFoundError("No previous save found to continue from.")
        meta = json.loads(self.metadata_file.read_text(encoding="utf-8"))
        last_slot = str(meta["last_save"])
        return last_slot, self.load_config(last_slot)