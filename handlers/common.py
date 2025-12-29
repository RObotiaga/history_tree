from aiogram import Router, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from database.models import get_user, create_user, get_invitation, mark_invitation_used, add_user_to_family
from .family import process_invite
from utils.keyboards import get_main_keyboard

router = Router()

@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    telegram_id = message.from_user.id
    full_name = message.from_user.full_name
    
    user = await get_user(telegram_id)
    if not user:
        await create_user(telegram_id, full_name)
        user = await get_user(telegram_id)
    
    # Check for invite code
    args = message.text.split()
    if len(args) > 1:
        invite_code = args[1]
        await process_invite(message, invite_code, user)
        return

    text = (
        f"Привет, {full_name}! Я бот-биограф вашей семьи.\n\n"
        "Я помогу схранить и объединить воспоминания всех членов семьи в единую красивую летопись.\n\n"
        "Доступные команды:\n"
        "/menu - Главное меню\n"
        "/help - Инструкция"
    )
    
    # Simple keyboard
    keyboard = get_main_keyboard()
    
    await message.answer(text, reply_markup=keyboard)

@router.message(Command("help"))
@router.message(F.text == "ℹ️ Инструкция")
async def cmd_help(message: types.Message):
    text = (
        "📜 <b>Инструкция</b>\n\n"
        "1. <b>Создание семьи</b>: Если вы первый в семье, просто начните добавлять историю. Вы станете основателем.\n"
        "2. <b>Приглашение родных</b>: В меню 'Моя семья' можно получить ссылку для приглашения. Отправьте её родным.\n"
        "3. <b>Добавление историй</b>: Нажмите 'Добавить историю', отправьте голосовое сообщение или текст. Укажите примерные даты.\n"
        "4. <b>Магия AI</b>: Я обработаю ваш рассказ и вплету его в общую книгу семьи.\n"
        "5. <b>Бэкап</b>: Администратор может скачать всю историю файлом."
    )
    await message.answer(text, parse_mode="HTML")

@router.message(Command("menu"))
async def cmd_menu(message: types.Message):
    keyboard = get_main_keyboard()
    await message.answer("Главное меню", reply_markup=keyboard)
