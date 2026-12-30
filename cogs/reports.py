"""
Copyright © Krypton 2019-Present - https://github.com/kkrypt0nn (https://krypton.ninja)
Description:
🐍 A simple template to start to code your own and personalized Discord bot in Python

Version: 6.5.0
"""

import platform
import random

import aiohttp
import discord
import gspread
import json
import re
import pandas as pd
import asyncio
import d20
from discord import app_commands
from discord.ext import commands
from discord.ext.commands import Context

from constants import *
from database import Character

class Report(commands.Cog, name="report"):
    def __init__(self, bot) -> None:
        self.bot = bot


    async def get_char_or_reply(self, context: Context) -> Character | None:
        """
        Gets the character of the command's author, telling them why if there is none.

        :param context: The hybrid command context.
        :return: The character, or None if the command wasn't used in a server or the author has no character.
        """
        if context.guild is None:
            embed = discord.Embed(
                description="This command can only be used in a server.", color=0xE02B2B
            )
            await context.send(embed=embed)
            return None
        char = await self.bot.database.get_character(context.author.id, context.guild.id)
        if char is None:
            embed = discord.Embed(
                description="You don't have a character yet, use `add` with your sheet link first.",
                color=0xE02B2B,
            )
            await context.send(embed=embed)
        return char

    @commands.hybrid_command(
        name="register",
        description="Register your alias and character name.",
    )
    @app_commands.describe(
        alias="Your alias.",
        charname="The name of your character.",
    )
    async def register(self, context: Context, alias: str, *, charname: str) -> None:
        """
        Registers the alias and character name of the command's author, replacing any earlier ones.

        :param context: The hybrid command context.
        :param alias: The alias of the user.
        :param charname: The name of the user's character.
        """
        alias = alias.strip()
        charname = charname.strip()
        if not alias or not charname:
            embed = discord.Embed(
                description="Both the alias and the character name are needed.", color=0xE02B2B
            )
            await context.send(embed=embed)
            return

        await self.bot.database.register_user(context.author.id, alias, charname)
        embed = discord.Embed(
            description=f"Registered **{alias}** as **{charname}**.",
            color=0x57F287,
        )
        await context.send(embed=embed)

    async def resolve_post(self, context: Context, link: str | None) -> tuple[int, int, int] | None:
        """
        Finds the report post a command points at, by its link or, for the prefix command,
        by the message the command replies to. Tells the author why if there is none.

        :param context: The hybrid command context.
        :param link: The link to the report's message, or None to use the message replied to.
        :return: (server ID, channel ID, message ID) of the post, or None if no post was given.
        """
        if link is not None:
            # e.g. https://discord.com/channels/<server id>/<channel id>/<message id>
            match = re.search(r"discord(?:app)?\.com/channels/(\d+)/(\d+)/(\d+)", link)
            if match is None:
                embed = discord.Embed(
                    description="That isn't a message link. Use **Copy Message Link** on the report post.",
                    color=0xE02B2B,
                )
                await context.send(embed=embed)
                return None
            guild_id, channel_id, message_id = (int(part) for part in match.groups())
            return guild_id, channel_id, message_id
        # Slash commands can't be replies, so only the prefix command can point at the post this way
        reference = context.message.reference if context.interaction is None else None
        if reference is not None and reference.message_id is not None:
            guild_id = reference.guild_id or (context.guild.id if context.guild else 0)
            return guild_id, reference.channel_id, reference.message_id
        embed = discord.Embed(
            description="Give the link to the report post, or reply to it with this command.",
            color=0xE02B2B,
        )
        await context.send(embed=embed)
        return None

    @commands.hybrid_command(
        name="sesrep",
        description="Save a session report from a linked post.",
    )
    @app_commands.describe(
        link="Link to the report post. Its author is the GM, the users it mentions are the players.",
        title="The session title.",
        timecode="The timecode of the session.",
        additional_links="More links to save with the report, e.g. a recording or a log, separated by spaces.",
        additional_gms="More GMs who ran the session, as mentions, e.g. @Ripley @Bishop.",
    )
    async def sesrep(
        self,
        context: Context,
        link: str,
        title: str,
        timecode: str,
        additional_links: str | None = None,
        additional_gms: str | None = None,
    ) -> None:
        """
        Saves a session report. The author of the linked post is saved as the GM
        and every user mentioned in it as a player.

        :param context: The hybrid command context.
        :param link: The link to the report's message.
        :param title: The session title, saved as the report's title.
        :param timecode: The timecode of the session.
        :param additional_links: More links to save with the report, separated by spaces or commas.
        :param additional_gms: More users to save as GMs of the session, as mentions or user IDs.
        """
        # Slash command options can't hold lists, so both are given as text and split here
        extra_links = [url for url in dict.fromkeys(re.split(r"[\s,]+", additional_links or "")) if url]
        # A GM can be given as a mention (<@123>) or a plain user ID, but not a role mention (<@&123>)
        extra_gm_ids = list(dict.fromkeys(
            int(mention or user_id)
            for mention, user_id in re.findall(
                r"<@!?(\d+)>|(?<![@&!\d])(\d{15,20})(?!\d)", additional_gms or ""
            )
        ))
        post = await self.resolve_post(context, link)
        if post is None:
            return
        _, channel_id, message_id = post

        await context.defer()
        try:
            channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
            message = await channel.fetch_message(message_id)
        except discord.NotFound:
            embed = discord.Embed(
                description="I couldn't find that post. It may have been deleted.",
                color=0xE02B2B,
            )
            await context.send(embed=embed)
            return
        except discord.Forbidden:
            embed = discord.Embed(
                description="I can't read the channel that post is in.",
                color=0xE02B2B,
            )
            await context.send(embed=embed)
            return

        gm = message.author
        gm_ids = [gm.id] + [user_id for user_id in extra_gm_ids if user_id != gm.id]
        # Bots aren't players, but a GM who tags themselves is one
        players = [user for user in message.mentions if not user.bot]
        link = message.jump_url
        await self.bot.database.save_session_report(
            message.guild.id if message.guild else post[0],
            link,
            timecode.strip(),
            title.strip(),
            gm_ids,
            [player.id for player in players],
            extra_links,
        )

        embed = discord.Embed(
            title=title.strip(),
            url=link,
            description="Session report saved.",
            color=0x57F287,
        )
        embed.add_field(name="Timecode", value=timecode.strip() or "-", inline=True)
        embed.add_field(
            name="GMs" if len(gm_ids) > 1 else "GM",
            value=", ".join(f"<@{user_id}>" for user_id in gm_ids),
            inline=True,
        )
        if extra_links:
            embed.add_field(
                name="Additional links" if len(extra_links) > 1 else "Additional link",
                value="\n".join(extra_links)[:1024],
                inline=False,
            )
        embed.add_field(
            name=f"Players ({len(players)})",
            value=", ".join(player.mention for player in players) or "None",
            inline=False,
        )
        await context.send(embed=embed)

    @commands.hybrid_command(
        name="editreport",
        description="Change the title or timecode of a saved session report.",
    )
    @app_commands.describe(
        title="The new session title. Leave empty to keep it.",
        timecode="The new timecode. Leave empty to keep it.",
        link="Link to the report post.",
    )
    async def editreport(
        self,
        context: Context,
        title: str | None = None,
        timecode: str | None = None,
        link: str | None = None,
    ) -> None:
        """
        Changes the title and/or timecode of a saved session report. The post is given by its link,
        or, for the prefix command, by replying to it.

        :param context: The hybrid command context.
        :param title: The new session title, or None to keep it.
        :param timecode: The new timecode, or None to keep it.
        :param link: The link to the report's message. If None, the message replied to is used.
        """
        title = title.strip() if title and title.strip() else None
        timecode = timecode.strip() if timecode and timecode.strip() else None
        if title is None and timecode is None:
            embed = discord.Embed(
                description="Give a new title, a new timecode, or both.", color=0xE02B2B
            )
            await context.send(embed=embed)
            return
        post = await self.resolve_post(context, link)
        if post is None:
            return

        # Reports are saved under the message's jump URL, so rebuild it the same way
        link = "https://discord.com/channels/{}/{}/{}".format(*post)
        old = await self.bot.database.update_session_report(link, title, timecode)
        if old is None:
            embed = discord.Embed(
                description="There's no saved report for that post. Save it with `report` first.",
                color=0xE02B2B,
            )
            await context.send(embed=embed)
            return

        new_title = title or old['title']
        new_timecode = timecode or old['timecode']
        embed = discord.Embed(
            title=new_title,
            url=link,
            description="Session report updated.",
            color=0x57F287,
        )
        if title is not None and title != old['title']:
            embed.add_field(name="Title", value=f"{old['title'] or '-'} → {new_title}", inline=False)
        if timecode is not None and timecode != old['timecode']:
            embed.add_field(name="Timecode", value=f"{old['timecode'] or '-'} → {new_timecode}", inline=False)
        else:
            embed.add_field(name="Timecode", value=new_timecode or "-", inline=False)
        await context.send(embed=embed)

    @commands.hybrid_command(
        name="playcount",
        description="Show how many sessions each player has played.",
    )
    async def playcount(self, context: Context) -> None:
        """
        Shows the number of sessions every user has played in as a player in this server, most sessions first.

        :param context: The hybrid command context.
        """
        if context.guild is None:
            embed = discord.Embed(
                description="This command can only be used in a server.", color=0xE02B2B
            )
            await context.send(embed=embed)
            return
        counts = await self.bot.database.get_play_counts(context.guild.id)
        embed = discord.Embed(title="Play count", color=K_NEUTRAL_COLOR)
        if not counts:
            embed.description = "No sessions have been reported yet."
            await context.send(embed=embed)
            return

        # Mentions in an embed show the name without pinging anyone
        lines = [
            f"**{sessions}** session{'s' if sessions != 1 else ''} · <@{user_id}>"
            for user_id, sessions in counts
        ]
        # Embed descriptions are limited to 4096 characters
        shown = []
        for line in lines:
            if len("\n".join(shown + [line])) > 4000:
                break
            shown.append(line)
        embed.description = "\n".join(shown)
        if len(shown) < len(lines):
            embed.set_footer(text=f"…and {len(lines) - len(shown)} more.")
        await context.send(embed=embed)


async def setup(bot) -> None:
    await bot.add_cog(Report(bot))
