"""Headless unit tests verifying GUI controller commands, save listing, and state restoration."""

from pathlib import Path
import tempfile
import unittest

from data.storage import JsonFilePersistence
from gui.controller import GameGuiController


class TestGameGuiController(unittest.TestCase):
    """Test suite for Practical 16 GUI presentation controller."""

    def test_new_game_action_save_list_and_load_selected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = JsonFilePersistence(base_dir=Path(tmp_dir))
            controller = GameGuiController(repository=repo)

            start_out = controller.start_new_game(["knight", "mage"])
            self.assertTrue(any("НОВА ГРА" in line for line in start_out))
            self.assertEqual(controller.get_character_names(), ["Knight", "Mage"])

            action_out = controller.execute_action("ability", "Mage", "Knight")
            self.assertTrue(any("Mage -> Knight" in line for line in action_out))
            hp_after_hit = controller.game.get_character("Knight").current_hp

            controller.save_game("battle_slot")
            self.assertIn("battle_slot", controller.list_saves())

            # Mutate game state further, then load saved slot
            controller.execute_action("attack", "Mage", "Knight")
            self.assertLess(controller.game.get_character("Knight").current_hp, hp_after_hit)

            load_out = controller.load_save("battle_slot")
            self.assertTrue(any("ЗАВАНТАЖЕНО СЕЙВ 'battle_slot'" in line for line in load_out))
            self.assertEqual(controller.game.get_character("Knight").current_hp, hp_after_hit)

    def test_load_last_save_and_missing_save_handling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo = JsonFilePersistence(base_dir=Path(tmp_dir))
            controller = GameGuiController(repository=repo)

            err_out = controller.load_last_save()
            self.assertTrue(any("Помилка" in line for line in err_out))

            controller.start_new_game(["knight", "assassin"])
            controller.next_turn()
            controller.save_game("latest_slot")

            fresh_controller = GameGuiController(repository=JsonFilePersistence(base_dir=Path(tmp_dir)))
            resumed_out = fresh_controller.load_last_save()
            self.assertTrue(any("latest_slot" in line for line in resumed_out))
            self.assertEqual(fresh_controller.game.config.current_turn_number, 2)


if __name__ == "__main__":
    unittest.main()