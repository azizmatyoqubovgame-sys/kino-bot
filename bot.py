import asyncio, json, os, logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from aiohttp import web

TOKEN = "9043468583:AAEIw_j6peM99yTtR9PMXLO5sySOmaJJdzQ"
BAZA_ID = -1006078257687
ADMIN_ID = 6239550580

bot = Bot(token=TOKEN)
dp = Dispatcher()
DB = "baza.json"

def load():
    if os.path.exists(DB):
        try: return json.load(open(DB, "r", encoding="utf-8"))
        except: pass
    return {"k": {}, "u": [], "c": []}

def save(d):
    json.dump(d, open(DB, "w", encoding="utf-8"), ensure_ascii=False)

db = load()

adm_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="➕ Kino qo'shish"), KeyboardButton(text="🗑 Kino o'chirish")], [KeyboardButton(text="📊 Status"), KeyboardButton(text="📢 Majburiy obuna")]], resize_keyboard=True)
obn_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="➕ Kanal/Tarmoq qo'shish"), KeyboardButton(text="🗑 Barchasini o'chirish")], [KeyboardButton(text="🔙 Orqaga")]], resize_keyboard=True)
cnc_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="❌ Bekor qilish")]], resize_keyboard=True)

class AddK(StatesGroup): kod, vid, txt = State(), State(), State()
class DelK(StatesGroup): kod = State()
class AddC(StatesGroup): nom, lnk, tid = State(), State(), State()

async def sub_ok(uid):
    if uid == ADMIN_ID or not db["c"]: return True, None
    btns, bad = [], False
    for c in db["c"]:
        if c["tid"] != "0":
            try:
                m = await bot.get_chat_member(int(c["tid"]), uid)
                if m.status in ["left", "kicked"]: bad = True
            except: pass
        btns.append([InlineKeyboardButton(text=f"➕ {c['nom']}", url=c["lnk"])])
    if bad:
        btns.append([InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="chk")])
        return False, InlineKeyboardMarkup(inline_keyboard=btns)
    return True, None

@dp.message(F.text.in_(["❌ Bekor qilish", "🔙 Orqaga"]), F.from_user.id == ADMIN_ID)
async def back(m: types.Message, state: FSMContext):
    await state.clear()
    await m.answer("Admin menyu:", reply_markup=adm_kb)

@dp.message(CommandStart())
async def start(m: types.Message, state: FSMContext):
    await state.clear()
    uid = m.from_user.id
    if uid not in db["u"]: db["u"].append(uid); save(db)
    if uid == ADMIN_ID: return await m.answer("Admin panel:", reply_markup=adm_kb)
    ok, mk = await sub_ok(uid)
    if not ok: return await m.answer("❗️ Obuna bo'ling:", reply_markup=mk)
    await m.answer("🎬 Kino kodini yuboring:", reply_markup=ReplyKeyboardRemove())

@dp.callback_query(F.data == "chk")
async def chk_cb(c: types.CallbackQuery):
    ok, _ = await sub_ok(c.from_user.id)
    if ok:
        await c.message.delete()
        await c.message.answer("✅ Tasdiqlandi! Kino kodini yuboring:")
    else: await c.answer("❌ Hali obuna bo'lmadingiz!", show_alert=True)

@dp.message(F.text == "➕ Kino qo'shish", F.from_user.id == ADMIN_ID)
async def ak1(m: types.Message, state: FSMContext):
    await state.set_state(AddK.kod)
    await m.answer("1️⃣ Kino kodini kiriting:", reply_markup=cnc_kb)

@dp.message(AddK.kod, F.from_user.id == ADMIN_ID)
async def ak2(m: types.Message, state: FSMContext):
    k = m.text.strip()
    if k in db["k"]: return await m.answer("⚠️ Band! Boshqa son yozing:")
    await state.update_data(kod=k); await state.set_state(AddK.vid)
    await m.answer("2️⃣ Kinoni (video) yuboring:")

@dp.message(AddK.vid, F.video, F.from_user.id == ADMIN_ID)
async def ak3(m: types.Message, state: FSMContext):
    s = await bot.send_video(BAZA_ID, m.video.file_id)
    await state.update_data(pid=s.message_id); await state.set_state(AddK.txt)
    await m.answer("3️⃣ Kino tavsifini yozing:")

