import asyncio, json, os, logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton, InputMediaVideo
)
from aiohttp import web

TOKEN = "9043468583:AAEIw_j6peM99yTtR9PMXLO5sySOmaJJdzQ"
BAZA_ID = -1006078257687        # Kinolar va baza.json saqlanadigan yopiq kanal
POST_KANAL_ID = -1001234567890  # <-- SHU YERGA POST TUSHADIGAN KANAL ID SINI YOZING
ADMIN_ID = 6239550580

bot = Bot(token=TOKEN)
dp = Dispatcher()
DB = "baza.json"
BOT_USER = ""

def load():
    if os.path.exists(DB):
        try:
            d = json.load(open(DB, "r", encoding="utf-8"))
            for k, v in d.get("k", {}).items():
                if isinstance(v["p"], int): v["p"] = [v["p"]]
            return d
        except: pass
    return {"k": {}, "u": [], "c": []}

async def backup_db():
    try: await bot.send_document(BAZA_ID, types.FSInputFile(DB), caption="📦 Backup")
    except: pass

def save(d, sync=False):
    json.dump(d, open(DB, "w", encoding="utf-8"), ensure_ascii=False)
    if sync: asyncio.create_task(backup_db())

db = load()

# Tugmalar
adm_kb = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text="➕ Kino qo'shish"), KeyboardButton(text="🎞 Serial qo'shish")],
    [KeyboardButton(text="✏️ Tahrirlash"), KeyboardButton(text="🗑 Kino o'chirish")],
    [KeyboardButton(text="📨 Hammaga xabar"), KeyboardButton(text="📊 Status")],
    [KeyboardButton(text="📢 Majburiy obuna")]
], resize_keyboard=True)

usr_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="🔎 Kod orqali qidirish")]], resize_keyboard=True)
obn_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="➕ Kanal/Tarmoq qo'shish"), KeyboardButton(text="🗑 Barchasini o'chirish")], [KeyboardButton(text="🔙 Orqaga")]], resize_keyboard=True)
cnc_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="❌ Bekor qilish")]], resize_keyboard=True)
skp_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="⏭ Skip (O'tkazish)")], [KeyboardButton(text="❌ Bekor qilish")]], resize_keyboard=True)
end_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="⏭ Tugatish (Skip)")], [KeyboardButton(text="❌ Bekor qilish")]], resize_keyboard=True)
edt_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="➕ Yangi qism qo'shish"), KeyboardButton(text="📝 Tavsifni o'zgartirish")], [KeyboardButton(text="🗑 Oxirgi qismni o'chirish"), KeyboardButton(text="🔙 Orqaga")]], resize_keyboard=True)

class AddK(StatesGroup): kod, vid, pic, txt = State(), State(), State(), State()
class AddS(StatesGroup): kod, vids, pic, txt = State(), State(), State(), State()
class EditK(StatesGroup): kod, act, vid, txt = State(), State(), State(), State()
class DelK(StatesGroup): kod = State()
class AddC(StatesGroup): nom, lnk, tid = State(), State(), State()
class Broad(StatesGroup): msg = State()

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

def make_ser_kb(kod, total, cur):
    if total <= 1: return None
    btns, row = [], []
    for i in range(1, total + 1):
        lbl = f"• {i}" if i == cur else str(i)
        row.append(InlineKeyboardButton(text=lbl, callback_data=f"ep:{kod}:{i}"))
        if len(row) == 5: btns.append(row); row = []
    if row: btns.append(row)
    nav = []
    if cur > 1: nav.append(InlineKeyboardButton(text="« Oldingi", callback_data=f"ep:{kod}:{cur-1}"))
    if cur < total: nav.append(InlineKeyboardButton(text="Keyingi »", callback_data=f"ep:{kod}:{cur+1}"))
    if nav: btns.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=btns)

async def send_content(uid, kod):
    if kod not in db["k"]: return await bot.send_message(uid, "😔 Bunday kodli kino topilmadi.")
    item = db["k"][kod]
    pids, txt = item["p"], item["t"]
    kb = make_ser_kb(kod, len(pids), 1)
    cap = f"🎬 <b>Kod:</b> <code>{kod}</code>" + (f" | <b>1-qism</b>" if len(pids) > 1 else "") + f"\n\n{txt}"
    try: await bot.copy_message(uid, BAZA_ID, pids[0], caption=cap, parse_mode="HTML", reply_markup=kb)
    except: await bot.send_message(uid, "❌ Xatolik yuz berdi.")

