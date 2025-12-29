from openai import AsyncOpenAI
from config import (
    OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL,
    WHISPER_API_KEY, WHISPER_BASE_URL
)
import os
import base64

# Client for Chat Completions (Custom LLM or OpenAI)
chat_client = AsyncOpenAI(
    api_key=OPENAI_API_KEY,
    base_url=OPENAI_BASE_URL
)

# Client for Audio Transcription (Whisper)
# Usually standard OpenAI, unless user has a local Whisper service
audio_client = AsyncOpenAI(
    api_key=WHISPER_API_KEY,
    base_url=WHISPER_BASE_URL
)

async def transcribe_audio(file_path: str) -> str:
    """Transcribes audio file using Whisper logic (works if custom endpoint supports it)."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File {file_path} not found")
        
    with open(file_path, "rb") as audio_file:
        transcription = await audio_client.audio.transcriptions.create(
            model="whisper-1",  # Usually standard, but some custom endpoints might require specific naming
            file=audio_file,
            response_format="text"
        )
    return transcription

async def merge_history(current_history: str, new_info: str, date_range: str) -> str:
    """Merges new family history info using the configured model."""
    
    system_prompt = (
        "Ты — профессиональный биограф и писатель. Твоя задача — вести летопись семьи.\n"
        "У тебя есть текущая история семьи (если она пустая, то начинай с нуля) и новая информация от пользователя.\n"
        "Вплети новую информацию в существующий текст, сохраняя хронологический порядок и литературный стиль.\n"
        "Не дублируй факты, если они уже есть, но дополняй детали.\n"
        "Пиши красиво, с душой, как в книге.\n"
        "Выведи ТОЛЬКО обновленный полный текст истории, без вступительных слов."
    )
    
    user_content = f"""
    === ТЕКУЩАЯ ИСТОРИЯ ===
    {current_history if current_history else "(История пока пуста)"}
    
    === НОВАЯ ИНФОРМАЦИЯ ===
    Диапазон событий: {date_range}
    Текст: {new_info}
    """
    
    response = await chat_client.chat.completions.create(
        model=OPENAI_MODEL, 
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]
    )
    
    return response.choices[0].message.content

async def merge_history_multimodal(current_history: str, audio_path: str, date_range: str) -> str:
    """Merges info from AUDIO directly using multimodal model properties."""
    
    with open(audio_path, "rb") as audio_file:
        encoded_string = base64.b64encode(audio_file.read()).decode('utf-8')

    system_prompt = (
        "Ты — профессиональный биограф. Тебе придет аудио с рассказом.\n"
        "Вплети информацию из аудио в текущую историю семьи.\n"
        "Сохраняй стиль и хронологию. Выведи только обновленный текст."
    )
    
    user_content = [
        {
            "type": "text",
            "text": f"=== ТЕКУЩАЯ ИСТОРИЯ ===\n{current_history if current_history else '(Пусто)'}\n\n=== ДАТЫ СОБЫТИЙ ===\n{date_range}\n\n=== АУДИО ИСТОЧНИК ==="
        },
        {
            "type": "input_audio", 
            "input_audio": {
                "data": encoded_string,
                "format": "wav"  # assuming we converted or model accepts wav/ogg mapped
            }
        }
    ]
    
    response = await chat_client.chat.completions.create(
        model=OPENAI_MODEL,
        modalities=["text"],
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]
    )
    
    return response.choices[0].message.content
