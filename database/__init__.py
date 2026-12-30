"""
Copyright © Krypton 2019-Present - https://github.com/kkrypt0nn (https://krypton.ninja)
Description:
🐍 A simple template to start to code your own and personalized Discord bot in Python

Version: 6.5.0
"""

import json
from typing import TypedDict

import aiosqlite


# Values come straight from Google Sheets cells, so numbers may arrive as strings
SheetValue = str | int | float | bool


class Attribute(TypedDict):
    value: SheetValue
    minmax: SheetValue


class InventoryItem(TypedDict):
    qty: SheetValue
    desc: SheetValue


class Character(TypedDict):
    user_id: str
    server_id: str
    gsheet_link: str | None
    # attribute name -> {"value": ..., "minmax": ...}
    attr: dict[str, Attribute]
    # skill name -> whether the character has it ("TRUE"/"FALSE" or a bool)
    skills: dict[str, SheetValue]
    # info category (e.g. "name") -> value
    info: dict[str, SheetValue]
    # condition name -> effect
    conditions: dict[str, str]
    # item name -> {"qty": ..., "desc": ...}
    inventory: dict[str, InventoryItem]


class DatabaseManager:
    def __init__(self, *, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    async def add_warn(
        self, user_id: int, server_id: int, moderator_id: int, reason: str
    ) -> int:
        """
        This function will add a warn to the database.

        :param user_id: The ID of the user that should be warned.
        :param reason: The reason why the user should be warned.
        """
        rows = await self.connection.execute(
            "SELECT id FROM warns WHERE user_id=? AND server_id=? ORDER BY id DESC LIMIT 1",
            (
                user_id,
                server_id,
            ),
        )
        async with rows as cursor:
            result = await cursor.fetchone()
            warn_id = result[0] + 1 if result is not None else 1
            await self.connection.execute(
                "INSERT INTO warns(id, user_id, server_id, moderator_id, reason) VALUES (?, ?, ?, ?, ?)",
                (
                    warn_id,
                    user_id,
                    server_id,
                    moderator_id,
                    reason,
                ),
            )
            await self.connection.commit()
            return warn_id

    async def remove_warn(self, warn_id: int, user_id: int, server_id: int) -> int:
        """
        This function will remove a warn from the database.

        :param warn_id: The ID of the warn.
        :param user_id: The ID of the user that was warned.
        :param server_id: The ID of the server where the user has been warned
        """
        await self.connection.execute(
            "DELETE FROM warns WHERE id=? AND user_id=? AND server_id=?",
            (
                warn_id,
                user_id,
                server_id,
            ),
        )
        await self.connection.commit()
        rows = await self.connection.execute(
            "SELECT COUNT(*) FROM warns WHERE user_id=? AND server_id=?",
            (
                user_id,
                server_id,
            ),
        )
        async with rows as cursor:
            result = await cursor.fetchone()
            return result[0] if result is not None else 0

    async def get_warnings(self, user_id: int, server_id: int) -> list:
        """
        This function will get all the warnings of a user.

        :param user_id: The ID of the user that should be checked.
        :param server_id: The ID of the server that should be checked.
        :return: A list of all the warnings of the user.
        """
        rows = await self.connection.execute(
            "SELECT user_id, server_id, moderator_id, reason, strftime('%s', created_at), id FROM warns WHERE user_id=? AND server_id=?",
            (
                user_id,
                server_id,
            ),
        )
        async with rows as cursor:
            result = await cursor.fetchall()
            result_list = []
            for row in result:
                result_list.append(row)
            return result_list

    async def set_character(
        self,
        user_id: int,
        server_id: int,
        gsheet_link: str | None = None,
        attr: dict[str, Attribute] | None = None,
        skills: dict[str, SheetValue] | None = None,
        info: dict[str, SheetValue] | None = None,
        conditions: dict[str, str] | None = None,
        inventory: dict[str, InventoryItem] | None = None,
    ) -> None:
        """
        This function will create or replace the character of a user in a server.

        :param user_id: The ID of the user that owns the character.
        :param server_id: The ID of the server the character belongs to.
        :param gsheet_link: The link to the character's Google Sheet.
        :param attr: The attributes of the character.
        :param skills: The skills of the character.
        :param info: The general information of the character.
        :param conditions: The conditions of the character, as {name: effect}.
            If None, an existing character keeps its current conditions.
        :param inventory: The inventory of the character, as {item: {"qty": ..., "desc": ...}}.
            If None, an existing character keeps its current inventory.
        """
        await self.connection.execute(
            """INSERT INTO characters(user_id, server_id, gsheet_link, attr, skills, info, conditions, inventory) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, server_id) DO UPDATE SET
                gsheet_link=excluded.gsheet_link, attr=excluded.attr, skills=excluded.skills, info=excluded.info,
                conditions=CASE WHEN ? THEN excluded.conditions ELSE conditions END,
                inventory=CASE WHEN ? THEN excluded.inventory ELSE inventory END""",
            (
                user_id,
                server_id,
                gsheet_link,
                json.dumps(attr or {}),
                json.dumps(skills or {}),
                json.dumps(info or {}),
                json.dumps(conditions or {}),
                json.dumps(inventory or {}),
                conditions is not None,
                inventory is not None,
            ),
        )
        await self.connection.commit()

    async def get_character(self, user_id: int, server_id: int) -> Character | None:
        """
        This function will get the character of a user in a server.

        :param user_id: The ID of the user that owns the character.
        :param server_id: The ID of the server the character belongs to.
        :return: The character as a dictionary, or None if the user has no character.
        """
        rows = await self.connection.execute(
            "SELECT user_id, server_id, gsheet_link, attr, skills, info, conditions, inventory FROM characters WHERE user_id=? AND server_id=?",
            (
                user_id,
                server_id,
            ),
        )
        async with rows as cursor:
            result = await cursor.fetchone()
            if result is None:
                return None
            return {
                "user_id": result[0],
                "server_id": result[1],
                "gsheet_link": result[2],
                "attr": json.loads(result[3]),
                "skills": json.loads(result[4]),
                "info": json.loads(result[5]),
                "conditions": json.loads(result[6]),
                "inventory": json.loads(result[7]),
            }

    async def set_attribute(
        self,
        user_id: int,
        server_id: int,
        name: str,
        value: SheetValue | None = None,
        minmax: SheetValue | None = None,
    ) -> bool:
        """
        This function will modify an existing attribute of the character of a user in a server.

        :param user_id: The ID of the user that owns the character.
        :param server_id: The ID of the server the character belongs to.
        :param name: The name of the attribute.
        :param value: The new value of the attribute. If None, the value is left unchanged.
        :param minmax: The new min/max of the attribute. If None, the min/max is left unchanged.
        :return: True if the character has the attribute and it was modified, False otherwise.
        """
        updates = {"value": value, "minmax": minmax}
        updates = {key: new for key, new in updates.items() if new is not None}
        if not updates:
            return False

        set_args = ", ".join(f"'$.' || json_quote(?) || '.{key}', ?" for key in updates)
        params = []
        for new in updates.values():
            params.extend((name, new))
        rows = await self.connection.execute(
            f"""UPDATE characters SET attr=json_set(attr, {set_args})
            WHERE user_id=? AND server_id=? AND json_type(attr, '$.' || json_quote(?)) = 'object'""",
            (
                *params,
                user_id,
                server_id,
                name,
            ),
        )
        await self.connection.commit()
        return rows.rowcount > 0

    async def add_condition(
        self, user_id: int, server_id: int, name: str, effect: str
    ) -> bool:
        """
        This function will add a condition to the character of a user in a server,
        replacing any existing condition with the same name.

        :param user_id: The ID of the user that owns the character.
        :param server_id: The ID of the server the character belongs to.
        :param name: The name of the condition.
        :param effect: The effect of the condition.
        :return: True if the character exists and the condition was added, False otherwise.
        """
        rows = await self.connection.execute(
            "UPDATE characters SET conditions=json_set(conditions, '$.' || json_quote(?), ?) WHERE user_id=? AND server_id=?",
            (
                name,
                effect,
                user_id,
                server_id,
            ),
        )
        await self.connection.commit()
        return rows.rowcount > 0

    async def set_item(
        self, user_id: int, server_id: int, name: str, qty: SheetValue, desc: SheetValue
    ) -> bool:
        """
        This function will add an item to the inventory of the character of a user in a server,
        replacing any existing item with the same name.

        :param user_id: The ID of the user that owns the character.
        :param server_id: The ID of the server the character belongs to.
        :param name: The name of the item.
        :param qty: The quantity of the item.
        :param desc: The description of the item.
        :return: True if the character exists and the item was saved, False otherwise.
        """
        rows = await self.connection.execute(
            "UPDATE characters SET inventory=json_set(inventory, '$.' || json_quote(?), json(?)) WHERE user_id=? AND server_id=?",
            (
                name,
                json.dumps({"qty": qty, "desc": desc}),
                user_id,
                server_id,
            ),
        )
        await self.connection.commit()
        return rows.rowcount > 0

    async def remove_item(self, user_id: int, server_id: int, name: str) -> bool:
        """
        This function will remove an item from the inventory of the character of a user in a server.

        :param user_id: The ID of the user that owns the character.
        :param server_id: The ID of the server the character belongs to.
        :param name: The name of the item.
        :return: True if the character exists, False otherwise.
        """
        rows = await self.connection.execute(
            "UPDATE characters SET inventory=json_remove(inventory, '$.' || json_quote(?)) WHERE user_id=? AND server_id=?",
            (
                name,
                user_id,
                server_id,
            ),
        )
        await self.connection.commit()
        return rows.rowcount > 0

    async def remove_condition(self, user_id: int, server_id: int, name: str) -> bool:
        """
        This function will remove a condition from the character of a user in a server.

        :param user_id: The ID of the user that owns the character.
        :param server_id: The ID of the server the character belongs to.
        :param name: The name of the condition.
        :return: True if the character exists, False otherwise.
        """
        rows = await self.connection.execute(
            "UPDATE characters SET conditions=json_remove(conditions, '$.' || json_quote(?)) WHERE user_id=? AND server_id=?",
            (
                name,
                user_id,
                server_id,
            ),
        )
        await self.connection.commit()
        return rows.rowcount > 0

    async def remove_character(self, user_id: int, server_id: int) -> bool:
        """
        This function will remove the character of a user in a server.

        :param user_id: The ID of the user that owns the character.
        :param server_id: The ID of the server the character belongs to.
        :return: True if a character was removed, False otherwise.
        """
        rows = await self.connection.execute(
            "DELETE FROM characters WHERE user_id=? AND server_id=?",
            (
                user_id,
                server_id,
            ),
        )
        await self.connection.commit()
        return rows.rowcount > 0

    async def register_user(self, user_id: int, alias: str, charname: str) -> None:
        """
        This function will register a user, or replace their alias and character name
        if they are already registered.

        :param user_id: The ID of the user.
        :param alias: The alias of the user.
        :param charname: The name of the user's character.
        """
        await self.connection.execute(
            """INSERT INTO users(user_id, alias, charname) VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET alias=excluded.alias, charname=excluded.charname""",
            (
                user_id,
                alias,
                charname,
            ),
        )
        await self.connection.commit()

    async def save_session_report(
        self,
        server_id: int,
        link: str,
        timecode: str,
        title: str,
        gm_ids: list[int],
        player_ids: list[int],
        additional_links: list[str] | None = None,
    ) -> None:
        """
        This function will save a session report with its participants,
        replacing everything already saved for the same link.

        :param server_id: The ID of the server the session was played in.
        :param link: The link to the report's message.
        :param timecode: The timecode of the session.
        :param title: The title (session code) of the session.
        :param gm_ids: The IDs of the users that ran the session.
        :param player_ids: The IDs of the users that played in the session.
            A GM may be one of them, and is then saved as both GM and player.
        :param additional_links: The links to save with the report, or None for none.
        """
        participants = [(gm_id, "gm") for gm_id in dict.fromkeys(gm_ids)] + [
            (player_id, "player") for player_id in dict.fromkeys(player_ids)
        ]
        try:
            await self.connection.execute(
                """INSERT INTO session_reports(server_id, link, timecode, title, additional_links) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(link) DO UPDATE SET
                    server_id=excluded.server_id, timecode=excluded.timecode, title=excluded.title,
                    additional_links=excluded.additional_links""",
                (
                    server_id,
                    link,
                    timecode,
                    title,
                    json.dumps(additional_links or []),
                ),
            )
            await self.connection.execute(
                "DELETE FROM session_participants WHERE session=?", (link,)
            )
            await self.connection.executemany(
                "INSERT INTO session_participants(session, user, role) VALUES (?, ?, ?)",
                [(link, user_id, role) for user_id, role in participants],
            )
            await self.connection.commit()
        except Exception:
            await self.connection.rollback()
            raise

    async def update_session_report(
        self, link: str, title: str | None = None, timecode: str | None = None
    ) -> dict[str, str] | None:
        """
        This function will change the title and/or timecode of a session report.

        :param link: The link to the report's message.
        :param title: The new title, or None to keep the current one.
        :param timecode: The new timecode, or None to keep the current one.
        :return: The report as {"title": ..., "timecode": ...} before the change, or None if there is no report for the link.
        """
        rows = await self.connection.execute(
            "SELECT title, timecode FROM session_reports WHERE link=?", (link,)
        )
        async with rows as cursor:
            result = await cursor.fetchone()
        if result is None:
            return None
        await self.connection.execute(
            "UPDATE session_reports SET title=COALESCE(?, title), timecode=COALESCE(?, timecode) WHERE link=?",
            (
                title,
                timecode,
                link,
            ),
        )
        await self.connection.commit()
        return {"title": result[0], "timecode": result[1]}

    async def get_session_gms(self, link: str) -> list[str] | None:
        """
        This function will get the GMs of a session report.

        :param link: The link to the report's message.
        :return: The user IDs of the report's GMs, or None if there is no report for the link.
        """
        rows = await self.connection.execute(
            "SELECT 1 FROM session_reports WHERE link=?", (link,)
        )
        async with rows as cursor:
            if await cursor.fetchone() is None:
                return None
        rows = await self.connection.execute(
            "SELECT user FROM session_participants WHERE session=? AND role='gm'", (link,)
        )
        async with rows as cursor:
            return [row[0] for row in await cursor.fetchall()]

    async def delete_session_report(self, link: str) -> bool:
        """
        This function will delete a session report and its participants.

        :param link: The link to the report's message.
        :return: True if a report was deleted, False if there was none for the link.
        """
        try:
            await self.connection.execute(
                "DELETE FROM session_participants WHERE session=?", (link,)
            )
            rows = await self.connection.execute(
                "DELETE FROM session_reports WHERE link=?", (link,)
            )
            await self.connection.commit()
        except Exception:
            await self.connection.rollback()
            raise
        return rows.rowcount > 0

    async def get_play_counts(self, server_id: int) -> list[tuple[str, int]]:
        """
        This function will count the sessions every user has played in as a player in a server.

        :param server_id: The ID of the server to count the sessions of.
        :return: (user ID, session count) for every user that played at least once, most sessions first.
        """
        rows = await self.connection.execute(
            """SELECT participant.user, COUNT(*) AS sessions FROM session_participants AS participant
            JOIN session_reports AS report ON report.link = participant.session
            WHERE participant.role='player' AND report.server_id=?
            GROUP BY participant.user ORDER BY sessions DESC, participant.user""",
            (server_id,),
        )
        async with rows as cursor:
            return [(row[0], row[1]) for row in await cursor.fetchall()]
