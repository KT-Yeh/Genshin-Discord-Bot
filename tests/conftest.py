import pytest
from genshin.models.genshin import constants


@pytest.fixture
def traditional_chinese_nicole(monkeypatch: pytest.MonkeyPatch) -> constants.DBChar:
    character_id = 10000131
    nicole = constants.DBChar(character_id, "Nicole", "\u59ae\u53ef", "Pyro", 5)
    monkeypatch.setitem(constants.CHARACTER_NAMES, "zh-tw", {character_id: nicole})
    return nicole
