from genshin.models.genshin import constants

from genshin_py.painter.genshin import _character_icon_urls
from genshin_py.parser.common import get_genshin_character_name


def test_character_icon_urls_use_enka_before_ambr() -> None:
    enka_url, ambr_url = _character_icon_urls(
        10000131,
        "https://api.ambr.top/assets/UI/UI_AvatarIcon_ide_Nicole.png.png",
    )

    assert enka_url == "https://enka.network/ui/UI_AvatarIcon_Nicole.png"
    assert ambr_url == "https://api.ambr.top/assets/UI/UI_AvatarIcon_Nicole.png"


def test_genshin_character_name_uses_traditional_chinese_data() -> None:
    character_id = 10000131

    assert get_genshin_character_name(character_id, "Nicole") == constants.CHARACTER_NAMES[
        "zh-tw"
    ][character_id].name
