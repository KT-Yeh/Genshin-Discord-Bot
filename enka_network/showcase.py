import io
from datetime import datetime
from typing import Any

import discord
import enka

from database import Database, GenshinShowcase
from utility import emoji

from .api import EnkaAPI
from .enka_card import generate_image
from .request import fetch_enka_data

ENKA_LANGUAGE = enka.gi.Language.TRADITIONAL_CHINESE


class Showcase:
    """使用者的角色展示櫃

    Attributes
    -----
    raw_data: `Dict[str, Any] | None`
        從 Enka API 取得的原生 JSON 資料
    data: `enka.gi.ShowcaseResponse`
        經由 EnkaNetwork.py 解析 raw_data 後的資料
    uid: `int`
        使用者的原神 UID
    is_cached_data: `bool`
        目前的展示櫃資料是否為快取資料
    api_error_msg: `str | None`
        向 API 請求發生錯誤時，此錯誤的訊息內容
    url: `str`
        玩家在 enka network 網站上的 URL
    image_buffers: `List[BytesIO | None]`
        玩家的角色展示櫃圖片快取
    """

    def __init__(self, uid: int) -> None:
        self.raw_data: dict[str, Any] | None = None
        self.data: enka.gi.ShowcaseResponse
        self.uid: int = uid
        self.is_cached_data = False
        self.api_error_msg: str | None = None
        self.url: str = EnkaAPI.get_user_url(uid)
        self.image_buffers: list[io.BytesIO | None] = [None] * 25

    async def load_data(self) -> None:
        """取得玩家的角色展示櫃資料"""
        # 從資料庫取得快取資料
        gshowcase = await Database.select_one(GenshinShowcase, GenshinShowcase.uid.is_(self.uid))
        if gshowcase is not None:
            self.raw_data = gshowcase.data

        if self.raw_data is None:  # 新的使用者
            self.raw_data = await fetch_enka_data(self.uid)
        else:  # 舊有的使用者
            # 為了減少無效的重複請求，檢查快取時間戳是否有效，若超過期限則從API取得資料
            refresh_timestamp = self.raw_data.get("timestamp", 0) + self.raw_data.get("ttl", 0)
            if datetime.now().timestamp() > refresh_timestamp:
                try:
                    self.raw_data = await fetch_enka_data(self.uid, self.raw_data)
                except Exception as e:
                    # 發生錯誤時，標記目前資料為快取資料
                    self.is_cached_data = True
                    self.api_error_msg = str(e)

        # 當有從 API 取得資料時 (非快取)，則存入資料庫
        if self.is_cached_data is False:
            gshowcase = GenshinShowcase(self.uid, self.raw_data)
            await Database.insert_or_replace(gshowcase)

        async with enka.GenshinClient(ENKA_LANGUAGE) as client:
            self.data = client.parse_showcase(self.raw_data)

    def get_player_overview_embed(self) -> discord.Embed:
        """取得玩家基本資料的嵌入訊息"""
        player = self.data.player
        if self.raw_data is None or player is None:
            raise Exception("玩家資料不存在")
        embed = discord.Embed(
            title=player.nickname,
            description=f"「{player.signature}」\n"
            f"冒險等階：{player.level}\n"
            f"世界等級：{player.world_level}\n"
            f"成就總數：{player.achievements}\n"
            f"深境螺旋：{player.abyss_floor}-{player.abyss_level}\n"
            f"下次可刷新時間：<t:{self.raw_data.get('timestamp', 0) + self.raw_data.get('ttl', 0)}:R>\n"
            + (f"({self.api_error_msg}，顯示的為快取資料)" if self.is_cached_data is True else ""),
        )
        if player.profile_picture_icon:
            embed.set_thumbnail(url=player.profile_picture_icon.circle)

        if player.namecard.full and not player.namecard.full.endswith("/.png"):
            embed.set_image(url=player.namecard.full)

        embed.set_footer(text=f"UID: {self.uid}")
        return embed

    def get_character_stat_embed(self, index: int) -> discord.Embed:
        """取得角色面板的嵌入訊息"""
        embed = self.get_default_embed(index)
        embed.title = (embed.title + " 角色面板") if embed.title is not None else "角色面板"
        character = self._get_character_at(index)
        if character is None:
            return embed

        # 基本資料
        skill_string = (  # 天賦等級
            f"{character.talents[0].level}/{character.talents[1].level}/{character.talents[-1].level}"
            if len(character.talents) >= 3
            else "?/?/?"
        )
        embed.add_field(
            name="角色資料",
            value=f"命座：{character.constellations_unlocked}\n"
            f"等級：Lv. {character.level}\n"
            f"天賦：{skill_string}\n"
            f"好感：Lv. {character.friendship_level}",
        )
        # 武器
        weapon = character.weapon
        embed.add_field(
            name=f"★{weapon.rarity} {weapon.name}",
            value=f"精煉：{weapon.refinement} 階\n"
            f"等級：Lv. {weapon.level}\n"
            f"{self._get_statprop_sentence(weapon.stats[0]) if weapon.stats else ''}\n"
            f"{self._get_statprop_sentence(weapon.stats[1]) if len(weapon.stats) > 1 else ''}",
        )
        # 人物面板
        stats = character.stats
        substat: str = "\n".join(
            [
                self._get_character_fightprop_sentence(stat_name, stat)
                for (stat_name, stat) in [
                    ("FIGHT_PROP_CRITICAL", self._stat(stats, "FIGHT_PROP_CRITICAL")),
                    ("FIGHT_PROP_CRITICAL_HURT", self._stat(stats, "FIGHT_PROP_CRITICAL_HURT")),
                    ("FIGHT_PROP_ELEMENT_MASTERY", self._stat(stats, "FIGHT_PROP_ELEMENT_MASTERY")),
                    ("FIGHT_PROP_HEAL_ADD", self._stat(stats, "FIGHT_PROP_HEAL_ADD")),
                    ("FIGHT_PROP_CHARGE_EFFICIENCY", self._stat(stats, "FIGHT_PROP_CHARGE_EFFICIENCY")),
                    ("FIGHT_PROP_PHYSICAL_ADD_HURT", self._stat(stats, "FIGHT_PROP_PHYSICAL_ADD_HURT")),
                    ("FIGHT_PROP_FIRE_ADD_HURT", self._stat(stats, "FIGHT_PROP_FIRE_ADD_HURT")),
                    ("FIGHT_PROP_ELEC_ADD_HURT", self._stat(stats, "FIGHT_PROP_ELEC_ADD_HURT")),
                    ("FIGHT_PROP_WATER_ADD_HURT", self._stat(stats, "FIGHT_PROP_WATER_ADD_HURT")),
                    ("FIGHT_PROP_GRASS_ADD_HURT", self._stat(stats, "FIGHT_PROP_GRASS_ADD_HURT")),
                    ("FIGHT_PROP_WIND_ADD_HURT", self._stat(stats, "FIGHT_PROP_WIND_ADD_HURT")),
                    ("FIGHT_PROP_ROCK_ADD_HURT", self._stat(stats, "FIGHT_PROP_ROCK_ADD_HURT")),
                    ("FIGHT_PROP_ICE_ADD_HURT", self._stat(stats, "FIGHT_PROP_ICE_ADD_HURT")),
                ]
                if stat.value > 0
            ]
        )
        _hp = [
            round(self._stat(stats, "FIGHT_PROP_MAX_HP").value),
            round(self._stat(stats, "FIGHT_PROP_BASE_HP").value),
            round(self._stat(stats, "FIGHT_PROP_MAX_HP").value - self._stat(stats, "FIGHT_PROP_BASE_HP").value),
        ]
        _atk = [
            round(self._stat(stats, "FIGHT_PROP_CUR_ATTACK").value),
            round(self._stat(stats, "FIGHT_PROP_BASE_ATTACK").value),
            round(self._stat(stats, "FIGHT_PROP_CUR_ATTACK").value - self._stat(stats, "FIGHT_PROP_BASE_ATTACK").value),
        ]
        _def = [
            round(self._stat(stats, "FIGHT_PROP_CUR_DEFENSE").value),
            round(self._stat(stats, "FIGHT_PROP_BASE_DEFENSE").value),
            round(self._stat(stats, "FIGHT_PROP_CUR_DEFENSE").value - self._stat(stats, "FIGHT_PROP_BASE_DEFENSE").value),
        ]
        _emoji = {
            "HP": emoji.fightprop.get("FIGHT_PROP_HP", ""),
            "ATK": emoji.fightprop.get("FIGHT_PROP_ATTACK", ""),
            "DEF": emoji.fightprop.get("FIGHT_PROP_DEFENSE", ""),
        }
        embed.add_field(
            name="屬性面板",
            value=(
                f"{_emoji['HP']}生命值：{_hp[0]} ({_hp[1]} +{_hp[2]})\n"
                f"{_emoji['ATK']}攻擊力：{_atk[0]} ({_atk[1]} +{_atk[2]})\n"
                f"{_emoji['DEF']}防禦力：{_def[0]} ({_def[1]} +{_def[2]})\n"
                f"{substat}"
            ),
            inline=False,
        )
        return embed

    def get_artifact_stat_embed(self, index: int) -> discord.Embed:
        """取得角色聖遺物詞條數的嵌入訊息"""
        embed = self.get_default_embed(index)
        embed.title = (embed.title + " 聖遺物") if embed.title is not None else "聖遺物"

        if self.data.characters is None:
            return embed

        pos_name_map = {
            "EQUIP_BRACER": "花",
            "EQUIP_NECKLACE": "羽",
            "EQUIP_SHOES": "沙",
            "EQUIP_RING": "杯",
            "EQUIP_DRESS": "冠",
        }
        substat_sum: dict[str, float] = dict()  # 副詞條數量統計
        crit_value: float = 0.0  # 雙爆分

        character = self._get_character_at(index)
        if character is None:
            return embed
        for equip in character.artifacts:

            # 主詞條屬性
            mainstats = equip.main_stat
            embed_value = f"{self._get_statprop_sentence(mainstats)}\n"
            crit_value += (
                mainstats.value * 2
                if mainstats.type.name == "FIGHT_PROP_CRITICAL"
                else mainstats.value
                if mainstats.type.name == "FIGHT_PROP_CRITICAL_HURT"
                else 0
            )

            # 副詞條屬性
            for substat in equip.sub_stats:
                # prop: str = substat["appendPropId"]  # 副詞條屬性名字，例：FIGHT_PROP_ATTACK_PERCENT
                # value: Union[int, float] = substat["statValue"]  # 副詞條數值
                prop_id = substat.type.name
                substat_sum[prop_id] = substat_sum.get(prop_id, 0) + substat.value

            # 聖遺物部位
            pos_name = pos_name_map.get(equip.equip_type.value, "未知")

            _artifact_emoji = emoji.artifact_type.get(pos_name, pos_name + "：")
            _artifact_set_name = equip.set_name

            # 只將沙、杯、冠的聖遺物顯示在嵌入訊息中
            if pos_name not in ["花", "羽"]:
                embed.add_field(
                    name=f"{_artifact_emoji}{_artifact_set_name}",
                    value=embed_value,
                    inline=False,
                )

        # 將小詞條換算成大詞條
        if "FIGHT_PROP_HP" in substat_sum.keys():  # 將小生命換算成生命%詞條
            substat_sum["FIGHT_PROP_HP_PERCENT"] = substat_sum.get("FIGHT_PROP_HP_PERCENT", 0) + (
                substat_sum["FIGHT_PROP_HP"] * 100 / self._stat(character.stats, "FIGHT_PROP_BASE_HP").value
            )
        if "FIGHT_PROP_ATTACK" in substat_sum.keys():  # 將小攻擊換算成攻擊%詞條
            substat_sum["FIGHT_PROP_ATTACK_PERCENT"] = substat_sum.get(
                "FIGHT_PROP_ATTACK_PERCENT", 0
            ) + (
                substat_sum["FIGHT_PROP_ATTACK"]
                * 100
                / self._stat(character.stats, "FIGHT_PROP_BASE_ATTACK").value
            )
        if "FIGHT_PROP_DEFENSE" in substat_sum.keys():  # 將小防禦換算成防禦%詞條
            substat_sum["FIGHT_PROP_DEFENSE_PERCENT"] = substat_sum.get(
                "FIGHT_PROP_DEFENSE_PERCENT", 0
            ) + (
                substat_sum["FIGHT_PROP_DEFENSE"]
                * 100
                / self._stat(character.stats, "FIGHT_PROP_BASE_DEFENSE").value
            )

        # 副詞條數量統計
        def substatSummary(prop: str, name: str, base: float) -> str:
            return (
                f"{emoji.fightprop.get(prop, '')}{name}：{round(value / base, 1)}\n"
                if (value := substat_sum.get(prop)) is not None
                else ""
            )

        embed_value = ""
        embed_value += substatSummary("FIGHT_PROP_ATTACK_PERCENT", "攻擊力％", 5.0)
        embed_value += substatSummary("FIGHT_PROP_HP_PERCENT", "生命值％", 5.0)
        embed_value += substatSummary("FIGHT_PROP_DEFENSE_PERCENT", "防禦力％", 6.2)
        embed_value += substatSummary("FIGHT_PROP_CHARGE_EFFICIENCY", "元素充能", 5.5)
        embed_value += substatSummary("FIGHT_PROP_ELEMENT_MASTERY", "元素精通", 20)
        embed_value += substatSummary("FIGHT_PROP_CRITICAL", "暴擊率　", 3.3)
        embed_value += substatSummary("FIGHT_PROP_CRITICAL_HURT", "暴擊傷害", 6.6)
        if embed_value != "":
            crit_value += substat_sum.get("FIGHT_PROP_CRITICAL", 0) * 2 + substat_sum.get(
                "FIGHT_PROP_CRITICAL_HURT", 0
            )
            embed.add_field(
                name="詞條數" + (f" (雙爆{round(crit_value)})" if crit_value > 100 else ""),
                value=embed_value,
            )

        return embed

    async def get_image(self, index: int) -> io.BytesIO | None:
        """取得角色展示櫃圖片"""
        if not self.data.characters:
            return None

        character = self._get_character_at(index)
        if character is None:
            return None
        if not character.icon.gacha or character.icon.gacha.endswith("/.png"):
            return None

        if (image_buffer := self.image_buffers[index]) is not None:
            image = image_buffer
            image.seek(0)
        else:
            generated_image = await generate_image(
                self.data,
                character,
                ENKA_LANGUAGE,
                save_locally=False,
            )
            if generated_image is None:
                return None
            image = generated_image
            self.image_buffers[index] = generated_image
        return image

    def get_default_embed(self, index: int) -> discord.Embed:
        character = self._get_character_at(index)
        if character is None:
            return discord.Embed(
                title=f"角色資料缺失 ({self.data.player.showcase_characters[index].id})"
            )
        color = {
            enka.gi.Element.PYRO: 0xFB4120,
            enka.gi.Element.ELECTRO: 0xBF73E7,
            enka.gi.Element.HYDRO: 0x15B1FF,
            enka.gi.Element.CRYO: 0x70DAF1,
            enka.gi.Element.DENDRO: 0xA0CA22,
            enka.gi.Element.ANEMO: 0x5CD4AC,
            enka.gi.Element.GEO: 0xFAB632,
        }
        embed = discord.Embed(
            title=f"★{character.rarity or '?'} {character.name or f'Unknown ({character.id})'}",
            color=color.get(character.element),
        )
        if character.icon.circle and not character.icon.circle.endswith("/.png"):
            embed.set_thumbnail(url=character.icon.circle)

        if (player := self.data.player) is not None:
            embed.set_author(
                name=f"{player.nickname} 的角色展示櫃",
                url=self.url,
                icon_url=player.profile_picture_icon.circle,
            )
            embed.set_footer(text=f"{player.nickname}．Lv. {player.level}．UID: {self.uid}")

        if self.data.characters is None:
            embed.description = "請在您遊戲中的角色展示櫃中打開「顯示角色詳情」來查看更詳細的角色資料"

        return embed

    def _get_character_fightprop_sentence(
        self, stat_name: str, stat: enka.gi.FightProp
    ) -> str:
        """範例：暴擊傷害：112.2%"""
        emoji_str = emoji.fightprop.get(stat_name, "")
        return f"{emoji_str}{stat.name or stat_name}：{stat.formatted_value}"

    def _get_statprop_sentence(self, equip_stat: enka.gi.Stat) -> str:
        """範例：暴擊率+22.1%"""
        prop_name = equip_stat.type.name
        emoji_str = emoji.fightprop.get(prop_name, "")
        return f"{emoji_str}{equip_stat.name or prop_name}+{equip_stat.formatted_value}"

    def _get_character_at(self, index: int) -> enka.gi.Character | None:
        preview = self.data.player.showcase_characters[index]
        return next((c for c in self.data.characters if c.id == preview.id), None)

    @staticmethod
    def _stat(stats: dict[enka.gi.FightPropType | int, enka.gi.FightProp], name: str) -> enka.gi.FightProp:
        return stats.get(enka.gi.FightPropType[name], enka.gi.FightProp(type=0, value=0))