async def send_post(kod, fid, pic_id, txt, count):
    url = f"https://t.me{BOT_USER}?start={kod}"
    mk = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="YUKLAB OLISH 📥", url=url)]])
    t_str = f"🎞 <b>Serial kodi:</b> <code>{kod}</code> ({count} qism)" if count > 1 else f"🎬 <b>Kino kodi:</b> <code>{kod}</code>"
    cap = f"{t_str}\n\n{txt}"
    try:
        if pic_id: await bot.send_photo(POST_KANAL_ID, pic_id, caption=cap, parse_mode="HTML", reply_markup=mk)
        else: await bot.send_video(POST_KANAL_ID, fid, caption=cap, parse_mode="HTML", reply_markup=mk)
    except: pass
@dp.message(F.text.in_(["❌ Bekor qilish", "🔙 Orqaga"]), F.from_user.id == ADMIN_ID)
async def back(m: types.Message, state: FSMContext):
    await state.clear()
    await m.answer("Admin menyu:", reply_markup=adm_kb)

@dp.message(CommandStart())
async def start(m: types.Message, command: CommandObject, state: FSMContext):
    await state.clear()
    uid = m.from_user.id
    if uid not in db["u"]: db["u"].append(uid); save(db)
    
    # Kanaldagi "YUKLAB OLISH" tugmasi orqali kelgan kodni tekshirish
    code_arg = command.args
    if uid == ADMIN_ID and not code_arg:
        return await m.answer("Admin panel:", reply_markup=adm_kb)
    
    ok, mk = await sub_ok(uid)
    if not ok:
        return await m.answer("❗️ Avval kanallarga obuna bo'ling:", reply_markup=mk)
    
    if code_arg:
        await send_content(uid, code_arg.strip())
    else:
        await m.answer("🎬 Kino yoki serial kodini yuboring:", reply_markup=usr_kb)

@dp.callback_query(F.data == "chk")
async def chk_cb(c: types.CallbackQuery):
    ok, _ = await sub_ok(c.from_user.id)
    if ok:
        await c.message.delete()
        await c.message.answer("✅ Tasdiqlandi! Endi kino kodini yuboring:", reply_markup=usr_kb)
    else:
        await c.answer("❌ Hali obuna bo'lmadingiz!", show_alert=True)

# Serial qismlarini almashtirish tugmalari (1, 2, 3...)
@dp.callback_query(F.data.startswith("ep:"))
async def ep_cb(c: types.CallbackQuery):
    _, kod, q_str = c.data.split(":")
    q = int(q_str)
    if kod not in db["k"]: return await c.answer("❌ Topilmadi!", show_alert=True)
    item = db["k"][kod]
    pids, fids = item["p"], item.get("f", [])
    if q < 1 or q > len(pids): return await c.answer()
    
    mk = make_ser_kb(kod, len(pids), q)
    cap = f"🎬 <b>Kod:</b> <code>{kod}</code> | <b>{q}-qism</b>\n\n{item['t']}"
    try:
        if len(fids) >= q:
            await c.message.edit_media(InputMediaVideo(media=fids[q-1], caption=cap, parse_mode="HTML"), reply_markup=mk)
        else:
            await c.message.delete()
            await bot.copy_message(c.from_user.id, BAZA_ID, pids[q-1], caption=cap, parse_mode="HTML", reply_markup=mk)
    except: pass
    await c.answer()

# --- KINO QO'SHISH ---
@dp.message(F.text == "➕ Kino qo'shish", F.from_user.id == ADMIN_ID)
async def ak1(m: types.Message, state: FSMContext):
    await state.set_state(AddK.kod)
    await m.answer("1️⃣ Kino kodini kiriting:", reply_markup=cnc_kb)

