"""
Copyright © Krypton 2019-Present - https://github.com/kkrypt0nn (https://krypton.ninja)
Description:
🐍 A simple template to start to code your own and personalized Discord bot in Python

Version: 6.5.0
"""

import discord
from datetime import datetime
from math import ceil
from zoneinfo import ZoneInfo
from discord import app_commands
from discord.ext import commands
from discord.ext.commands import Context

from constants import *
# from database import Character
MONTHS = [
    "Fima ☀️",
    "Sexa ☀️",
    "Sjasta ☀️",
    "Ochaust 🍂",
    "Nohaust 🍂",
    "Decaust 🍂",
    "Ellehiems ❄️",
    "Tólhiems ❄️",
    "Einhiems ❄️",
    "Duvár 🌻",
    "Trévár 🌻",
    "Quavár 🌻",
]

async def get_session_code(current_time: datetime) -> str:
    date_diff = current_time - datetime(2027, 1, 2, tzinfo=ZoneInfo("Asia/Jakarta"))
    week = ceil(date_diff.days / 7)
    day = date_diff.days
    return f"{week:02}.{day:02}"
async def get_month_index(current_time: datetime) -> str:
    date_diff = current_time - datetime(2027, 1, 2, tzinfo=ZoneInfo("Asia/Jakarta"))
    week, day_of_week = divmod(date_diff.days - 1, 7)
    month_index = (3 + 2 * week + (day_of_week >= 4)) % 12
    
    return month_index

async def get_date(current_time: datetime) -> str:
    date_diff = current_time - datetime(2027, 1, 2, tzinfo=ZoneInfo("Asia/Jakarta"))
    day = date_diff.days
    month_index = await get_month_index(current_time)
    month_name = MONTHS[month_index]
    datestring = ""
    match day % 7:
        case 1:
            datestring = f"1-8 {month_name}"
        case 2:
            datestring = f"9-16 {month_name}"
        case 3:
            datestring = f"17-24 {month_name}"
        case 4:
            datestring = f"25 {MONTHS[month_index]} - 4 {MONTHS[(month_index + 1) % 12]}"
        case 5:
            datestring = f"5-12 {month_name}"
        case 6:
            datestring = f"13-20 {month_name}"
        case 0:
            datestring = f"21-28 {month_name}"
    return datestring

class Calendar(commands.Cog, name="calendar"):
    def __init__(self, bot) -> None:
        self.bot = bot


    @commands.hybrid_command(
        name="cal",
        description="get current calendar",
    )
    async def calendar(self, context: Context) -> None:
        """
        checks current calendar date
        """
        jakarta_time = datetime.now(ZoneInfo("Asia/Jakarta"))
        date = await get_date(jakarta_time)

        # Only a prefix command leaves a message to delete; a slash command has none
        if context.interaction is None:
            await context.message.delete()
        await context.send(f"```{date}```")

    @commands.hybrid_command(
        name="gcal",
        description="change current calendar date",
    )
    async def gcal(self, context: Context) -> None:
        """
        checks current calendar date
        """
        # Gives a slash command more than 3 seconds, since a rename can be slow; does nothing for prefix
        await context.defer(ephemeral=True)
        channel = self.bot.get_channel(1587755731996770315)
        date = await get_date(datetime.now(ZoneInfo("Asia/Jakarta")))
        session_code = await get_session_code(datetime.now(ZoneInfo("Asia/Jakarta")))
        await channel.edit(name=f"📅 {session_code} {date}")
        if context.interaction is None:
            await context.message.delete()
        else:
            # A slash command has to be answered, so remove the "thinking…" reply instead of sending one
            await context.interaction.delete_original_response()

async def setup(bot) -> None:
    await bot.add_cog(Calendar(bot))
