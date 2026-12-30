import asyncio
import typing

import discord
import genshin
from discord import app_commands
from discord.ext import commands
import genshin_py
from utility import EmbedTemplate
from utility.custom_log import SlashCommandLogger

from .ui import DropdownView


class CharactersCog(commands.Cog, name="角色一覽"):
    """斜線指令"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="character角色一覽", description="公開展示我的所有角色")
    @app_commands.rename(game="遊戲", sort_key="排序", user="使用者")
    @app_commands.describe(game="選擇遊戲", user="查詢其他成員的資料，不填寫則查詢自己")
    @app_commands.choices(
        game=[
            app_commands.Choice(name="原神", value="genshin"),
            app_commands.Choice(name="星穹鐵道", value="hkrpg"),
        ],
        sort_key=[
            app_commands.Choice(name="等級", value="LEVEL"),
            app_commands.Choice(name="元素", value="ELEMENT"),
            app_commands.Choice(name="稀有度", value="RARITY"),
        ],
    )
    @SlashCommandLogger
    async def slash_characters(
        self,
        interaction: discord.Interaction,
        game: genshin.Game,
        sort_key: typing.Literal["LEVEL", "ELEMENT", "RARITY"] = "LEVEL",
        user: discord.User | discord.Member | None = None,
    ):
        user = user or interaction.user
        try:
            match game:
                case genshin.Game.GENSHIN:
                    defer, characters = await asyncio.gather(
                        interaction.response.defer(),
                        genshin_py.get_genshin_characters(user.id),
                    )
                case genshin.Game.STARRAIL:
                    defer, characters = await asyncio.gather(
                        interaction.response.defer(),
                        genshin_py.get_starrail_characters(user.id),
                    )
                case _:
                    return
        except Exception as e:
            await interaction.edit_original_response(embed=EmbedTemplate.error(e))
            return

        # 排序
        match sort_key:
            case "LEVEL":
                characters = sorted(characters, key=lambda x: (x.level, x.rarity, x.element), reverse=True)
            case "ELEMENT":
                characters = sorted(characters, key=lambda x: (x.element, x.rarity, x.level), reverse=True)
            case "RARITY":
                characters = sorted(characters, key=lambda x: (x.rarity, x.level, x.element), reverse=True)

        # The old renderer requires Pydantic 1 and conflicts with the updated API client.
        view = DropdownView(user, characters)
        await interaction.edit_original_response(content="請選擇角色：", view=view)


async def setup(client: commands.Bot):
    await client.add_cog(CharactersCog(client))
