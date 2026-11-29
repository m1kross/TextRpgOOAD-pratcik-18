"""Entry point launching either the desktop GUI (default) or CLI (--cli)."""

from __future__ import annotations

import sys


def main() -> None:
    if "--cli" in sys.argv:
        from cli import GameCli

        GameCli().run()
    else:
        from gui.window import GameWindow

        GameWindow().run()


if __name__ == "__main__":
    main()