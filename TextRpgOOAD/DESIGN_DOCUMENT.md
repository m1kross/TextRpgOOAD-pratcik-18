# Дизайн-документ проєкту: TextRpgOOAD (Текстова RPG-гра)

## 1. Огляд проєкту та мета
**TextRpgOOAD** — настільна покрокова текстова RPG-гра, розроблена мовою Python 3 із дотриманням принципів об’єктно-орієнтованого програмування (SOLID, інкапсуляція, поліморфізм, розділення відповідальності).

**Основні цілі проєкту:**
- реалізувати детерміновану покрокову бойову систему з фізичною/магічною шкодою, лікуванням, спорядженням, ефектами та чергою ходів за швидкістю;
- забезпечити незалежну тришарову архітектуру, де бізнес-логіка не залежить від інтерфейсу користувача та способу зберігання файлів;
- надати два інтерфейси взаємодії: командний (`CLI`) та графічний (`GUI` на базі `tkinter`);
- реалізувати надійне збереження ігрових сесій, продовження з останнього сейву та створення користувацьких персонажів;
- упакувати проєкт у готовий до запуску виконуваний файл (`TextRpgOOAD.exe`).

**Поза межами проєкту (Non-Goals):**
- мережевий мультиплеєр та серверна база даних;
- 2D/3D-анімація або сторонні ігрові рушії.

---

## 2. Архітектура системи та патерни проєктування

Проєкт поділено на три ізольовані шари з чіткими межами відповідальності:

```text
TextRpgOOAD/
├── core/                  # Шар бізнес-логіки (CORE)
│   ├── models.py          # Моделі даних: CharacterProfile, Item, Ability, StatusEffect, DamageType
│   ├── combat.py          # Патерн Strategy: формули фізичної та магічної шкоди
│   ├── character.py       # Бойова сутність Character (атака, лікування, здібності, статус)
│   ├── turn.py            # Покрокова логіка Turn, черга за швидкістю, TurnActionRecord
│   ├── config.py          # GameConfig та інтерфейс IPersistenceRepository (DIP)
│   └── game.py            # Фасад Game — єдина точка керування ігровим процесом
├── data/                  # Шар постійності даних (DATA)
│   ├── serializer.py      # GameJsonSerializer (серіалізація/десеріалізація у JSON)
│   └── storage.py         # JsonFilePersistence (реалізація IPersistenceRepository)
├── gui/                   # Шар представлення — графічний інтерфейс (GUI)
│   ├── controller.py      # GameGuiController (ізольована логіка представлення для тестів)
│   └── window.py          # GameWindow (вікно Tkinter/ttk)
├── tests/                 # Юніт-тести
│   └── test_gui_controller.py
├── cli.py                 # Шар представлення — командний інтерфейс (CLI)
└── main.py                # Точка входу (GUI за замовчуванням або --cli)
```

**Використані патерни ООП:**
- **Strategy (`core/combat.py`):** інтерфейс `IDamageStrategy` та реалізації `PhysicalDamageStrategy` і `MagicDamageStrategy` дозволяють додавати нові типи шкоди без зміни класу `Character`.
- **Facade (`core/game.py`):** клас `Game` інкапсулює взаємодію між `Turn`, `Character`, `GameConfig` та репозиторієм збережень, надаючи простий API для CLI та GUI.
- **Repository + Dependency Inversion Principle (`core/config.py`, `data/storage.py`):** ядро залежить від абстракції `IPersistenceRepository`, а не від конкретної файлової системи чи JSON.
- **MVC / Controller separation (`gui/controller.py`, `gui/window.py`):** логіка обробки подій винесена в `GameGuiController`, що дає змогу тестувати сценарії GUI без запуску графічного вікна.

---

## 3. Бізнес-логіка: математика бою та ігрові механіки

### 3.1. Атрибути персонажа (`CharacterProfile` та `Character`)
Кожен персонаж має базові характеристики (`max_health`, `damage`, `armor`, `phys_resist`, `magic_resist`, `speed`), а також списки предметів (`Item`), активних здібностей (`Ability`) та тимчасових ефектів (`StatusEffect`).

Ефективні бойові показники обчислюються динамічно:
- **Загальна швидкість:** `speed_total = profile.speed + sum(item.bonus_speed)`
- **Загальна броня:** `armor_total = profile.armor + sum(item.bonus_armor)`
- **Статус життя:** `is_alive = current_hp > 0` (переможені персонажі не можуть діяти та не отримують лікування).

### 3.2. Формули розрахунку шкоди (`core/combat.py`)
1. **Фізична шкода (`PhysicalDamageStrategy`):**
   Спочатку застосовується плоске зменшення бронею, потім відсотковий фізичний опір цілі:
   ```text
   after_armor = max(0, dmg_flat - target_armor)
   dmg_phys    = round(after_armor * max(0, 1 - target_phys_res), 2)
   ```
   Для базової атаки `dmg_flat = profile.damage + sum(item.bonus_flat) + sum(effect.bonus_flat)`.
   Для фізичної здібності `dmg_flat = ability.base_power + ability.bonus_flat`.

