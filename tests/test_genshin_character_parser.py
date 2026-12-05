from types import SimpleNamespace

from genshin.models.genshin import constants

from genshin_py.parser.genshin import parse_genshin_character


def test_parse_character_without_optional_chronicle_equipment_details() -> None:
    character = SimpleNamespace(
        id=10000131,
        rarity=5,
        element="Pyro",
        icon="https://example.com/nicole.png",
        name="Nicole",
        constellation=0,
        level=90,
        friendship=10,
        weapon=SimpleNamespace(
            rarity=5,
            refinement=1,
            level=90,
            name="Test Weapon",
        ),
    )

    embed = parse_genshin_character(character)

    assert embed.fields[0].name == f"★5 {constants.CHARACTER_NAMES['zh-tw'][10000131].name}"
    assert len(embed.fields) == 2
