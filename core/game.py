"""Central Game facade delegating storage operations to IPersistenceRepository."""

from __future__ import annotations

from core.character import Character
from core.config import GameConfig, IPersistenceRepository
from core.models import CharacterProfile
from core.turn import ActionId, Turn, TurnActionRecord


class Game:
    """Core game controller decoupled from concrete storage format and UI."""

    def __init__(self, repository: IPersistenceRepository) -> None:
        self._repository = repository
        self.config: GameConfig = GameConfig()
        self.turns: list[Turn] = []
        self._active_turn: Turn | None = None

    def setup_game(self, roster_keys: list[str] | None = None) -> GameConfig:
        """Create a new GameConfig using profiles loaded from persistence."""
        keys = roster_keys or ["knight", "mage"]
        characters = [
            Character(self._repository.fetch_character_profile(key)) for key in keys
        ]
        self.config = GameConfig(characters=characters, current_turn_number=0, history_log=[])
        return self.config

    def start_game(self, config: GameConfig) -> None:
        """Start or resume a session from a GameConfig."""
        self.config = config
        self.turns = []
        self._active_turn = None

    def save_custom_character(self, key: str, profile: CharacterProfile) -> None:
        """Persist a user-created character profile to disk."""
        self._repository.save_character_profile(key, profile)

    def load_character(self, profile: CharacterProfile) -> Character:
        """Add a Character instance directly into the active session."""
        character = Character(profile)
        self.config.characters.append(character)
        return character

    def load_character_by_key(self, key: str) -> Character:
        """Load a built-in or previously saved custom character into the session."""
        profile = self._repository.fetch_character_profile(key)
        return self.load_character(profile)

    def get_character(self, name: str) -> Character:
        for char in self.config.characters:
            if char.name.lower() == name.lower():
                return char
        raise KeyError(f"Character '{name}' is not in the current game.")

    def begin_next_turn(self) -> list[str]:
        """Advance turn counter and compute speed-ordered action queue."""
        self.config.current_turn_number += 1
        turn = Turn(
            turn_number=self.config.current_turn_number,
            participants=self.config.characters,
        )
        order = turn.begin_turn()
        self.turns.append(turn)
        self._active_turn = turn
        return order

    def perform_action(
        self,
        action_id: ActionId,
        actor_name: str,
        target_name: str,
        ability_index: int = 0,
    ) -> TurnActionRecord:
        """Execute an action in the current turn and append to battle history."""
        if self._active_turn is None:
            self.begin_next_turn()
        assert self._active_turn is not None

        actor = self.get_character(actor_name)
        target = self.get_character(target_name)
        record = self._active_turn.act(action_id, actor, target, ability_index=ability_index)
        summary = (
            f"Turn {record.turn_number}: {record.actor} -> {record.target} "
            f"[{record.detail}] value={record.value} (target HP={record.target_hp_after})"
        )
        self.config.history_log.append(summary)
        return record

    def get_history(self) -> list[str]:
        return list(self.config.history_log)

    def get_statuses(self) -> list[dict[str, object]]:
        return [char.check_status() for char in self.config.characters]

    def save_state(self, slot: str = "autosave") -> None:
        """Save current game state to persistent storage."""
        self._repository.save_config(slot, self.config)

    def load_state(self, slot: str) -> GameConfig:
        """Load a specific save slot and resume the session."""
        restored = self._repository.load_config(slot)
        self.start_game(restored)
        return restored

    def load_last_save(self) -> str:
        """Continue the game from the most recent save slot; returns the slot name."""
        slot_name, restored = self._repository.load_last_config()
        self.start_game(restored)
        return slot_name