@dp.message(AddK.kod, F.from_user.id == ADMIN_ID)
async def ak2(m: types.Message, state: FSMContext):
    k = m.text.strip()
    if k in db["k"]: return await m.answer("⚠️ Band! Boshqa kod yozing:")
    await state.update_data(kod=k); await state.set_state(AddK.vid)
    await m.answer("2️⃣ Kinoni (video) yuboring:")

@dp.message(AddK.vid, F.video, F.from_user.id == ADMIN_ID)
async def ak3(m: types.Message, state: FSMContext):
    s = await bot.send_video(BAZA_ID, m.video.file_id)
    await state.update_data(pid=s.message_id, fid=m.video.file_id); await state.set_state(AddK.pic)
    await m.answer("3️⃣ Post uchun <b>rasm (poster)</b> yuboring (yoki Skip bosing):", reply_markup=skp_kb, parse_mode="HTML")

@dp.message(AddK.pic, F.photo | (F.text == "⏭ Skip (O'tkazish)"), F.from_user.id == ADMIN_ID)
async def ak4(m: types.Message, state: FSMContext):
    pic = m.photo[-1].file_id if m.photo else None
    await state.update_data(pic=pic); await state.set_state(AddK.txt)
    await m.answer("4️⃣ Kino tavsifini (nomi, yili, janri) yozing:", reply_markup=cnc_kb)

@dp.message(AddK.txt, F.text, F.from_user.id == ADMIN_ID)
async def ak5(m: types.Message, state: FSMContext):
    d = await state.get_data()
    db["k"][d["kod"]] = {"p": [d["pid"]], "f": [d["fid"]], "t": m.text}
    save(db, sync=True)
    await send_post(d["kod"], d["fid"], d["pic"], m.text, 1)
    await state.clear()
    await m.answer(f"✅ Kino saqlandi va post kanalga tashlandi! Kod: {d['kod']}", reply_markup=adm_kb)

# --- SERIAL QO'SHISH ---
@dp.message(F.text == "🎞 Serial qo'shish", F.from_user.id == ADMIN_ID)
async def as1(m: types.Message, state: FSMContext):
    await state.set_state(AddS.kod)
    await m.answer("1️⃣ Serial kodini kiriting:", reply_markup=cnc_kb)

@dp.message(AddS.kod, F.from_user.id == ADMIN_ID)
async def as2(m: types.Message, state: FSMContext):
    k = m.text.strip()
    if k in db["k"]: return await m.answer("⚠️ Band! Boshqa kod yozing:")
    await state.update_data(kod=k, vids=[], fids=[]); await state.set_state(AddS.vids)
    await m.answer("2️⃣ Serial qismlarini ketma-ket yuboring (tugatgach <b>Tugatish</b> bosing):", reply_markup=end_kb, parse_mode="HTML")

@dp.message(AddS.vids, F.video, F.from_user.id == ADMIN_ID)
async def as3(m: types.Message, state: FSMContext):
    d = await state.get_data()
    q = len(d["vids"]) + 1
    s = await bot.send_video(BAZA_ID, m.video.file_id, caption=f"🎞 {d['kod']} | {q}-qism")
    d["vids"].append(s.message_id); d["fids"].append(m.video.file_id)
    await state.update_data(vids=d["vids"], fids=d["fids"])
    await m.answer(f"✅ {q}-qism olindi. Keyingisini yuboring yoki <b>Tugatish</b> bosing:", parse_mode="HTML")

@dp.message(AddS.vids, F.text == "⏭ Tugatish (Skip)", F.from_user.id == ADMIN_ID)
async def as_end(m: types.Message, state: FSMContext):
    d = await state.get_data()
    if not d.get("vids"): return await m.answer("⚠️ Kamida 1 ta video yuboring!")
    await state.set_state(AddS.pic)
    await m.answer("3️⃣ Post uchun <b>rasm (poster)</b> yuboring (yoki Skip bosing):", reply_markup=skp_kb, parse_mode="HTML")

@dp.message(AddS.pic, F.photo | (F.text == "⏭ Skip (O'tkazish)"), F.from_user.id == ADMIN_ID)
async def as4(m: types.Message, state: FSMContext):
    pic = m.photo[-1].file_id if m.photo else None
    await state.update_data(pic=pic); await state.set_state(AddS.txt)
    await m.answer("4️⃣ Serial tavsifini yozing:", reply_markup=cnc_kb)

