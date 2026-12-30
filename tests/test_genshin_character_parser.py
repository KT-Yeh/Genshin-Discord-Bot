from types import SimpleNamespace

from genshin_py.parser.genshin import parse_genshin_character


def test_parse_character_without_optional_chronicle_equipment_details(
    traditional_chinese_nicole,
) -> None:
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

    assert embed.fields[0].name == f"★5 {traditional_chinese_nicole.name}"
    assert len(embed.fields) == 2
