from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import FSInputFile
from database.models import (
    get_user, get_family, create_family, create_invitation, 
    add_user_to_family, get_invitation, mark_invitation_used, 
    get_family_members
)
import uuid
import os
import html
from utils.keyboards import get_main_keyboard

router = Router()

async def process_invite(message: types.Message, invite_code: str, user):
    # Check if user is already in a family
    if user.family_id:
         family = await get_family(user.family_id)
         await message.answer(f"⚠️ Вы уже состоите в семье <b>{html.escape(family.name)}</b>! Покиньте её, чтобы вступить в новую (пока не реализовано).", parse_mode="HTML")
         return

    invitation = await get_invitation(invite_code)
    
    if not invitation:
        await message.answer("⚠️ Ссылка приглашения недействительна или устарела.")
        return

    family_id = invitation['family_id']
    await add_user_to_family(user.telegram_id, family_id)
    await mark_invitation_used(invite_code)
    
    family = await get_family(family_id)
    await message.answer(f"✅ Вы успешно присоединились к семье <b>{html.escape(family.name)}</b>! Теперь вы можете дополнять историю.", reply_markup=get_main_keyboard())

@router.message(F.text == "📖 Моя семья")
async def my_family_handler(message: types.Message):
    user = await get_user(message.from_user.id)
    
    if not user.family_id:
        # Предложить создать семью
        kb = [
            [types.InlineKeyboardButton(text="Создать новую семью", callback_data="create_family")]
        ]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=kb)
        await message.answer("Вы пока не состоите ни в одной семье. Хотите создать свою?", reply_markup=keyboard)
        return

    family = await get_family(user.family_id)
    members = await get_family_members(user.family_id)
    
    members_list = "\n".join([f"- {html.escape(m.full_name)}" for m in members])
    
    text = (
        f"🏰 <b>Семья: {html.escape(family.name)}</b>\n\n"
        f"👥 <b>Участники ({len(members)}):</b>\n{members_list}\n\n"
        f"В летописи записано символов: {len(family.full_history_text)}\n"
        "Вы можете пригласить родственников или скачать историю."
    )
    
    kb = [
        [types.InlineKeyboardButton(text="🔗 Пригласить (ссылка)", callback_data="invite_link")],
        [types.InlineKeyboardButton(text="📥 Скачать историю", callback_data="download_history")]
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=kb)
    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

@router.callback_query(F.data == "create_family")
async def create_family_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    user_name = callback.from_user.full_name
    
    # Создаем семью по умолчанию с именем "Семья {Фамилия пользователя}"
    family_name = f"Семья {user_name}"
    family_id = await create_family(family_name)
    await add_user_to_family(user_id, family_id)
    
    # Send a fresh message with keyboard, as we cannot add reply_markup to an executed callback edition if it was inline (sort of, but better to send fresh)
    # Actually, we can delete the inline message and send a new one, or just edit text.
    # Reply keyboards cannot be sent via edit_text of an inline message essentially (it's attached to message).
    # So we should answer with a new message.
    await callback.message.delete()
    await callback.message.answer(f"✅ Семья <b>{html.escape(family_name)}</b> создана! Теперь вы можете добавлять истории.", parse_mode="HTML", reply_markup=get_main_keyboard())

@router.callback_query(F.data == "invite_link")
async def invite_link_callback(callback: types.CallbackQuery):
    user = await get_user(callback.from_user.id)
    if not user.family_id:
        return
    
    code = str(uuid.uuid4())
    await create_invitation(code, user.family_id)
    
    bot_username = (await callback.bot.get_me()).username
    link = f"https://t.me/{bot_username}?start={code}"
    
    await callback.message.answer(
        "🎫 <b>Одноразовая ссылка-приглашение</b>\n\n"
        f"{link}\n\n"
        "Отправьте эту ссылку члену семьи. Она сработает только один раз.",
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "download_history")
async def download_history_callback(callback: types.CallbackQuery):
    user = await get_user(callback.from_user.id)
    if not user.family_id:
        return

    family = await get_family(user.family_id)
    
    filename = f"history_{family.id}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"История семьи: {family.name}\n\n")
        f.write(family.full_history_text)
    
    file = FSInputFile(filename)
    await callback.message.answer_document(file, caption="📜 Полная история вашей семьи")
    
    os.remove(filename) # Cleanup
    await callback.answer()
