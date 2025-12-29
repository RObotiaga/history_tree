import aiosqlite
from dataclasses import dataclass
from typing import Optional
from .db import DB_NAME

@dataclass
class User:
    id: int
    telegram_id: int
    full_name: str
    family_id: Optional[int]

@dataclass
class Family:
    id: int
    name: str
    full_history_text: str

async def get_user(telegram_id: int) -> Optional[User]:
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return User(id=row['id'], telegram_id=row['telegram_id'], full_name=row['full_name'], family_id=row['family_id'])
            return None

async def create_user(telegram_id: int, full_name: str, family_id: Optional[int] = None):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT INTO users (telegram_id, full_name, family_id) VALUES (?, ?, ?)", 
                         (telegram_id, full_name, family_id))
        await db.commit()

async def create_family(name: str) -> int:
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("INSERT INTO families (name) VALUES (?)", (name,))
        await db.commit()
        return cursor.lastrowid

async def get_family(family_id: int) -> Optional[Family]:
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM families WHERE id = ?", (family_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return Family(id=row['id'], name=row['name'], full_history_text=row['full_history_text'])
    return None

async def update_family_history(family_id: int, text: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE families SET full_history_text = ? WHERE id = ?", (text, family_id))
        await db.commit()

async def create_invitation(code: str, family_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT INTO invitations (code, family_id) VALUES (?, ?)", (code, family_id))
        await db.commit()

async def get_invitation(code: str):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM invitations WHERE code = ? AND is_used = 0", (code,)) as cursor:
            row = await cursor.fetchone()
            return row

async def mark_invitation_used(code: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE invitations SET is_used = 1 WHERE code = ?", (code,))
        await db.commit()

async def add_user_to_family(telegram_id: int, family_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE users SET family_id = ? WHERE telegram_id = ?", (family_id, telegram_id))
        await db.commit()

async def get_family_members(family_id: int) -> list[User]:
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE family_id = ?", (family_id,)) as cursor:
            rows = await cursor.fetchall()
            return [
                User(id=row['id'], telegram_id=row['telegram_id'], full_name=row['full_name'], family_id=row['family_id'])
                for row in rows
            ]
