import aiohttp
import pytest

from genshin_py.painter.genshin import _fetch_image


class _FailingRequest:
    def __init__(self, error: Exception) -> None:
        self.error = error

    async def __aenter__(self):
        raise self.error

    async def __aexit__(self, *_args) -> None:
        return None


class _Session:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def get(self, _url: str) -> _FailingRequest:
        return _FailingRequest(self.error)


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [aiohttp.ClientError(), TimeoutError()])
async def test_fetch_image_returns_none_when_cdn_is_unavailable(error: Exception) -> None:
    assert await _fetch_image(_Session(error), "https://cdn.example/image.png") is None
