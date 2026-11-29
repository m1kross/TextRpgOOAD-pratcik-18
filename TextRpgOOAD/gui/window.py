"""Main Tkinter window acting as a graphical console with save selection and combat controls."""

from __future__ import annotations

import tkinter as tk
from tkinter import scrolledtext, ttk

from gui.controller import GameGuiController


class GameWindow:
    """Native desktop window wrapping GameGuiController with event-driven controls."""

    def __init__(self, controller: GameGuiController | None = None) -> None:
        self.controller = controller or GameGuiController()

        self.root = tk.Tk()
        self.root.title("Text RPG — Графічний інтерфейс (Практична 16)")
        self.root.geometry("860x600")
        self.root.minsize(720, 500)

        self._actor_var = tk.StringVar()
        self._target_var = tk.StringVar()
        self._action_var = tk.StringVar(value="attack")
        self._save_name_var = tk.StringVar(value="slot_1")
        self._selected_save_var = tk.StringVar()

        self._build_layout()
        self._on_new_game()
        self._refresh_saves_dropdown()

    def _build_layout(self) -> None:
        # 1. Top Panel: Save & Load controls
        save_frame = ttk.LabelFrame(self.root, text="Керування збереженнями (Сейви)", padding=8)
        save_frame.pack(fill=tk.X, padx=10, pady=(10, 5))

        ttk.Label(save_frame, text="Назва слота:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        ttk.Entry(save_frame, textvariable=self._save_name_var, width=18).grid(row=0, column=1, padx=5)
        ttk.Button(save_frame, text="Зберегти сейв", command=self._on_save_game).grid(
            row=0, column=2, padx=5
        )

        ttk.Label(save_frame, text="Вибір сейву:").grid(row=0, column=3, sticky=tk.W, padx=(15, 5))
        self.saves_combo = ttk.Combobox(
            save_frame, textvariable=self._selected_save_var, state="readonly", width=18
        )
        self.saves_combo.grid(row=0, column=4, padx=5)
        ttk.Button(save_frame, text="Завантажити сейв", command=self._on_load_selected).grid(
            row=0, column=5, padx=5
        )
        ttk.Button(save_frame, text="Останній сейв", command=self._on_load_last).grid(
            row=0, column=6, padx=5
        )
        ttk.Button(save_frame, text="Оновити", command=self._refresh_saves_dropdown).grid(
            row=0, column=7, padx=(5, 0)
        )

        # 2. Middle Panel: Console-like output text area
        console_frame = ttk.LabelFrame(self.root, text="Ігрова консоль (Вивід циклу гри)", padding=8)
        console_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.console_output = scrolledtext.ScrolledText(
            console_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Consolas", 10),
            bg="#1e1e1e",
            fg="#e6e6e6",
            insertbackground="#ffffff",
        )
        self.console_output.pack(fill=tk.BOTH, expand=True)

        # 3. Bottom Panel: Game loop actions
        action_frame = ttk.LabelFrame(self.root, text="Дії основного циклу гри", padding=8)
        action_frame.pack(fill=tk.X, padx=10, pady=(5, 10))

        ttk.Label(action_frame, text="Персонаж:").grid(row=0, column=0, padx=(0, 5))
        self.actor_combo = ttk.Combobox(
            action_frame, textvariable=self._actor_var, state="readonly", width=14
        )
        self.actor_combo.grid(row=0, column=1, padx=5)

        ttk.Label(action_frame, text="Дія:").grid(row=0, column=2, padx=(10, 5))
        self.action_combo = ttk.Combobox(
            action_frame,
            textvariable=self._action_var,
            values=["attack", "ability", "heal"],
            state="readonly",
            width=10,
        )
        self.action_combo.grid(row=0, column=3, padx=5)

        ttk.Label(action_frame, text="Ціль:").grid(row=0, column=4, padx=(10, 5))
        self.target_combo = ttk.Combobox(
            action_frame, textvariable=self._target_var, state="readonly", width=14
        )
        self.target_combo.grid(row=0, column=5, padx=5)

        ttk.Button(action_frame, text="Виконати дію", command=self._on_execute_action).grid(
            row=0, column=6, padx=8
        )
        ttk.Button(action_frame, text="Наступний хід", command=self._on_next_turn).grid(
            row=0, column=7, padx=4
        )
        ttk.Button(action_frame, text="Статус", command=self._on_show_status).grid(
            row=0, column=8, padx=4
        )
        ttk.Button(action_frame, text="Нова гра", command=self._on_new_game).grid(
            row=0, column=9, padx=(8, 0)
        )

    def _write_lines(self, lines: list[str]) -> None:
        self.console_output.configure(state=tk.NORMAL)
        for line in lines:
            self.console_output.insert(tk.END, line + "\n")
        self.console_output.see(tk.END)
        self.console_output.configure(state=tk.DISABLED)

    def _refresh_character_selectors(self) -> None:
        names = self.controller.get_character_names()
        self.actor_combo["values"] = names
        self.target_combo["values"] = names
        if names:
            if self._actor_var.get() not in names:
                self._actor_var.set(names[0])
            if self._target_var.get() not in names:
                self._target_var.set(names[1] if len(names) > 1 else names[0])

    def _refresh_saves_dropdown(self) -> None:
        saves = self.controller.list_saves()
        self.saves_combo["values"] = saves
        if saves and self._selected_save_var.get() not in saves:
            self._selected_save_var.set(saves[-1])
        elif not saves:
            self._selected_save_var.set("")

    def _on_new_game(self) -> None:
        lines = self.controller.start_new_game()
        self._refresh_character_selectors()
        self._write_lines(lines)

    def _on_next_turn(self) -> None:
        self._write_lines(self.controller.next_turn())

    def _on_execute_action(self) -> None:
        lines = self.controller.execute_action(
            self._action_var.get(),
            self._actor_var.get(),
            self._target_var.get(),
        )
        self._write_lines(lines)

    def _on_show_status(self) -> None:
        self._write_lines(self.controller.show_statuses())

    def _on_save_game(self) -> None:
        slot = self._save_name_var.get()
        lines = self.controller.save_game(slot)
        self._refresh_saves_dropdown()
        if slot.strip():
            self._selected_save_var.set(slot.strip().lower())
        self._write_lines(lines)

    def _on_load_selected(self) -> None:
        lines = self.controller.load_save(self._selected_save_var.get())
        self._refresh_character_selectors()
        self._write_lines(lines)

    def _on_load_last(self) -> None:
        lines = self.controller.load_last_save()
        self._refresh_character_selectors()
        self._write_lines(lines)

    def run(self) -> None:
        """Start the Tkinter event loop."""
        self.root.mainloop()