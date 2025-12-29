import aiosqlite
import os

DB_NAME = "history_tree.db"

async def get_db():
    async with aiosqlite.connect(DB_NAME) as db:
        yield db

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # Families
        await db.execute('''
            CREATE TABLE IF NOT EXISTS families (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                full_history_text TEXT DEFAULT "",
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Users
        await db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE,
                full_name TEXT,
                family_id INTEGER,
                FOREIGN KEY(family_id) REFERENCES families(id)
            )
        ''')
        
        # Invitations
        await db.execute('''
            CREATE TABLE IF NOT EXISTS invitations (
                code TEXT PRIMARY KEY,
                family_id INTEGER,
                is_used BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(family_id) REFERENCES families(id)
            )
        ''')
        await db.commit()
