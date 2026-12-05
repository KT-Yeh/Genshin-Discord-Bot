from database.dataclass.spiral_abyss import CharacterData
from genshin_db.models.achievements import Achievement
from genshin_db.models.materials import Materials


def test_material_list_root_model_normalizes_empty_version() -> None:
    materials = Materials.model_validate(
        [
            {
                "name": "Test material",
                "description": "A material",
                "category": "EXCHANGE",
                "sources": [],
                "images": {"filename_icon": "test.png"},
                "version": "",
            }
        ]
    )

    assert materials.list[0].version is None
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
