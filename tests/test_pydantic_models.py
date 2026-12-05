import genshin

from database.dataclass.spiral_abyss import CharacterData
from database.models import GenshinSpiralAbyss
from genshin_db.models.achievements import Achievement
from genshin_db.models.characters import AscendItem
from genshin_db.models.artifacts import Images as ArtifactImages
from genshin_db.models.materials import Materials
from genshin_db.models.enums import CostElement
from genshin_db.models.tcg_cards import ActionCard, CharacterCard, DiceCost
from genshin_db.models.talents import Talent
from genshin_db.models.weapons import Weapon
from database.dataclass.spiral_abyss import normalize_abyss_datetime_strings


def test_material_list_root_model_normalizes_empty_version() -> None:
    materials = Materials.model_validate(
        [
            {
                "name": "Test material",
                "description": "A material",
                "category": "EXCHANGE",
                "sources": [],
                "images": {},
                "version": "",
            }
        ]
    )

    assert materials.list[0].version is None
    assert materials.list[0].images.icon is None
    assert materials.find("Test material") is materials.list[0]


def test_achievement_validator_combines_stages() -> None:
    achievement = Achievement.model_validate(
        {
            "id": [1, 2],
            "name": "Test",
            "achievementGroupName": "Test group",
            "sortOrder": 1,
            "stages": 2,
            "stage1": {"title": "First", "progress": 1, "description": "1", "reward": {"name": "A", "count": 1}},
            "stage2": {"title": "Second", "progress": 2, "description": "{param0}", "reward": {"name": "B", "count": 2}},
            "stage3": None,
            "isHidden": False,
            "version": "1.0",
        }
    )

    assert [stage.title for stage in achievement.stage_details] == ["First", "Second"]
    assert achievement.stage_details[1].description == "2"


def test_spiral_character_model_accepts_mapped_attributes() -> None:
    data = CharacterData.model_validate(
        {
            "id": 10000005,
            "level": 80,
            "friendship": 10,
            "constellation": 2,
            "weapon": {"id": 11501, "level": 90, "refinement": 1},
            "artifacts": None,
        }
    )

    assert data.weapon.id == 11501


def test_tcg_card_story_fields_are_optional() -> None:
    images = {
        "filename_cardface": "normal.png",
        "filename_cardface_golden": "golden.png",
        "filename_cardface_HD": "image.png",
    }
    character = CharacterCard.model_validate(
        {
            "id": 3001,
            "name": "Test character",
            "hp": 10,
            "tagstext": [],
            "skills": [
                {
                    "id": 3101,
                    "name": "Test skill",
                    "description": "Test effect",
                    "type": "E",
                    "playcost": [{"count": 1, "costtype": "GCG_COST_SKIRK_SPECIAL_ENERGY"}],
                }
            ],
            "images": images,
            "version": "",
        }
    )
    action = ActionCard.model_validate(
        {
            "id": 5001,
            "name": "Test action",
            "cardtypetext": "支援牌",
            "tagstext": [],
            "description": "Test effect",
            "playcost": [],
            "images": images,
            "version": "",
        }
    )

    assert character.story_title is None
    assert character.story_text is None
    assert character.source is None
    assert character.max_energy is None
    assert action.story_title is None
    assert action.story_text is None
    assert action.source is None
    assert character.talents[0].costs[0].element is CostElement.SKIRK_SPECIAL_ENERGY
    assert DiceCost.model_validate(
        {"count": 1, "costtype": "GCG_COST_SPECIAL_ENERGY"}
    ).element is CostElement.SPECIAL_ENERGY


def test_character_ascension_count_is_optional() -> None:
    item = AscendItem.model_validate({"id": 202, "name": "Test material"})

    assert item.count is None


def test_empty_optional_talent_entries_are_treated_as_missing() -> None:
    combat = {
        "name": "Test combat",
        "description": "Test description",
        "attributes": {"labels": [], "parameters": {}},
    }
    costs = {f"lvl{level}": [] for level in range(2, 11)}
    talent = Talent.model_validate(
        {
            "name": "Test character",
            "combat1": combat,
            "combat2": combat,
            "combat3": combat,
            "combatsp": {},
            "passive1": {"name": "Passive 1", "description": ""},
            "passive2": {"name": "Passive 2", "description": ""},
            "passive3": {},
            "costs": costs,
            "version": "",
        }
    )

    assert talent.combatsp is None
    assert talent.passive3 is None


def test_artifact_images_allow_missing_non_circlet_images() -> None:
    images = ArtifactImages.model_validate({"filename_circlet": "circlet.png"})

    assert images.filename_flower is None
    assert images.filename_plume is None
    assert images.filename_sands is None
    assert images.filename_goblet is None


def test_weapon_base_attack_accepts_fractional_values() -> None:
    weapon = Weapon.model_validate(
        {
            "name": "Test weapon",
            "description": "Test description",
            "weaponText": "弓",
            "rarity": 4,
            "story": "Test story",
            "baseAtkValue": 47.537,
            "costs": {f"ascend{level}": [] for level in range(1, 7)},
            "images": {
                "filename_icon": "icon.png",
                "filename_gacha": "gacha.png",
                "filename_awakenIcon": "awaken.png",
            },
            "version": "",
        }
    )

    assert weapon.base_atk == 47.537


def test_spiral_abyss_accepts_iso_8601_timestamps() -> None:
    timestamp = "2026-11-30T13:45:31+08:00"
    data = normalize_abyss_datetime_strings(
        {
            "is_unlock": True,
            "schedule_id": 1,
            "start_time": "2026-11-16T04:00:00+08:00",
            "end_time": "2026-12-16T03:59:59+08:00",
            "total_battle_times": 1,
            "total_win_times": 1,
            "max_floor": "12-3",
            "total_star": 9,
            "floors": [
                {
                    "index": 9,
                    "is_unlock": True,
                    "star": 3,
                    "max_star": 9,
                    "levels": [
                        {
                            "index": 1,
                            "star": 3,
                            "max_star": 3,
                            "battles": [{"index": 1, "timestamp": timestamp, "avatars": []}],
                        }
                    ],
                }
            ],
        }
    )

    abyss = genshin.models.SpiralAbyss.model_validate(data)
    persisted = GenshinSpiralAbyss(1, abyss.season, abyss)
    restored = persisted.abyss

    assert restored.start_time.isoformat() == "2026-11-16T04:00:00+08:00"
    assert restored.end_time.isoformat() == "2026-12-16T03:59:59+08:00"
    assert (
        restored.floors[0].chambers[0].battles[0].timestamp.isoformat()
        == "2026-11-30T13:45:31+08:00"
    )
