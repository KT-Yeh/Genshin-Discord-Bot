from genshin_py.painter.genshin import _character_icon_urls


def test_character_icon_urls_use_enka_before_ambr() -> None:
    enka_url, ambr_url = _character_icon_urls(
        "https://api.ambr.top/assets/UI/UI_AvatarIcon_Nicole.png?version=1"
    )

    assert enka_url == "https://enka.network/ui/UI_AvatarIcon_Nicole.png"
    assert ambr_url == "https://api.ambr.top/assets/UI/UI_AvatarIcon_Nicole.png"
