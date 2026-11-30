import asyncio
import json
import os
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from aiohttp import web

TOKEN = "9043468583:AAEIw_j6peM99yTtR9PMXLO5sySOmaJJdzQ"
BAZA_KANAL_ID = -1006078257687
ADMIN_ID = 6239550580

bot = Bot(token=TOKEN)
dp = Dispatcher()
DB_FILE = "baza.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"kinolar": {}, "users": [], "kanallar": []}

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

db = load_db()

admin_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="➕ Kino qo'shish"), KeyboardButton(text="🗑 Kino o'chirish")], [KeyboardButton(text="📊 Status"), KeyboardButton(text="📢 Majburiy obuna")]], resize_keyboard=True)
obuna_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="➕ Kanal/Tarmoq qo'shish"), KeyboardButton(text="🗑 Barchasini o'chirish")], [KeyboardButton(text="🔙 Orqaga")]], resize_keyboard=True)
cancel_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="❌ Bekor qilish")]], resize_keyboard=True)

class KinoQoshish(StatesGroup):
    kod = State()
    video = State()
    tavsif = State()

class KinoOchirish(StatesGroup):
    kod = State()

class ObunaQoshish(StatesGroup):
    nomi = State()
    link = State()
    tg_id = State()

async def check_subs(user_id):
    if user_id == ADMIN_ID or not db["kanallar"]:
        return True, None
    tugmalar = []
    azo_emas = False
    for ch in db["kanallar"]:
        if ch["tg_id"] != "0":
            try:
                member = await bot.get_chat_member(chat_id=int(ch["tg_id"]), user_id=user_id)
                if member.status in ["left", "kicked"]:
                    azo_emas = True
            except:
                pass
        tugmalar.append([InlineKeyboardButton(text=f"➕ {ch['nomi']}", url=ch["link"])])
    if azo_emas:
        tugmalar.append([InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="check_sub")])
        return False, InlineKeyboardMarkup(inline_keyboard=tugmalar)
    return True, None

