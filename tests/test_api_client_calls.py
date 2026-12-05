from unittest.mock import AsyncMock, MagicMock
from importlib import import_module

import genshin
import pytest

from database import User
import genshin_py.client.common as common
genshin_client = import_module("genshin_py.client.genshin")
starrail = import_module("genshin_py.client.starrail")
zzz = import_module("genshin_py.client.zzz")


@pytest.mark.asyncio
async def test_get_client_builds_upstream_client_from_user_settings(mocker) -> None:
    user = User(12345678901234567)
    user.cookie_default = "ltuid_v2=123; ltoken_v2=token"
    user.cookie_genshin = "ltuid_v2=456; ltoken_v2=other"
    user.uid_genshin = 712345678
    mocker.patch.object(common.Database, "select_one", new=AsyncMock(return_value=user))
    mocker.patch("database.Tool.check_user", new=AsyncMock(return_value=(True, "")))

    client = await common.get_client(user.discord_id, game=genshin.Game.GENSHIN)

    assert client.uid == user.uid_genshin
    assert client.game is genshin.Game.GENSHIN
    assert client.cookie_manager.cookies["ltoken_v2"] == "other"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("module", "function", "client_method", "args", "kwargs"),
    [
        (genshin_client, "get_genshin_notes", "get_genshin_notes", (42,), {}),
        (genshin_client, "get_genshin_traveler_diary", "get_genshin_diary", (42, 3), {}),
        (genshin_client, "get_genshin_record_card", "get_partial_genshin_user", (42,), {}),
        (genshin_client, "get_genshin_characters", "get_genshin_characters", (42,), {}),
        (starrail, "get_starrail_notes", "get_starrail_notes", (42,), {}),
        (starrail, "get_starrail_diary", "get_starrail_diary", (42, 3), {}),
        (starrail, "get_starrail_characters", "get_starrail_characters", (42,), {}),
        (starrail, "get_starrail_forgottenhall", "get_starrail_challenge", (42,), {}),
        (starrail, "get_starrail_pure_fiction", "get_starrail_pure_fiction", (42,), {}),
        (starrail, "get_starrail_userstats", "get_starrail_user", (42,), {}),
        (zzz, "get_zzz_notes", "get_zzz_notes", (42,), {}),
    ],
)
async def test_api_wrappers_call_the_expected_upstream_endpoint(
    mocker, module, function, client_method, args, kwargs
) -> None:
    result = MagicMock()
    if function == "get_starrail_characters":
        result.avatar_list = ["character"]
    client = MagicMock(uid=700000001)
    endpoint = AsyncMock(return_value=result)
    setattr(client, client_method, endpoint)
    mocker.patch.object(module, "get_client", new=AsyncMock(return_value=client))
    mocker.patch("genshin_py.errors_decorator.Database.select_one", new=AsyncMock(return_value=None))

    wrapped = getattr(module, function)
    response = await wrapped(*args, **kwargs)

    endpoint.assert_awaited_once()
    if function == "get_starrail_characters":
        assert response == ["character"]
    elif function == "get_genshin_record_card":
        assert response == (client.uid, result)
    else:
        assert response is result
