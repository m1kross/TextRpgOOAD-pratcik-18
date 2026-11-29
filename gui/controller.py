"""GUI controller bridging Tkinter widgets with CORE (Game) and DATA (JsonFilePersistence)."""

from __future__ import annotations

from core.game import Game
from core.turn import ActionId
from data.storage import JsonFilePersistence


class GameGuiController:
    """Presentation controller isolating UI event handling from Tkinter widgets."""

    def __init__(self, repository: JsonFilePersistence | None = None) -> None:
        self.repository = repository or JsonFilePersistence()
        self.game = Game(repository=self.repository)
        self.log_lines: list[str] = []

    def _append(self, *lines: str) -> list[str]:
        self.log_lines.extend(lines)
        return list(lines)

    def list_saves(self) -> list[str]:
        """Return available saved slot names stored in the persistence directory."""
        saves = [
            path.stem
            for path in self.repository.saves_dir.glob("*.json")
            if path.stem != "metadata"
        ]
        return sorted(saves)

    def get_character_names(self) -> list[str]:
        """Return names of characters currently in the active game."""
        return [char.name for char in self.game.config.characters]

    def start_new_game(self, roster: list[str] | None = None) -> list[str]:
        """Initialize a fresh turn-based battle session."""
        keys = roster or ["knight", "mage", "assassin"]
        config = self.game.setup_game(keys)
        self.game.start_game(config)
        order = self.game.begin_next_turn()
        return self._append(
            "=== НОВА ГРА РОЗПОЧАТА ===",
            f"Хід #{self.game.config.current_turn_number} | Порядок дій: {' -> '.join(order)}",
            *self._format_statuses(),
        )

    def next_turn(self) -> list[str]:
        """Advance to the next combat turn and compute speed-based order."""
        if not self.game.config.characters:
            return self._append("[Помилка] Спочатку почніть нову гру або завантажте сейв.")
        order = self.game.begin_next_turn()
        return self._append(
            f"--- Хід #{self.game.config.current_turn_number} ---",
            f"Порядок дій за швидкістю: {' -> '.join(order)}",
        )

    def execute_action(self, action_key: str, actor_name: str, target_name: str) -> list[str]:
        """Execute Attack, Ability, or Heal from actor onto target."""
        if not actor_name or not target_name:
            return self._append("[Помилка] Оберіть активного персонажа та ціль.")
        try:
            action_id = ActionId(action_key.lower())
            record = self.game.perform_action(action_id, actor_name, target_name, ability_index=0)
            return self._append(
                f"[Хід {record.turn_number}] {record.actor} -> {record.target} "
                f"({record.detail}): {record.value} | HP цілі: {record.target_hp_after}"
            )
        except (ValueError, KeyError, IndexError) as exc:
            return self._append(f"[Помилка дії] {exc}")

    def show_statuses(self) -> list[str]:
        """Return formatted status lines for all characters."""
        if not self.game.config.characters:
            return self._append("[Статус] Активних персонажів немає.")
        return self._append("=== СТАТУС ПЕРСОНАЖІВ ===", *self._format_statuses())

    def save_game(self, slot_name: str) -> list[str]:
        """Save current game state into the chosen slot."""
        slot = slot_name.strip() or "quicksave"
        try:
            self.game.save_state(slot)
            return self._append(f"[Сейв] Гру збережено у слот '{slot}'.")
        except ValueError as exc:
            return self._append(f"[Помилка збереження] {exc}")

    def load_save(self, slot_name: str) -> list[str]:
        """Load a specific save slot and restore battle context."""
        slot = slot_name.strip()
        if not slot:
            return self._append("[Помилка завантаження] Оберіть слот збереження зі списку.")
        try:
            self.game.load_state(slot)
            lines = [
                f"=== ЗАВАНТАЖЕНО СЕЙВ '{slot}' (Хід #{self.game.config.current_turn_number}) ===",
                *self._format_statuses(),
            ]
            history = self.game.get_history()
            if history:
                lines.append("Історія дій:")
                lines.extend(f"  {item}" for item in history[-5:])
            return self._append(*lines)
        except (FileNotFoundError, ValueError, KeyError) as exc:
            return self._append(f"[Помилка завантаження] {exc}")

    def load_last_save(self) -> list[str]:
        """Continue directly from the latest saved slot."""
        try:
            slot = self.game.load_last_save()
            lines = [
                f"=== ПРОДОВЖЕНО ОСТАННІЙ СЕЙВ '{slot}' (Хід #{self.game.config.current_turn_number}) ===",
                *self._format_statuses(),
            ]
            history = self.game.get_history()
            if history:
                lines.append("Останні події:")
                lines.extend(f"  {item}" for item in history[-5:])
            return self._append(*lines)
        except FileNotFoundError as exc:
            return self._append(f"[Помилка] {exc}")

    def _format_statuses(self) -> list[str]:
        formatted: list[str] = []
        for st in self.game.get_statuses():
            state = "живий" if st["alive"] else "переможений"
            formatted.append(
                f"  {st['name']}: HP {st['hp']}/{st['max_hp']} | "
                f"Броня {st['armor']} | Швидкість {st['speed']} ({state})"
            )
        return formatted