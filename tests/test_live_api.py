import datetime
from collections.abc import Sequence
from unittest.mock import AsyncMock, MagicMock

import pytest

import genshin_db
import genshin_py
from cogs.abyss.ui_genshin import AbyssFloorDropdown, SpiralAbyssUI
from utility import config


pytestmark = [pytest.mark.live, pytest.mark.asyncio]


async def _query(name: str, request):
    try:
        result = await request
    except Exception as error:
        pytest.fail(f"Live API query '{name}' failed ({type(error).__name__}).", pytrace=False)
    assert result is not None, f"Live API query '{name}' returned no result."
    return result


async def _run_live_abyss_ui(user_id: int) -> None:
    user = MagicMock(id=user_id, display_name="API integration test")
    user.display_avatar.url = "https://example.invalid/avatar.png"
    interaction = MagicMock()
    interaction.response.defer = AsyncMock()
    interaction.edit_original_response = AsyncMock()

    await SpiralAbyssUI.abyss(interaction, user, "THIS_SEASON")

    interaction.response.defer.assert_awaited_once()
    interaction.edit_original_response.assert_awaited_once()
    embed = interaction.edit_original_response.await_args.kwargs["embed"]
    assert embed.title == "API integration test 的深境螺旋戰績"

    view = interaction.edit_original_response.await_args.kwargs["view"]
    floor_dropdown = next(item for item in view.children if isinstance(item, AbyssFloorDropdown))
    floor_dropdown._values = ["0"]

    floor_interaction = MagicMock()
    floor_interaction.response.defer = AsyncMock()
    floor_interaction.edit_original_response = AsyncMock()
    await floor_dropdown.callback(floor_interaction)

    floor_interaction.response.defer.assert_awaited_once()
    attachments = floor_interaction.edit_original_response.await_args.kwargs["attachments"]
    assert len(attachments) == 1
    assert attachments[0].filename == "image.jpeg"


async def test_live_genshin_db_datasets_parse() -> None:
    try:
        data = await genshin_db.fetch_all()
    except Exception as error:
        pytest.fail(
            f"Live GenshinDB data failed validation ({type(error).__name__}).", pytrace=False
        )

    assert data.tcg_cards.list
    assert data.characters.list
    assert data.materials.list
    assert data.weapons.list


async def test_read_only_queries_return_live_results() -> None:
    user_id = config.bot_live_api_discord_id
    if user_id is None or user_id <= 0:
        pytest.fail(
            "Set BOT_LIVE_API_DISCORD_ID in .env to an existing local bot user before running live tests.",
            pytrace=False,
        )

    game = config.bot_live_api_game.strip().lower()
    month = datetime.datetime.now().month

    if game == "genshin":
        await _query("Genshin notes", genshin_py.get_genshin_notes(user_id))
        characters = await _query("Genshin characters", genshin_py.get_genshin_characters(user_id))
        assert isinstance(characters, Sequence)
        assert characters
        for character in characters:
            assert genshin_py.parse_genshin_character(character).fields
        await _run_live_abyss_ui(user_id)
        await _query("Genshin diary", genshin_py.get_genshin_traveler_diary(user_id, month))
        uid, stats = await _query(
            "Genshin record card", genshin_py.get_genshin_record_card(user_id)
        )
        assert uid > 0
        assert stats is not None
        await _query("Genshin notices", genshin_py.get_genshin_notices())
    elif game == "starrail":
        await _query("Star Rail notes", genshin_py.get_starrail_notes(user_id))
        characters = await _query(
            "Star Rail characters", genshin_py.get_starrail_characters(user_id)
        )
        assert isinstance(characters, Sequence)
        await _query("Star Rail Forgotten Hall", genshin_py.get_starrail_forgottenhall(user_id))
        await _query("Star Rail Pure Fiction", genshin_py.get_starrail_pure_fiction(user_id))
        await _query("Star Rail diary", genshin_py.get_starrail_diary(user_id, month))
        await _query("Star Rail user stats", genshin_py.get_starrail_userstats(user_id))
    elif game == "zzz":
        await _query("Zenless Zone Zero notes", genshin_py.get_zzz_notes(user_id))
    else:
        pytest.fail(
            "BOT_LIVE_API_GAME must be one of: genshin, starrail, zzz.", pytrace=False
        )
