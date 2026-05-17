import asyncio
import os
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from groq import AsyncGroq

load_dotenv()

bot = Bot(token=os.getenv("TELEGRAM_BOT_TOKEN"))
dp = Dispatcher()

client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

user_modes = {}
user_histories = {}

MODES = {
    "assistant": "Ты полезный, дружелюбный и лаконичный помощник.",
    "crypto": "Ты эксперт по криптовалюте. Анализируй рынок, давай актуальную информацию.",
    "coding": "Ты senior разработчик. Пиши чистый, хорошо прокомментированный код."
}

# Главное меню
def main_menu():
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("💬 Обычный чат"))
    keyboard.add(KeyboardButton("₿ Крипто-режим"))
    keyboard.add(KeyboardButton("💻 Кодинг-режим"))
    keyboard.add(KeyboardButton("🗑 Очистить историю"))
    return keyboard

@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "✅ <b>AI Бот на Groq готов к работе!</b>\n\n"
        "Выбери режим ниже 👇",
        reply_markup=main_menu(),
        parse_mode="HTML"
    )

@dp.message(lambda m: m.text in ["💬 Обычный чат", "₿ Крипто-режим", "💻 Кодинг-режим"])
async def set_mode_keyboard(message: types.Message):
    mode_map = {
        "💬 Обычный чат": "assistant",
        "₿ Крипто-режим": "crypto",
        "💻 Кодинг-режим": "coding"
    }
    mode = mode_map[message.text]
    user_modes[message.from_user.id] = mode
    
    await message.answer(f"✅ <b>Режим «{message.text}» включён</b>", 
                        parse_mode="HTML")

@dp.message(lambda m: m.text == "🗑 Очистить историю")
async def clear_history(message: types.Message):
    user_id = message.from_user.id
    if user_id in user_histories:
        user_histories[user_id].clear()
    await message.answer("🗑 История разговора очищена")

@dp.message()
async def handle_message(message: types.Message):
    user_id = message.from_user.id
    mode = user_modes.get(user_id, "assistant")
    
    if user_id not in user_histories:
        user_histories[user_id] = [{"role": "system", "content": MODES[mode]}]
    
    user_histories[user_id].append({"role": "user", "content": message.text})
    
    try:
        await message.answer("⏳ Думаю...")
        
        completion = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=user_histories[user_id],
            temperature=0.7,
            max_tokens=1000,
        )
        
        reply = completion.choices[0].message.content
        await message.answer(reply, parse_mode="Markdown")
        
        user_histories[user_id].append({"role": "assistant", "content": reply})
        
        # Ограничиваем историю
        if len(user_histories[user_id]) > 22:
            user_histories[user_id] = user_histories[user_id][-22:]
            
    except Exception as e:
        await message.answer(f"❌ Произошла ошибка: {str(e)[:200]}")

async def main():
    print("🤖 Улучшенный бот с меню запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
