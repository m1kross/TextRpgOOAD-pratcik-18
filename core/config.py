"""GameConfig and persistence repository abstraction (DIP boundary between CORE and DATA)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from core.character import Character
from core.models import CharacterProfile


@dataclass
class GameConfig:
    """Serializable state of a turn-based game session."""

    characters: list[Character] = field(default_factory=list)
    current_turn_number: int = 0
    history_log: list[str] = field(default_factory=list)


class IPersistenceRepository(ABC):
    """Abstract interface for saving/loading game states and custom characters."""

    @abstractmethod
    def fetch_character_profile(self, key: str) -> CharacterProfile:
        """Load a character profile by key from storage or built-in catalog."""

    @abstractmethod
    def save_character_profile(self, key: str, profile: CharacterProfile) -> None:
        """Persist a custom user-created character profile."""

    @abstractmethod
    def list_character_keys(self) -> list[str]:
        """Return all available built-in and custom character keys."""

    @abstractmethod
    def save_config(self, slot: str, config: GameConfig) -> None:
        """Persist game state into a named save slot and mark it as last save."""

    @abstractmethod
    def load_config(self, slot: str) -> GameConfig:
        """Restore game state from a specific save slot."""

    @abstractmethod
    def load_last_config(self) -> tuple[str, GameConfig]:
        """Restore the most recently saved game state and return (slot_name, config)."""

    @abstractmethod
    def has_last_save(self) -> bool:
        """Return True if at least one saved game exists."""