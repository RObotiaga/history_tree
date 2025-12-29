from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from database.models import get_user, get_family, update_family_history
from services.ai_service import transcribe_audio, merge_history, merge_history_multimodal
from utils.states import StoryStates
from config import USE_MULTIMODAL
import os
import asyncio
import html

router = Router()

@router.message(F.text == "✍️ Добавить историю")
async def start_add_story(message: types.Message, state: FSMContext):
    user = await get_user(message.from_user.id)
    if not user.family_id:
        await message.answer("Сначала создайте семью или вступите в неё через меню '📖 Моя семья'.")
        return

    await state.clear()
    await message.answer("🎙 Отправьте голосовое сообщение или текст с вашей историей.")
    await state.set_state(StoryStates.waiting_for_content)

@router.message(StoryStates.waiting_for_content, F.content_type.in_({'voice', 'text'}))
async def process_content(message: types.Message, state: FSMContext):
    if message.voice:
        file_id = message.voice.file_id
        file = await message.bot.get_file(file_id)
        # We save as wav to be safe (though get_file path is usually .oga/.ogg)
        # But for direct audio we keep original or save generic
        file_path = f"voice_{file_id}.ogg"
        await message.bot.download_file(file.file_path, file_path)

        if USE_MULTIMODAL:
             status_msg = await message.answer("🎧 Аудио получено. Отправлю его модели напрямую вместе с датами.")
             # Save file path for later
             await state.update_data(audio_path=file_path)
             await state.update_data(is_audio=True)
             text = "(Аудио будет обработано напрямую)"
        else:
            status_msg = await message.answer("🎧 Слушаю и расшифровываю...")
            try:
                text = await transcribe_audio(file_path)
                os.remove(file_path)
                await status_msg.edit_text(f"📝 <b>Распознанный текст:</b>\n\n{html.escape(text)}", parse_mode="HTML")
            except Exception as e:
                await status_msg.edit_text("❌ Ошибка при распознавании, попробуйте отправить текстовым сообщением.")
                os.remove(file_path) if os.path.exists(file_path) else None
                return
            await state.update_data(is_audio=False)
    else:
        text = message.text
        await state.update_data(is_audio=False)

    if not (USE_MULTIMODAL and message.voice):
         await state.update_data(new_story=text)
    
    await message.answer("📅 Теперь укажите примерный диапазон дат этих событий (например: '1995-1998' или 'лето 2005').")
    await state.set_state(StoryStates.waiting_for_date_range)

@router.message(StoryStates.waiting_for_date_range)
async def process_date_range(message: types.Message, state: FSMContext):
    date_range = message.text
    data = await state.get_data()
    
    user = await get_user(message.from_user.id)
    family = await get_family(user.family_id)
    
    status_msg = await message.answer("🤖 Искусственный интеллект вплетает вашу историю в летопись семьи... Это может занять минуту.")
    
    try:
        if data.get('is_audio', False) and USE_MULTIMODAL:
            audio_path = data['audio_path']
            updated_history = await merge_history_multimodal(family.full_history_text, audio_path, date_range)
            # Clean up
            if os.path.exists(audio_path):
                os.remove(audio_path)
        else:
            new_story = data['new_story']
            updated_history = await merge_history(family.full_history_text, new_story, date_range)
            
        await state.update_data(updated_history=updated_history)
        
        # Разбить длинное сообщение если нужно, но пока просто отправляем
        if len(updated_history) > 4000:
             preview = updated_history[:4000] + "..."
        else:
             preview = updated_history

        await status_msg.delete()
        await message.answer(f"📜 <b>Обновленная летопись (предпросмотр):</b>\n\n{html.escape(preview)}", parse_mode="HTML")
        
        kb = [
            [types.InlineKeyboardButton(text="✅ Сохранить", callback_data="save_story")],
            [types.InlineKeyboardButton(text="✏️ Попросить исправить", callback_data="fix_story")]
        ]
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=kb)
        await message.answer("Все верно? Или хотите что-то поправить?", reply_markup=keyboard)
        await state.set_state(StoryStates.review)
        
    except Exception as e:
        await message.answer(f"❌ Произошла ошибка при обработке: {e}")
        await state.clear()

@router.callback_query(StoryStates.review, F.data == "save_story")
async def save_story_handler(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    updated_history = data['updated_history']
    
    user = await get_user(callback.from_user.id)
    await update_family_history(user.family_id, updated_history)
    
    await callback.message.edit_text("✅ История успешно сохранена и добавлена в семейный архив!")
    await state.clear()

@router.callback_query(StoryStates.review, F.data == "fix_story")
async def fix_story_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("✍️ Напишите, что именно нужно исправить (какие факты добавить или убрать).")
    await state.set_state(StoryStates.correction)

@router.message(StoryStates.correction)
async def process_correction(message: types.Message, state: FSMContext):
    correction_text = message.text
    data = await state.get_data()
    # Тут можно было бы отправить контекст на переделку, но для простоты
    # Мы просто добавим корректировку к "новой истории" и попросим перегенерировать.
    # Но правильнее будет отправить: Текущий драфт + Корректировка -> Новый драфт.
    # Реализуем упрощенно: перезапускаем merge, но `new_info` = `new_info` + `correction`
    
    original_new_story = data['new_story']
    combined_story_request = f"{original_new_story}\n\n(Исправление пользователя: {correction_text})"
    
    # Рекурсивно вызываем логику процессинга (немного копипасты, но для MVP пойдет)
    # Лучше вынести в функцию, но пока так
    user = await get_user(message.from_user.id)
    family = await get_family(user.family_id)
    
    status_msg = await message.answer("🤖 Переписываю историю с учетом правок...")
    updated_history = await merge_history(family.full_history_text, combined_story_request, "см. текст")
    
    await state.update_data(updated_history=updated_history)
    
    await status_msg.delete()
    if len(updated_history) > 4000:
         preview = updated_history[:4000] + "..."
    else:
         preview = updated_history
         
    await message.answer(f"📜 <b>Обновленная летопись (версия 2):</b>\n\n{html.escape(preview)}", parse_mode="HTML")
    
    kb = [
        [types.InlineKeyboardButton(text="✅ Сохранить", callback_data="save_story")],
        [types.InlineKeyboardButton(text="✏️ Попросить исправить", callback_data="fix_story")]
    ]
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=kb)
    await message.answer("Теперь все верно?", reply_markup=keyboard)
    await state.set_state(StoryStates.review)