@dp.message(AddS.txt, F.text, F.from_user.id == ADMIN_ID)
async def as5(m: types.Message, state: FSMContext):
    d = await state.get_data()
    db["k"][d["kod"]] = {"p": d["vids"], "f": d["fids"], "t": m.text}
    save(db, sync=True)
    await send_post(d["kod"], d["fids"][0], d["pic"], m.text, len(d["vids"]))
    await state.clear()
    await m.answer(f"✅ Serial ({len(d['vids'])} qism) saqlandi va kanalga post tashlandi!", reply_markup=adm_kb)
# --- TAHRIRLASH ---
@dp.message(F.text == "✏️ Tahrirlash", F.from_user.id == ADMIN_ID)
async def ed1(m: types.Message, state: FSMContext):
    await state.set_state(EditK.kod)
    await m.answer("Tahrirlanadigan kino yoki serial kodini kiriting:", reply_markup=cnc_kb)

@dp.message(EditK.kod, F.text, F.from_user.id == ADMIN_ID)
async def ed2(m: types.Message, state: FSMContext):
    k = m.text.strip()
    if k not in db["k"]: return await m.answer("❌ Kod topilmadi. Qayta yozing:")
    await state.update_data(kod=k); await state.set_state(EditK.act)
    await m.answer(f"🎬 Kod: <b>{k}</b> (Qismlar: {len(db['k'][k]['p'])})\nNima qilmoqchisiz?", reply_markup=edt_kb, parse_mode="HTML")

@dp.message(EditK.act, F.text == "➕ Yangi qism qo'shish", F.from_user.id == ADMIN_ID)
async def ed_add(m: types.Message, state: FSMContext):
    await state.set_state(EditK.vid)
    await m.answer("Yangi qism videosini yuboring (tugatgach Tugatish bosing):", reply_markup=end_kb)

@dp.message(EditK.vid, F.video, F.from_user.id == ADMIN_ID)
async def ed_vid(m: types.Message, state: FSMContext):
    d = await state.get_data()
    k = d["kod"]
    q = len(db["k"][k]["p"]) + 1
    s = await bot.send_video(BAZA_ID, m.video.file_id, caption=f"🎞 {k} | {q}-qism")
    db["k"][k]["p"].append(s.message_id)
    db["k"][k].setdefault("f", []).append(m.video.file_id)
    save(db, sync=True)
    await m.answer(f"✅ {q}-qism qo'shildi! Yana yuboring yoki Tugatish bosing:")

@dp.message(EditK.vid, F.text == "⏭ Tugatish (Skip)", F.from_user.id == ADMIN_ID)
async def ed_done(m: types.Message, state: FSMContext):
    await state.clear()
    await m.answer("✅ Yangi qismlar saqlandi!", reply_markup=adm_kb)

@dp.message(EditK.act, F.text == "📝 Tavsifni o'zgartirish", F.from_user.id == ADMIN_ID)
async def ed_t1(m: types.Message, state: FSMContext):
    await state.set_state(EditK.txt)
    await m.answer("Yangi tavsif matnini yuboring:", reply_markup=cnc_kb)

@dp.message(EditK.txt, F.text, F.from_user.id == ADMIN_ID)
async def ed_t2(m: types.Message, state: FSMContext):
    d = await state.get_data()
    db["k"][d["kod"]]["t"] = m.text
    save(db, sync=True); await state.clear()
    await m.answer("✅ Tavsif yangilandi!", reply_markup=adm_kb)

@dp.message(EditK.act, F.text == "🗑 Oxirgi qismni o'chirish", F.from_user.id == ADMIN_ID)
async def ed_del(m: types.Message, state: FSMContext):
    d = await state.get_data()
    k = d["kod"]
    if len(db["k"][k]["p"]) <= 1:
        await state.clear()
        return await m.answer("⚠️ Kamida 1 ta video qolishi kerak.", reply_markup=adm_kb)
    pid = db["k"][k]["p"].pop()
    if db["k"][k].get("f"): db["k"][k]["f"].pop()
    try: await bot.delete_message(BAZA_ID, pid)
    except: pass
    save(db, sync=True); await state.clear()
    await m.answer("🗑 Oxirgi qism o'chirildi!", reply_markup=adm_kb)

