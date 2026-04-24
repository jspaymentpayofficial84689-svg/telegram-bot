import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ParseMode
import aiosqlite

BOT_TOKEN = "8738941494:AAHj4sTrw-OH6yjNlZIfjwfpNoJTdZ8kzIU"
bot = Bot(token=8738941494:AAHj4sTrw-OH6yjNlZIfjwfpNoJTdZ8kzIU, parse_mode=ParseMode.HTML)
dp = Dispatcher()

# ---------- DATABASE ----------
async def init_db():
    async with aiosqlite.connect("db.sqlite") as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, balance REAL DEFAULT 0)")
        await db.execute("CREATE TABLE IF NOT EXISTS stock(game TEXT, duration TEXT, key TEXT)")
        await db.execute("CREATE TABLE IF NOT EXISTS prices(game TEXT, duration TEXT, price REAL)")
        await db.commit()

# ---------- MENU ----------
def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Buy 1 Day Key", callback_data="buy_1"),
         InlineKeyboardButton(text="Buy 7 Day Key", callback_data="buy_7")],
        [InlineKeyboardButton(text="Buy 15 Day Key", callback_data="buy_15"),
         InlineKeyboardButton(text="Buy 30 Day Key", callback_data="buy_30")],
        [InlineKeyboardButton(text="Check Balance", callback_data="balance"),
         InlineKeyboardButton(text="Deposit Money", callback_data="deposit")],
        [InlineKeyboardButton(text="Check Stock", callback_data="stock"),
         InlineKeyboardButton(text="Check Price", callback_data="price")]
    ])

# ---------- START ----------
@dp.message(F.text == "/start")
async def start(msg: types.Message):
    async with aiosqlite.connect("db.sqlite") as db:
        await db.execute("INSERT OR IGNORE INTO users(user_id) VALUES(?)", (msg.from_user.id,))
        await db.commit()

    await msg.answer(
        "🥰 <b>Welcome to ( KOS ) Key Shop</b>\n"
        "🎮 Get Your Game Keys instantly\n"
        "💰 Best Prices Guaranteed\n"
        "🔑 Fast & Secure Delivery\n"
        "👇 Please Choose an option Below:",
        reply_markup=main_menu()
    )

# ---------- BUY ----------
@dp.callback_query(F.data.startswith("buy_"))
async def buy(cb: types.CallbackQuery):
    duration_map = {
        "1": "1 Day", "7": "7 Day",
        "15": "15 Day", "30": "30 Day"
    }
    d = cb.data.split("_")[1]
    duration = duration_map[d]

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="8 Ball Pool", callback_data=f"game|{duration}|8 Ball Pool"),
         InlineKeyboardButton(text="Carrom Pool", callback_data=f"game|{duration}|Carrom Pool")],
        [InlineKeyboardButton(text="Free Fire", callback_data=f"game|{duration}|Free Fire")],
        [InlineKeyboardButton(text="❌ Cancel", callback_data="cancel")]
    ])
    await cb.message.edit_text("🎮 Please Choose A Game:", reply_markup=kb)

# ---------- GAME SELECT ----------
@dp.callback_query(F.data.startswith("game|"))
async def game(cb: types.CallbackQuery):
    _, duration, game = cb.data.split("|")

    async with aiosqlite.connect("db.sqlite") as db:
        cur = await db.execute("SELECT price FROM prices WHERE game=? AND duration=?", (game, duration))
        row = await cur.fetchone()
        price = row[0] if row else 0

        cur = await db.execute("SELECT balance FROM users WHERE user_id=?", (cb.from_user.id,))
        bal = (await cur.fetchone())[0]

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Confirm", callback_data=f"confirm|{game}|{duration}")],
        [InlineKeyboardButton(text="❌ Cancel", callback_data="cancel")]
    ])

    await cb.message.edit_text(
        f"🎮 Game: {game}\n⏳ Duration: {duration}\n💰 Price: ₹{price}\n💳 Balance: ₹{bal}\n\n👇 Confirm?",
        reply_markup=kb
    )

# ---------- CONFIRM ----------
@dp.callback_query(F.data.startswith("confirm|"))
async def confirm(cb: types.CallbackQuery):
    _, game, duration = cb.data.split("|")

    async with aiosqlite.connect("db.sqlite") as db:
        cur = await db.execute("SELECT price FROM prices WHERE game=? AND duration=?", (game, duration))
        price = (await cur.fetchone())[0]

        cur = await db.execute("SELECT balance FROM users WHERE user_id=?", (cb.from_user.id,))
        bal = (await cur.fetchone())[0]

        if bal < price:
            await cb.message.edit_text("❌ Payment Failed\n\n⚠️ Insufficient Balance.")
            return

        cur = await db.execute("SELECT key FROM stock WHERE game=? AND duration=? LIMIT 1", (game, duration))
        row = await cur.fetchone()

        if not row:
            await cb.message.edit_text("❌ Out of Stock")
            return

        key = row[0]
        await db.execute("DELETE FROM stock WHERE key=?", (key,))
        await db.execute("UPDATE users SET balance=balance-? WHERE user_id=?", (price, cb.from_user.id))
        await db.commit()

    await cb.message.edit_text(f"✅ Success\n\n🔑 Key:\n<code>{key}</code>")

# ---------- BALANCE ----------
@dp.callback_query(F.data == "balance")
async def balance(cb: types.CallbackQuery):
    async with aiosqlite.connect("db.sqlite") as db:
        cur = await db.execute("SELECT balance FROM users WHERE user_id=?", (cb.from_user.id,))
        bal = (await cur.fetchone())[0]

    await cb.message.answer(f"👤 User ID: {cb.from_user.id}\n💰 Balance: ₹{bal}")

# ---------- DEPOSIT ----------
@dp.callback_query(F.data == "deposit")
async def deposit(cb: types.CallbackQuery):
    await cb.message.answer("Scan QR & send screenshot.\nAdmin will verify.")

# ---------- STOCK ----------
@dp.callback_query(F.data == "stock")
async def stock(cb: types.CallbackQuery):
    text = "📦 Stock Overview\n\n"
    async with aiosqlite.connect("db.sqlite") as db:
        for g in ["8 Ball Pool", "Carrom Pool", "Free Fire"]:
            text += f"\n🎮 {g}\n"
            for d in ["1 Day","7 Day","15 Day","30 Day"]:
                cur = await db.execute("SELECT COUNT(*) FROM stock WHERE game=? AND duration=?", (g, d))
                count = (await cur.fetchone())[0]
                text += f"{d}: {count}\n"

    await cb.message.answer(text)

# ---------- PRICE ----------
@dp.callback_query(F.data == "price")
async def price(cb: types.CallbackQuery):
    text = "📋 Price List\n\n"
    async with aiosqlite.connect("db.sqlite") as db:
        for g in ["8 Ball Pool", "Carrom Pool", "Free Fire"]:
            text += f"\n🎮 {g}\n"
            for d in ["1 Day","7 Day","15 Day","30 Day"]:
                cur = await db.execute("SELECT price FROM prices WHERE game=? AND duration=?", (g, d))
                row = await cur.fetchone()
                price = row[0] if row else 0
                text += f"{d}: ₹{price}\n"

    await cb.message.answer(text)

# ---------- RUN ----------
async def main():
    await init_db()
    await dp.start_polling(bot)

asyncio.run(main())
