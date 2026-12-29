from unittest.mock import patch

import enka

from enka_network import Showcase
from enka_network.enka_card.enka_card.generator import _legacy_stat


async def test_parse_raw_showcase_with_character_missing_from_assets() -> None:
    raw = {
        "uid": "123456789",
        "ttl": 60,
        "playerInfo": {
            "nickname": "Tester",
            "level": 60,
            "signature": "",
            "worldLevel": 8,
            "nameCardId": 1,
            "profilePicture": {"id": 10000149},
            "showAvatarInfoList": [{"avatarId": 10000149, "level": 90}],
        },
        "avatarInfoList": [
            {
                "avatarId": 10000149,
                "propMap": {"4001": {"val": 90}, "1002": {"val": 6}},
                "equipList": [
                    {
                        "weapon": {"level": 90, "promoteLevel": 6, "affixMap": {"1": 1}},
                        "flat": {
                            "itemId": 11501,
                            "nameTextMapHash": 1,
                            "weaponStats": [],
                            "rankLevel": 5,
                            "icon": "UI_EquipIcon_Sword_Aquila",
                            "itemType": "ITEM_WEAPON",
                        },
                    }
                ],
                "fightPropMap": {},
                "talentIdList": [],
                "skillLevelMap": {},
                "skillDepotId": 149,
                "fetterInfo": {"expLevel": 10},
            }
        ],
    }

    client = enka.GenshinClient(enka.gi.Language.TRADITIONAL_CHINESE)
    with patch.object(client, "_post_process_showcase"):
        parsed = client.parse_showcase(raw)

    assert parsed.characters[0].id == 10000149
    assert parsed.characters[0].rarity == 0
    showcase = Showcase.__new__(Showcase)
    showcase.data = parsed
    showcase.uid = 123456789
    showcase.url = "https://enka.network/u/123456789/"
    showcase.image_buffers = [None]
    embed = showcase.get_default_embed(0)
    assert "10000149" in (embed.title or "")
    assert showcase._get_character_at(0) is parsed.characters[0]
    assert await showcase.get_image(0) is None


def test_showcase_character_missing_from_raw_details_has_embed_fallback() -> None:
    raw = {
        "uid": "123456789",
        "ttl": 60,
        "playerInfo": {
            "nickname": "Tester",
            "level": 60,
            "nameCardId": 1,
            "profilePicture": {"id": 1},
            "showAvatarInfoList": [{"avatarId": 10000149, "level": 90}],
        },
        "avatarInfoList": [],
    }
    client = enka.GenshinClient(enka.gi.Language.TRADITIONAL_CHINESE)
    with patch.object(client, "_post_process_showcase"):
        parsed = client.parse_showcase(raw)

    showcase = Showcase.__new__(Showcase)
    showcase.data = parsed
    showcase.uid = 123456789
    showcase.url = "https://enka.network/u/123456789/"
    assert showcase.get_default_embed(0).title == "角色資料缺失 (10000149)"
    assert showcase._get_character_at(0) is None


def test_card_stat_adapter_scales_fightprop_percentages_only() -> None:
    fightprop = enka.gi.FightProp(
        type=enka.gi.FightPropType.FIGHT_PROP_CRITICAL,
        value=0.213,
    )
    artifact_stat = enka.gi.Stat(type=enka.gi.StatType.FIGHT_PROP_CRITICAL, value=21.3)

    assert _legacy_stat(fightprop).to_percentage_symbol() == "21.3%"
    assert _legacy_stat(artifact_stat).to_percentage_symbol() == "21.3%"