# --- O'CHIRISH, HAMMAGA XABAR VA STATUS ---
@dp.message(F.text == "🗑 Kino o'chirish", F.from_user.id == ADMIN_ID)
async def dk1(m: types.Message, state: FSMContext):
    await state.set_state(DelK.kod)
    await m.answer("O'chiriladigan kodni yozing:", reply_markup=cnc_kb)

@dp.message(DelK.kod, F.text, F.from_user.id == ADMIN_ID)
async def dk2(m: types.Message, state: FSMContext):
    k = m.text.strip()
    if k in db["k"]:
        for pid in db["k"][k]["p"]:
            try: await bot.delete_message(BAZA_ID, pid)
            except: pass
        del db["k"][k]; save(db, sync=True)
        await m.answer(f"🗑 {k} o'chirildi!", reply_markup=adm_kb)
    else: await m.answer("❌ Topilmadi.", reply_markup=adm_kb)
    await state.clear()

@dp.message(F.text == "📨 Hammaga xabar", F.from_user.id == ADMIN_ID)
async def br1(m: types.Message, state: FSMContext):
    await state.set_state(Broad.msg)
    await m.answer("Hammaga yuboriladigan xabarni (matn, rasm, video) yuboring:", reply_markup=cnc_kb)

@dp.message(Broad.msg, F.from_user.id == ADMIN_ID)
async def br2(m: types.Message, state: FSMContext):
    await state.clear()
    msg = await m.answer(f"⏳ {len(db['u'])} ta odamga yuborilmoqda...", reply_markup=adm_kb)
    ok, err = 0, 0
    for uid in db["u"]:
        try: await m.copy_to(uid); ok += 1; await asyncio.sleep(0.05)
        except: err += 1
    await msg.edit_text(f"✅ Yuborildi: {ok} ta\n❌ Bloklagan: {err} ta")

@dp.message(F.text == "📊 Status", F.from_user.id == ADMIN_ID)
async def st(m: types.Message):
    await m.answer(f"👤 Foydalanuvchilar: {len(db['u'])}\n🎬 Kinolar/Seriallar: {len(db['k'])}\n📢 Obunalar: {len(db['c'])}")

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
    await m.answer("3️⃣ Telegram kanal ID sini yozing (boshqa tarmoq bo'lsa 0):")

@dp.message(AddC.tid, F.text, F.from_user.id == ADMIN_ID)
async def ac4(m: types.Message, state: FSMContext):
    d = await state.get_data()
    db["c"].append({"nom": d["nom"], "lnk": d["lnk"], "tid": m.text.strip()})
    save(db, sync=True); await state.clear()
    await m.answer("✅ Qo'shildi!", reply_markup=adm_kb)

@dp.message(F.text == "🗑 Barchasini o'chirish", F.from_user.id == ADMIN_ID)
async def cl_sb(m: types.Message):
    db["c"] = []; save(db, sync=True)
    await m.answer("🗑 O'chirildi!", reply_markup=adm_kb)

# --- FOYDALANUVCHI QIDIRUVI ---
@dp.message(F.text == "🔎 Kod orqali qidirish")
async def ask_k(m: types.Message):
    await m.answer("🔢 Qidirayotgan kino yoki serial kodini yuboring:", reply_markup=usr_kb)

@dp.message(F.text)
async def get_m(m: types.Message):
    uid = m.from_user.id
    if uid not in db["u"]: db["u"].append(uid); save(db)
    ok, mk = await sub_ok(uid)
    if not ok: return await m.answer("❗️ Obuna bo'ling:", reply_markup=mk)
    await send_content(uid, m.text.strip())

async def web_h(r): return web.Response(text="OK")

async def main():
    global BOT_USER
    BOT_USER = (await bot.get_me()).username
    app = web.Application(); app.router.add_get('/', web_h)
    run = web.AppRunner(app); await run.setup()
    await web.TCPSite(run, '0.0.0.0', int(os.environ.get("PORT", 8080))).start()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
