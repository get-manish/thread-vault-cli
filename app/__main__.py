"""app/__main__.py — Entry point: uv run python -m app"""
from app.tui.dashboard import VaultApp


def main() -> None:
    VaultApp().run()


if __name__ == "__main__":
    main()