2. **Магічна шкода (`MagicDamageStrategy`):**
   Враховує магічний опір цілі, пробиття опору (`res_pen`), плоскі бонуси та множник майстерності (`bonus_prof`) з урахуванням дебафів:
   ```text
   bonus_flat      = sum(item.bonus_flat) + ability.bonus_flat + sum(effect.bonus_flat)
   bonus_prof      = 1.0 + sum(item.bonus_prof) + ability.bonus_prof + sum(effect.bonus_prof)
   res_multiplier  = max(0, 1 - target_magic_res + ability.res_pen)
   prof_multiplier = max(0, bonus_prof - sum(effect.debuff_value))
   dmg_magic       = round(max(0, (ability.base_power * res_multiplier + bonus_flat) * prof_multiplier), 2)
   ```

3. **Лікування (`Character.heal`):**
   Відновлює здоров’я живої цілі, але не перевищує `max_health` (стандартне лікування — `15.0`, лікувальна здібність — `ability.base_power`):
   ```text
   new_hp = round(min(target.max_health, target.current_hp + max(0, amount)), 2)
   ```

### 3.3. Покроковий цикл, черга швидкості та історія (`core/turn.py`)
На початку кожного ходу (`Turn.begin_turn`) формується черга дій живих учасників:
- кількість дій персонажа за хід: `action_count = max(1, speed_total // 100)`;
- для кожної дії `step` (`0 .. action_count - 1`) обчислюється пріоритет: `priority = speed_total - step * 100`;
- слоти сортуються за спаданням `(priority, speed_total, -roster_index)`.

**Приклад:** при швидкості `Assassin = 200`, `Mage = 150`, `Knight = 100` черга ходу має вигляд:
`Assassin (200) -> Mage (150) -> Assassin (100) -> Knight (100)`.

Кожна виконана дія фіксується в `TurnActionRecord` та додається до `GameConfig.history_log` у форматі:
`Turn <N>: <Actor> -> <Target> [<Detail>] value=<Value> (target HP=<HP>)`.

---

## 4. Постійність даних (`data/`)

Шар постійності реалізовано класом `JsonFilePersistence` із використанням `GameJsonSerializer`.

**Директорія зберігання:**
- Windows: `%LOCALAPPDATA%\TextRpgOOAD\`
- Linux / macOS: `~/.textrpgooad/`

**Структура файлів:**
- `saves/<slot_name>.json` — серіалізований `GameConfig` (`current_turn_number`, `history_log`, список персонажів із поточним `current_hp` та повним `profile`);
- `saves/metadata.json` — вказівник на останній збережений слот (`{"last_save": "<slot_name>"}`), що забезпечує функцію **продовження з останнього сейву** (`load_last_save`);
- `characters/<key>.json` — збережені користувацькі профілі (`CharacterProfile`).

Усі імена слотів і ключів проходять очищення (`_sanitize_name`) для захисту від некоректних шляхів у файловій системі. Окрім користувацьких файлів, система містить вбудований стартовий каталог (`knight`, `mage`, `assassin`).

---

## 5. Інтерфейси користувача (CLI та GUI)

### 5.1. Командний інтерфейс (`cli.py`)
Запускається командою `python main.py --cli`. Забезпечує:
- вибір складу персонажів із каталогу (вбудованих та створених користувачем);
- інтерактивне створення та збереження нового кастомного персонажа;
- покроковий цикл бою (`act`, `next`, `status`, `history`, `addchar`);
- збереження, завантаження вибраного слота та продовження останнього сейву.

### 5.2. Графічний інтерфейс (`gui/window.py`, `gui/controller.py`)
Запускається за замовчуванням (`python main.py` або `TextRpgOOAD.exe`). Побудований на нативній бібліотеці `tkinter` (`ttk`) за подієво-орієнтованою моделлю (Event-driven) і складається з трьох блоків:
1. **Панель керування сейвами:** поле назви слота (`Entry`), кнопка збереження, випадаючий список доступних сейвів (`Combobox`), кнопки «Завантажити сейв», «Останній сейв» та «Оновити».
2. **Ігрова консоль (`ScrolledText`):** аналог консольного виводу для відображення порядку ходів, статусів, результатів дій та історії при завантаженні сейву.
3. **Панель ігрового циклу:** вибір активного персонажа (`Actor`), типу дії (`attack`, `ability`, `heal`), цілі (`Target`) та кнопки «Виконати дію», «Наступний хід», «Статус», «Нова гра».

---

## 6. Тестування та перевірка якості

Автоматизовані тести розміщено в `tests/test_gui_controller.py` (стандартний фреймворк `unittest`). Тести виконуються в ізольованій тимчасовій директорії (`tempfile.TemporaryDirectory`) без запуску вікна Tkinter і перевіряють:
- ініціалізацію нової гри та коректний склад учасників;
- виконання бойових дій і зміну HP цілі;
- збереження у слот, оновлення списку сейвів та точне відновлення стану;
- продовження з останнього сейву та коректну обробку помилок за відсутності збережень.

Запуск тестів:
```bash
python -m unittest discover -s tests
```

---

## 7. Розгортання та збірка додатка

Для доставки користувачу використано метод **прямої передачі скомпільованого виконуваного файлу** у Release-конфігурації через **GitHub Releases**.

- **Інструмент збірки:** `PyInstaller` (потрібен лише на етапі збірки).
- **Команда збірки:**
  ```bash
  pip install pyinstaller
  pyinstaller --onefile --windowed --clean --name TextRpgOOAD main.py
  ```
- **Результат:** самодостатній файл `dist/TextRpgOOAD.exe` для Windows, що не вимагає встановлення Python або сторонніх бібліотек.
- **Збереження після розгортання:** запис у `%LOCALAPPDATA%\TextRpgOOAD` гарантує збереження прогресу незалежно від розташування `.exe`.