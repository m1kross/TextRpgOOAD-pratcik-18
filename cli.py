"""Command-line interface (CLI) presentation layer for TextRpgOOAD."""

from __future__ import annotations

from core.game import Game
from core.models import Ability, CharacterProfile, DamageType
from core.turn import ActionId
from data.storage import JsonFilePersistence


class GameCli:
    """Interactive console interface for character selection, combat loop, and saves."""

    def __init__(self, repository: JsonFilePersistence | None = None) -> None:
        self.repository = repository or JsonFilePersistence()
        self.game = Game(repository=self.repository)

    def _print_statuses(self) -> None:
        print("\n=== СТАТУС ПЕРСОНАЖІВ ===")
        for st in self.game.get_statuses():
            state = "живий" if st["alive"] else "переможений"
            abilities = ", ".join(st["abilities"]) if st["abilities"] else "немає"
            print(
                f"  {st['name']}: HP {st['hp']}/{st['max_hp']} | "
                f"Броня {st['armor']} | Швидкість {st['speed']} | "
                f"Здібності: {abilities} ({state})"
            )

    def _create_custom_character(self) -> None:
        print("\n--- Створення нового персонажа ---")
        key = input("Ключ (латиницею, напр. paladin): ").strip()
        name = input("Ім'я персонажа (напр. Paladin): ").strip()
        if not key or not name:
            print("[Помилка] Ключ та ім'я не можуть бути порожніми.")
            return
        try:
            max_hp = float(input("Макс. здоров'я (напр. 110): ") or 110)
            damage = float(input("Базова шкода (напр. 22): ") or 22)
            armor = float(input("Броня (напр. 6): ") or 6)
            speed = int(input("Швидкість (100/150/200): ") or 100)
            ab_name = input("Назва здібності (напр. Holy Strike): ").strip() or "Power Strike"
            ab_type_raw = input("Тип здібності (physical/magic): ").strip().lower()
            ab_type = DamageType.MAGIC if ab_type_raw == "magic" else DamageType.PHYSICAL
            ab_power = float(input("Сила здібності (напр. 26): ") or 26)

            profile = CharacterProfile(
                name=name,
                max_health=max_hp,
                damage=damage,
                armor=armor,
                speed=speed,
                abilities=[Ability(ab_name, damage_type=ab_type, base_power=ab_power)],
            )
            self.game.save_custom_character(key, profile)
            print(f"[OK] Персонажа '{name}' збережено під ключем '{key}'.")
        except ValueError as exc:
            print(f"[Помилка введення] {exc}")

    def _start_new_game(self) -> None:
        available = self.repository.list_character_keys()
        print(f"\nДоступні персонажі: {', '.join(available)}")
        raw = input("Введіть ключі через кому (Enter — knight,mage,assassin): ").strip()
        keys = [k.strip() for k in raw.split(",") if k.strip()] if raw else ["knight", "mage", "assassin"]
        try:
            config = self.game.setup_game(keys)
            self.game.start_game(config)
            order = self.game.begin_next_turn()
            print(f"\n=== НОВА ГРА | Хід #{self.game.config.current_turn_number} ===")
            print("Порядок дій за швидкістю:", " -> ".join(order))
            self._print_statuses()
        except (KeyError, ValueError) as exc:
            print(f"[Помилка старту] {exc}")

    def _battle_loop(self) -> None:
        print("\nКоманди бою: act | next | status | history | addchar | save | load | back")
        while True:
            cmd = input("\n[Бій] > ").strip().lower()
            if cmd == "back":
                break
            elif cmd == "status":
                self._print_statuses()
            elif cmd == "history":
                history = self.game.get_history()
                print("\n=== ІСТОРІЯ КРОКІВ ===")
                print("\n".join(history) if history else "Історія порожня.")
            elif cmd == "next":
                order = self.game.begin_next_turn()
                print(f"--- Хід #{self.game.config.current_turn_number} ---")
                print("Порядок дій:", " -> ".join(order))
            elif cmd == "act":
                names = [c.name for c in self.game.config.characters]
                print("Учасники:", ", ".join(names))
                actor = input("Хто діє: ").strip()
                action_raw = input("Дія (attack/ability/heal): ").strip().lower()
                target = input("Ціль: ").strip()
                try:
                    rec = self.game.perform_action(ActionId(action_raw), actor, target)
                    print(
                        f"[Хід {rec.turn_number}] {rec.actor} -> {rec.target} "
                        f"({rec.detail}): {rec.value} | HP цілі: {rec.target_hp_after}"
                    )
                except (ValueError, KeyError, IndexError) as exc:
                    print(f"[Помилка дії] {exc}")
            elif cmd == "addchar":
                print("Доступні ключі:", ", ".join(self.repository.list_character_keys()))
                key = input("Ключ персонажа для завантаження в бій: ").strip()
                try:
                    char = self.game.load_character_by_key(key)
                    print(f"[OK] Персонаж '{char.name}' доданий у поточну гру.")
                except (KeyError, ValueError) as exc:
                    print(f"[Помилка] {exc}")
            elif cmd == "save":
                slot = input("Назва слота (Enter — autosave): ").strip() or "autosave"
                try:
                    self.game.save_state(slot)
                    print(f"[OK] Гру збережено у слот '{slot}'.")
                except ValueError as exc:
                    print(f"[Помилка збереження] {exc}")
            elif cmd == "load":
                slot = input("Назва слота для завантаження: ").strip()
                try:
                    self.game.load_state(slot)
                    print(f"[OK] Завантажено слот '{slot}' (Хід #{self.game.config.current_turn_number}).")
                    self._print_statuses()
                except (FileNotFoundError, ValueError) as exc:
                    print(f"[Помилка завантаження] {exc}")
            else:
                print("Невідома команда. Доступні: act, next, status, history, addchar, save, load, back")

    def run(self) -> None:
        print("=== TextRpgOOAD (CLI) ===")
        while True:
            print(
                "\n1. Почати нову гру"
                "\n2. Продовжити останній сейв"
                "\n3. Завантажити конкретний сейв"
                "\n4. Створити кастомного персонажа"
                "\n5. Список доступних персонажів"
                "\n0. Вихід"
            )
            choice = input("Оберіть пункт: ").strip()
            if choice == "1":
                self._start_new_game()
                if self.game.config.characters:
                    self._battle_loop()
            elif choice == "2":
                try:
                    slot = self.game.load_last_save()
                    print(f"[OK] Продовжено останній сейв '{slot}' (Хід #{self.game.config.current_turn_number}).")
                    self._print_statuses()
                    self._battle_loop()
                except FileNotFoundError as exc:
                    print(f"[Помилка] {exc}")
            elif choice == "3":
                slot = input("Назва слота: ").strip()
                try:
                    self.game.load_state(slot)
                    print(f"[OK] Завантажено сейв '{slot}'.")
                    self._print_statuses()
                    self._battle_loop()
                except (FileNotFoundError, ValueError) as exc:
                    print(f"[Помилка] {exc}")
            elif choice == "4":
                self._create_custom_character()
            elif choice == "5":
                print("Доступні персонажі:", ", ".join(self.repository.list_character_keys()))
            elif choice == "0":
                print("Завершення роботи.")
                break
            else:
                print("Некоректний вибір.")