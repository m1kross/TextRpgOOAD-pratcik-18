"""JSON serialization and deserialization for game state and character models."""

from __future__ import annotations

import json
from typing import Any

from core.character import Character
from core.config import GameConfig
from core.models import Ability, CharacterProfile, DamageType, Item, StatusEffect


class GameJsonSerializer:
    """Converts core domain objects to JSON strings and reconstructs them back."""

    @staticmethod
    def item_to_dict(item: Item) -> dict[str, Any]:
        return {
            "name": item.name,
            "bonus_flat": item.bonus_flat,
            "bonus_prof": item.bonus_prof,
            "bonus_armor": item.bonus_armor,
            "bonus_speed": item.bonus_speed,
        }

    @staticmethod
    def item_from_dict(raw: dict[str, Any]) -> Item:
        return Item(
            name=str(raw["name"]),
            bonus_flat=float(raw.get("bonus_flat", 0.0)),
            bonus_prof=float(raw.get("bonus_prof", 0.0)),
            bonus_armor=float(raw.get("bonus_armor", 0.0)),
            bonus_speed=int(raw.get("bonus_speed", 0)),
        )

    @staticmethod
    def ability_to_dict(ability: Ability) -> dict[str, Any]:
        return {
            "name": ability.name,
            "damage_type": ability.damage_type.value,
            "base_power": ability.base_power,
            "res_pen": ability.res_pen,
            "bonus_flat": ability.bonus_flat,
            "bonus_prof": ability.bonus_prof,
            "is_heal": ability.is_heal,
        }

    @staticmethod
    def ability_from_dict(raw: dict[str, Any]) -> Ability:
        return Ability(
            name=str(raw["name"]),
            damage_type=DamageType(raw.get("damage_type", DamageType.MAGIC.value)),
            base_power=float(raw.get("base_power", 15.0)),
            res_pen=float(raw.get("res_pen", 0.0)),
            bonus_flat=float(raw.get("bonus_flat", 0.0)),
            bonus_prof=float(raw.get("bonus_prof", 0.0)),
            is_heal=bool(raw.get("is_heal", False)),
        )

    @staticmethod
    def effect_to_dict(effect: StatusEffect) -> dict[str, Any]:
        return {
            "name": effect.name,
            "bonus_flat": effect.bonus_flat,
            "bonus_prof": effect.bonus_prof,
            "debuff_value": effect.debuff_value,
        }

    @staticmethod
    def effect_from_dict(raw: dict[str, Any]) -> StatusEffect:
        return StatusEffect(
            name=str(raw["name"]),
            bonus_flat=float(raw.get("bonus_flat", 0.0)),
            bonus_prof=float(raw.get("bonus_prof", 0.0)),
            debuff_value=float(raw.get("debuff_value", 0.0)),
        )

    @classmethod
    def profile_to_dict(cls, profile: CharacterProfile) -> dict[str, Any]:
        return {
            "name": profile.name,
            "max_health": profile.max_health,
            "damage": profile.damage,
            "armor": profile.armor,
            "phys_resist": profile.phys_resist,
            "magic_resist": profile.magic_resist,
            "speed": profile.speed,
            "items": [cls.item_to_dict(i) for i in profile.items],
            "abilities": [cls.ability_to_dict(a) for a in profile.abilities],
            "effects": [cls.effect_to_dict(e) for e in profile.effects],
        }

    @classmethod
    def profile_from_dict(cls, raw: dict[str, Any]) -> CharacterProfile:
        return CharacterProfile(
            name=str(raw["name"]),
            max_health=float(raw.get("max_health", 100.0)),
            damage=float(raw.get("damage", 20.0)),
            armor=float(raw.get("armor", 5.0)),
            phys_resist=float(raw.get("phys_resist", 0.1)),
            magic_resist=float(raw.get("magic_resist", 0.15)),
            speed=int(raw.get("speed", 100)),
            items=[cls.item_from_dict(i) for i in raw.get("items", [])],
            abilities=[cls.ability_from_dict(a) for a in raw.get("abilities", [])],
            effects=[cls.effect_from_dict(e) for e in raw.get("effects", [])],
        )

    @classmethod
    def serialize_profile(cls, profile: CharacterProfile) -> str:
        return json.dumps(cls.profile_to_dict(profile), ensure_ascii=False, indent=2)

    @classmethod
    def deserialize_profile(cls, raw_json: str) -> CharacterProfile:
        return cls.profile_from_dict(json.loads(raw_json))

    @classmethod
    def serialize_config(cls, config: GameConfig) -> str:
        payload = {
            "current_turn_number": config.current_turn_number,
            "history_log": list(config.history_log),
            "characters": [
                {
                    "current_hp": char.current_hp,
                    "profile": cls.profile_to_dict(char.profile),
                }
                for char in config.characters
            ],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    @classmethod
    def deserialize_config(cls, raw_json: str) -> GameConfig:
        raw = json.loads(raw_json)
        characters = [
            Character(
                profile=cls.profile_from_dict(item["profile"]),
                current_hp=float(item["current_hp"]),
            )
            for item in raw.get("characters", [])
        ]
        return GameConfig(
            characters=characters,
            current_turn_number=int(raw.get("current_turn_number", 0)),
            history_log=[str(entry) for entry in raw.get("history_log", [])],
        )