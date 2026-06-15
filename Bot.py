import random
import json
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils import executor
from aiogram.contrib.middlewares.logging import LoggingMiddleware
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup

# 👇 СЮДА ВСТАВЬТЕ ВАШ ТОКЕН (получите в ШАГЕ 5)
BOT_TOKEN = "8795465416:AAGoYjSOdDFOfIL8bMJhgEAvYExyupdj4Vk"

class TrainingState(StatesGroup):
    waiting_for_answer = State()

with open("accents.json", "r", encoding="utf-8") as f:
    ACCENTS = json.load(f)

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)
dp.middleware.setup(LoggingMiddleware())

user_stats = {}

@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("🎯 Начать тренировку"), KeyboardButton("📊 Статистика"))
    await message.answer(
        "📚 *Бот для подготовки к заданию №4 ЕГЭ по русскому языку*\n\n"
        f"📖 В базе {len(ACCENTS)} слов из орфоэпического списка 2026\n\n"
        "Я показываю слово и варианты ударений. Выберите правильный!\n\n"
        "Нажмите «Начать тренировку»",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )

@dp.message_handler(lambda msg: msg.text == "🎯 Начать тренировку")
async def new_question(message: types.Message, state: FSMContext):
    await send_question(message.chat.id, state)

@dp.message_handler(lambda msg: msg.text == "📊 Статистика")
async def show_stats(message: types.Message):
    user_id = message.from_user.id
    stats = user_stats.get(user_id, {"correct": 0, "total": 0})
    if stats["total"] > 0:
        percent = (stats["correct"] / stats["total"]) * 100
        await message.answer(
            f"📊 *Ваша статистика*\n\n"
            f"✅ Правильно: {stats['correct']}\n"
            f"❌ Неправильно: {stats['total'] - stats['correct']}\n"
            f"📈 Точность: {percent:.1f}%",
            parse_mode="Markdown"
        )
    else:
        await message.answer("📊 Пока нет попыток. Начните тренировку!")

@dp.callback_query_handler(lambda c: c.data.startswith("answer_"), state=TrainingState.waiting_for_answer)
async def check_answer(callback_query: types.CallbackQuery, state: FSMContext):
    user_answer = callback_query.data.replace("answer_", "")
    
    async with state.proxy() as data:
        word = data.get('word')
        correct = data.get('correct')
    
    user_id = callback_query.from_user.id
    if user_id not in user_stats:
        user_stats[user_id] = {"correct": 0, "total": 0}
    
    if user_answer == correct:
        await callback_query.answer("✅ Правильно!", show_alert=True)
        await callback_query.message.edit_text(
            f"✅ *Верно!*\nСлово «{word}» → ударение *{correct}*",
            parse_mode="Markdown"
        )
        user_stats[user_id]["correct"] += 1
    else:
        await callback_query.answer(f"❌ Неправильно! Правильно: {correct}", show_alert=True)
        await callback_query.message.edit_text(
            f"❌ *Неправильно*\nСлово «{word}» → правильное ударение *{correct}*\n"
            f"Вы выбрали: {user_answer}",
            parse_mode="Markdown"
        )
    
    user_stats[user_id]["total"] += 1
    
    await send_question(callback_query.message.chat.id, state)

async def send_question(chat_id, state: FSMContext):
    # РАНДОМНЫЙ ВЫБОР СЛОВА
    word = random.choice(list(ACCENTS.keys()))
    correct = ACCENTS[word][-1]
    variants = ACCENTS[word].copy()
    random.shuffle(variants)
    
    async with state.proxy() as data:
        data['word'] = word
        data['correct'] = correct
    
    keyboard = InlineKeyboardMarkup(row_width=1)
    for v in variants:
        keyboard.add(InlineKeyboardButton(v, callback_data=f"answer_{v}"))
    
    await bot.send_message(
        chat_id,
        f"🔊 *Поставьте ударение в слове:*\n\n📖 *{word.upper()}*\n\nВыберите вариант:",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
    await state.set_state(TrainingState.waiting_for_answer.state)

if __name__ == "__main__":
    print(f"✅ Бот запущен! В базе {len(ACCENTS)} слов")
    executor.start_polling(dp, skip_updates=True)