@dp.message(F.text.in_(["❌ Bekor qilish", "🔙 Orqaga"]), F.from_user.id == ADMIN_ID)
async def back_handler(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Asosiy admin menyu:", reply_markup=admin_kb)

@dp.message(CommandStart())
async def start_cmd(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    if user_id not in db["users"]:
        db["users"].append(user_id)
        save_db(db)
    if user_id == ADMIN_ID:
        await message.answer("Admin panelga xush kelibsiz:", reply_markup=admin_kb)
    else:
        is_sub, markup = await check_subs(user_id)
        if not is_sub:
            await message.answer("❗️ Botdan foydalanish uchun quyidagi sahifalarga obuna bo'ling:", reply_markup=markup)
            return
        await message.answer("🎬 Kino kodini yuboring:", reply_markup=ReplyKeyboardRemove())

@dp.callback_query(F.data == "check_sub")
async def verify_sub_callback(call: types.CallbackQuery):
    is_sub, markup = await check_subs(call.from_user.id)
    if is_sub:
        await call.message.delete()
        await call.message.answer("✅ Obuna tasdiqlandi!\n\n🎬 Kino kodini yuboring:")
    else:
        await call.answer("❌ Hali barcha Telegram kanallarga obuna bo'lmadingiz!", show_alert=True)

@dp.message(F.text == "➕ Kino qo'shish", F.from_user.id == ADMIN_ID)
async def add_movie_start(message: types.Message, state: FSMContext):
    await state.set_state(KinoQoshish.kod)
    await message.answer("1️⃣ Kino kodini kiriting (masalan: 1):", reply_markup=cancel_kb)

@dp.message(KinoQoshish.kod, F.from_user.id == ADMIN_ID)
async def add_movie_code(message: types.Message, state: FSMContext):
    kod = message.text.strip()
    if kod in db["kinolar"]:
        await message.answer("⚠️ Bu kod band! Boshqa son kiriting:")
        return
    await state.update_data(kod=kod)
    await state.set_state(KinoQoshish.video)
    await message.answer("2️⃣ Endi kinoni (video fayl) yuboring:")

@dp.message(KinoQoshish.video, F.video, F.from_user.id == ADMIN_ID)
async def add_movie_video(message: types.Message, state: FSMContext):
    sent_msg = await bot.send_video(chat_id=BAZA_KANAL_ID, video=message.video.file_id)
    await state.update_data(post_id=sent_msg.message_id)
    await state.set_state(KinoQoshish.tavsif)
    await message.answer("3️⃣ Endi kino tavsifini yozing:")

@dp.message(KinoQoshish.tavsif, F.text, F.from_user.id == ADMIN_ID)
async def add_movie_desc(message: types.Message, state: FSMContext):
    data = await state.get_data()
    kod, post_id, tavsif = data["kod"], data["post_id"], message.text
    db["kinolar"][kod] = {"post_id": post_id, "tavsif": tavsif}
    save_db(db)
    try:
        await bot.edit_message_caption(chat_id=BAZA_KANAL_ID, message_id=post_id, caption=f"🎬 Kod: {kod}\n\n{tavsif}")
    except:
        pass
    await state.clear()
    await message.answer(f"✅ Kino qo'shildi! Kod: <b>{kod}</b>", parse_mode="HTML", reply_markup=admin_kb)

@dp.message(F.text == "🗑 Kino o'chirish", F.from_user.id == ADMIN_ID)
async def del_movie_start(message: types.Message, state: FSMContext):
    await state.set_state(KinoOchirish.kod)
    await message.answer("O'chirmoqchi bo'lgan kino kodini yozing:", reply_markup=cancel_kb)

@dp.message(KinoOchirish.kod, F.text, F.from_user.id == ADMIN_ID)
async def del_movie_finish(message: types.Message, state: FSMContext):
    kod = message.text.strip()
    if kod in db["kinolar"]:
        try:
            await bot.delete_message(chat_id=BAZA_KANAL_ID, message_id=db["kinolar"][kod]["post_id"])
        except:
            pass
        del db["kinolar"][kod]
        save_db(db)
        await message.answer(f"🗑 <b>{kod}</b>-kodli kino o'chirildi!", parse_mode="HTML", reply_markup=admin_kb)
    else:
        await message.answer("❌ Bunday kodli kino topilmadi.", reply_markup=admin_kb)
    await state.clear()

@dp.message(F.text == "📊 Status", F.from_user.id == ADMIN_ID)
async def status_cmd(message: types.Message):
    await message.answer(f"📊 <b>Bot statistikasi:</b>\n\n👤 Foydalanuvchilar: <b>{len(db['users'])} ta</b>\n🎬 Kinolar soni: <b>{len(db['kinolar'])} ta</b>\n📢 Majburiy obunalar: <b>{len(db['kanallar'])} ta</b>", parse_mode="HTML")

@dp.message(F.text == "📢 Majburiy obuna", F.from_user.id == ADMIN_ID)
async def sub_menu(message: types.Message):
    matn = "📢 <b>Ulangan kanallar va tarmoqlar:</b>\n\n"
    if not db["kanallar"]:
        matn += "Hozircha hech narsa qo'shilmagan."
    else:
        for i, ch in enumerate(db["kanallar"], 1):
            matn += f"{i}. {ch['nomi']} — {ch['link']}\n"
    await message.answer(matn, parse_mode="HTML", reply_markup=obuna_kb, disable_web_page_preview=True)

@dp.message(F.text == "➕ Kanal/Tarmoq qo'shish", F.from_user.id == ADMIN_ID)
async def add_sub_start(message: types.Message, state: FSMContext):
    await state.set_state(ObunaQoshish.nomi)
    await message.answer("1️⃣ Tugmada ko'rinadigan nomni yozing (masalan: Telegram kanal yoki Instagram):", reply_markup=cancel_kb)

@dp.message(ObunaQoshish.nomi, F.text, F.from_user.id == ADMIN_ID)
async def add_sub_name(message: types.Message, state: FSMContext):
    await state.update_data(nomi=message.text.strip())
    await state.set_state(ObunaQoshish.link)
    await message.answer("2️⃣ Endi havolani (link) yuboring (masalan: https://instagram.com... yoki https://t.me...):")

@dp.message(ObunaQoshish.link, F.text, F.from_user.id == ADMIN_ID)
async def add_sub_link(message: types.Message, state: FSMContext):
    await state.update_data(link=message.text.strip())
    await state.set_state(ObunaQoshish.tg_id)
    await message.answer("3️⃣ Agar bu <b>Telegram kanal</b> bo'lsa, uning ID raqamini yozing (masalan: -100123456789).\n\n❗️ Agar <b>Instagram</b> yoki <b>YouTube</b> bo'lsa, shunchaki <b>0</b> deb yozing:", parse_mode="HTML")

@dp.message(ObunaQoshish.tg_id, F.text, F.from_user.id == ADMIN_ID)
async def add_sub_finish(message: types.Message, state: FSMContext):
    data = await state.get_data()
    db["kanallar"].append({"nomi": data["nomi"], "link": data["link"], "tg_id": message.text.strip()})
    save_db(db)
    await state.clear()
    await message.answer("✅ Majburiy obunaga muvaffaqiyatli qo'shildi!", reply_markup=admin_kb)

@dp.message(F.text == "🗑 Barchasini o'chirish", F.from_user.id == ADMIN_ID)
async def clear_subs(message: types.Message):
    db["kanallar"] = []
    save_db(db)
    await message.answer("🗑 Barcha majburiy obunalar o'chirildi!", reply_markup=admin_kb)

@dp.message(F.text)
async def get_movie(message: types.Message):
    user_id = message.from_user.id
    if user_id not in db["users"]:
        db["users"].append(user_id)
        save_db(db)
    is_sub, markup = await check_subs(user_id)
    if not is_sub:
        await message.answer("❗️ Kinoni ko'rish uchun avval quyidagi sahifalarga obuna bo'ling:", reply_markup=markup)
        return
    kod = message.text.strip()
    if kod in db["kinolar"]:
        kino = db["kinolar"][kod]
        try:
            await bot.copy_message(chat_id=user_id, from_chat_id=BAZA_KANAL_ID, message_id=kino["post_id"], caption=f"{kino['tavsif']}\n\n🔢 Kod: {kod}")
        except Exception:
            await message.answer("❌ Kino o'chirilgan yoki kanalda xatolik bor.")
    else:
        await message.answer("😔 Bunday kodli kino topilmadi. Qaytadan tekshirib yozing.")

async def handle(request):
    return web.Response(text="Bot 24/7 ishlamoqda!")

async def main():
    app = web.Application()
    app.router.add_get('/', handle)
