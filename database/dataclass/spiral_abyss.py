import datetime
from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, ConfigDict


_ABYSS_DATETIME_KEYS = {"start_time", "end_time", "timestamp"}


def normalize_abyss_datetime_strings(value: Any, key: str | None = None) -> Any:
    """Convert ISO-8601 abyss timestamps to the mapping accepted by genshin.py."""
    if key in _ABYSS_DATETIME_KEYS and isinstance(value, str) and not value.isdecimal():
        try:
            parsed = datetime.datetime.fromisoformat(value)
        except ValueError:
            return value

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=datetime.timezone.utc)
        offset = parsed.utcoffset() or datetime.timedelta(0)
        return {
            "timestamp": int(parsed.timestamp()),
            "tzinfo": offset.total_seconds() / 3600,
        }

    if isinstance(value, Mapping):
        return {
            item_key: normalize_abyss_datetime_strings(item, item_key)
            for item_key, item in value.items()
        }
    if isinstance(value, list):
        return [normalize_abyss_datetime_strings(item) for item in value]
    return value


class Weapon(BaseModel):
    """武器資料

    Attributes
    -----
    id: `int`
        武器 ID
    level: `int`
        武器等級
    refinement: `int`
        武器精煉
    """

    id: int
    """武器 ID"""
    level: int
    """武器等級"""
    refinement: int
    """武器精煉"""

    model_config = ConfigDict(from_attributes=True)


class Artifact(BaseModel):
    """聖遺物資料

    Attributes
    -----
    id: `int`
        聖遺物 ID
    pos: `int`
        聖遺物裝備位置
    level: `int`
        聖遺物等級
    """

    id: int
    """聖遺物 ID"""
    pos: int
    """聖遺物裝備位置"""
    level: int
    """聖遺物等級"""

    model_config = ConfigDict(from_attributes=True)


class CharacterData(BaseModel):
    """自定義欲保存在資料庫的深淵角色資料

    Attributes
    -----
    id: `int`
        角色 ID
    level: `int`
        角色等級
    friendship: `int`
        角色好感等級
    constellation: `int`
        角色命之座
    weapon: `Weapon`
        角色裝備的武器
    artifacts: `list[Artifact] | None = None`
        角色裝備的聖遺物
    """

    id: int
    """角色 ID"""
    level: int
    """角色等級"""
    friendship: int
    """角色好感等級"""
    constellation: int
    """角色命之座"""
    weapon: Weapon
    """角色裝備的武器"""
    artifacts: list[Artifact] | None = None
    """角色裝備的聖遺物"""

    model_config = ConfigDict(from_attributes=True)
