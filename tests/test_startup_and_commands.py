import importlib
import inspect
from pathlib import Path

import pytest

import main


def test_importing_main_does_not_start_the_bot(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_run(*args, **kwargs):
        raise AssertionError("Importing main must not connect to Discord")

    monkeypatch.setattr(main.GenshinDiscordBot, "run", fail_run)
    bot = main.create_bot()
    assert isinstance(bot, main.GenshinDiscordBot)
    assert bot.is_ready() is False


def test_every_first_party_slash_command_is_discoverable() -> None:
    commands = []
    for filepath in Path("cogs").rglob("*cog.py"):
        module = importlib.import_module(".".join(filepath.with_suffix("").parts))
        for value in vars(module).values():
            if isinstance(value, type):
                commands.extend(getattr(value, "__cog_app_commands__", ()))

    assert len(commands) == 19
    assert all(inspect.iscoroutinefunction(command.callback) for command in commands)
    assert len({command.name for command in commands}) == len(commands)
