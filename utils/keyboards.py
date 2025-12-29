from aiogram import types

def get_main_keyboard():
    kb = [
        [types.KeyboardButton(text="📖 Моя семья"), types.KeyboardButton(text="✍️ Добавить историю")],
        [types.KeyboardButton(text="ℹ️ Инструкция")]
    ]
    return types.ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
