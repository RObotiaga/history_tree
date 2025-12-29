from decouple import config

BOT_TOKEN = config('BOT_TOKEN')
OPENAI_API_KEY = config('OPENAI_API_KEY')
OPENAI_BASE_URL = config('OPENAI_BASE_URL', default=None)
OPENAI_MODEL = config('OPENAI_MODEL', default='gpt-4o')

# Whisper defaults to OpenAI if not set, or reuses MAIN key if base url is standard
WHISPER_API_KEY = config('WHISPER_API_KEY', default=OPENAI_API_KEY)
WHISPER_BASE_URL = config('WHISPER_BASE_URL', default=None)
USE_MULTIMODAL = config('USE_MULTIMODAL', default=False, cast=bool)
ADMIN_ID = config('ADMIN_ID', default=None, cast=int)
