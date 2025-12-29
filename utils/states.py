from aiogram.fsm.state import State, StatesGroup

class StoryStates(StatesGroup):
    waiting_for_content = State()  # Ожидание текста или голосового
    waiting_for_date_range = State()  # Ожидание диапазона дат
    processing = State()  # Обработка AI (обычно не ждем тут ввода, но как маркер)
    review = State()  # Просмотр результата
    correction = State()  # Ожидание исправления

class FamilyStates(StatesGroup):
    joining = State() # В процессе вступления (если нужно будет)