@dp.message(AddK.txt, F.text, F.from_user.id == ADMIN_ID)
async def ak4(m: types.Message, state: FSMContext):
    d = await state.get_data()
    db["k"][d["kod"]] = {"p": d["pid"], "t": m.text}; save(db)
    try: await bot.edit_message_caption(BAZA_ID, d["pid"], caption=f"🎬 Kod: {d['kod']}\n\n{m.text}")
    except: pass
    await state.clear()
    await m.answer(f"✅ Saqlandi! Kod: {d['kod']}", reply_markup=adm_kb)

@dp.message(F.text == "🗑 Kino o'chirish", F.from_user.id == ADMIN_ID)
async def dk1(m: types.Message, state: FSMContext):
    await state.set_state(DelK.kod)
    await m.answer("O'chiriladigan kodni yozing:", reply_markup=cnc_kb)

@dp.message(DelK.kod, F.text, F.from_user.id == ADMIN_ID)
async def dk2(m: types.Message, state: FSMContext):
    k = m.text.strip()
    if k in db["k"]:
        try: await bot.delete_message(BAZA_ID, db["k"][k]["p"])
        except: pass
        del db["k"][k]; save(db)
        await m.answer(f"🗑 {k} o'chirildi!", reply_markup=adm_kb)
    else: await m.answer("❌ Topilmadi.", reply_markup=adm_kb)
    await state.clear()

@dp.message(F.text == "📊 Status", F.from_user.id == ADMIN_ID)
async def st(m: types.Message):
    await m.answer(f"👤 Foydalanuvchilar: {len(db['u'])}\n🎬 Kinolar: {len(db['k'])}\n📢 Obunalar: {len(db['c'])}")

@dp.message(F.text == "📢 Majburiy obuna", F.from_user.id == ADMIN_ID)
async def sb(m: types.Message):
    t = "\n".join([f"{i+1}. {c['nom']} - {c['lnk']}" for i, c in enumerate(db["c"])]) or "Bo'sh"
    await m.answer(f"📢 Ro'yxat:\n\n{t}", reply_markup=obn_kb, disable_web_page_preview=True)

@dp.message(F.text == "➕ Kanal/Tarmoq qo'shish", F.from_user.id == ADMIN_ID)
async def ac1(m: types.Message, state: FSMContext):
    await state.set_state(AddC.nom)
    await m.answer("1️⃣ Tugma nomini yozing:", reply_markup=cnc_kb)

@dp.message(AddC.nom, F.text, F.from_user.id == ADMIN_ID)
async def ac2(m: types.Message, state: FSMContext):
    await state.update_data(nom=m.text.strip()); await state.set_state(AddC.lnk)
    await m.answer("2️⃣ Havolani (link) yuboring:")

@dp.message(AddC.lnk, F.text, F.from_user.id == ADMIN_ID)
async def ac3(m: types.Message, state: FSMContext):
    await state.update_data(lnk=m.text.strip()); await state.set_state(AddC.tid)
    await m.answer("3️⃣ Telegram kanal ID sini yozing (Insta/YouTube bo'lsa 0 yozing):")

@dp.message(AddC.tid, F.text, F.from_user.id == ADMIN_ID)
async def ac4(m: types.Message, state: FSMContext):
    d = await state.get_data()
    db["c"].append({"nom": d["nom"], "lnk": d["lnk"], "tid": m.text.strip()}); save(db)
    await state.clear()
    await m.answer("✅ Qo'shildi!", reply_markup=adm_kb)

@dp.message(F.text == "🗑 Barchasini o'chirish", F.from_user.id == ADMIN_ID)
async def cl_sb(m: types.Message):
    db["c"] = []; save(db)
    await m.answer("🗑 O'chirildi!", reply_markup=adm_kb)

@dp.message(F.text)
async def get_m(m: types.Message):
    uid = m.from_user.id
    if uid not in db["u"]: db["u"].append(uid); save(db)
    ok, mk = await sub_ok(uid)
    if not ok: return await m.answer("❗️ Obuna bo'ling:", reply_markup=mk)
    k = m.text.strip()
    if k in db["k"]:
        try: await bot.copy_message(uid, BAZA_ID, db["k"][k]["p"], caption=f"{db['k'][k]['t']}\n\n🔢 Kod: {k}")
        except: await m.answer("❌ Xatolik.")
    else: await m.answer("😔 Kino topilmadi.")

async def web_h(r): return web.Response(text="OK")

async def main():
    app = web.Application(); app.router.add_get('/', web_h)
    run = web.AppRunner(app); await run.setup()
    await web.TCPSite(run, '0.0.0.0', int(os.environ.get("PORT", 8080))).start()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
