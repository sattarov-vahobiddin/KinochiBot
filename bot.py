import logging
import asyncio
from datetime import datetime, date
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
import database as db
from config import BOT_TOKEN, ADMIN_IDS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# ─── States ───────────────────────────────────────────────────────────────────
class UserStates(StatesGroup):
    waiting_for_code = State()

class AdminStates(StatesGroup):
    waiting_for_movie     = State()
    waiting_for_ad_text   = State()
    waiting_for_ad_media  = State()
    waiting_for_broadcast = State()
    waiting_for_delete    = State()

# ─── Helpers ──────────────────────────────────────────────────────────────────
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

def admin_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="👥 Foydalanuvchilar soni")
    builder.button(text="🎬 Jami yuklanganlar")
    builder.button(text="📊 Kunlik aktivlar")
    builder.button(text="📢 Reklama/Post")
    builder.button(text="📣 Barchaga xabar")
    builder.button(text="🎥 Kino joylash")
    builder.button(text="📋 Kinolar ro'yxati")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup(resize_keyboard=True)

def user_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="🎬 Kino qidirish")
    builder.button(text="ℹ️ Yordam")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def cancel_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="❌ Bekor qilish")
    return builder.as_markup(resize_keyboard=True)

# ─── /start ───────────────────────────────────────────────────────────────────
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    user = message.from_user
    db.add_user(user.id, user.username, user.full_name)

    if is_admin(user.id):
        await message.answer(
            f"👋 Xush kelibsiz, Admin <b>{user.full_name}</b>!\n\n"
            "🎬 <b>Kinochi Bot Admin Paneli</b>\n\n"
            "Quyidagi tugmalardan foydalaning:",
            parse_mode="HTML",
            reply_markup=admin_keyboard()
        )
    else:
        await message.answer(
            f"🎬 <b>Kinochi Botga Xush Kelibsiz!</b>\n\n"
            f"Assalamu alaykum, <b>{user.full_name}</b>! 👋\n\n"
            "📽 Kino kodini yuboring.\n\n"
            "Masalan: <code>1</code>\n\n",
            parse_mode="HTML",
            reply_markup=user_keyboard()
        )
        await state.set_state(UserStates.waiting_for_code)

# ─── User: Kino qidirish ──────────────────────────────────────────────────────
@dp.message(F.text == "🎬 Kino qidirish")
async def ask_movie_code(message: types.Message, state: FSMContext):
    if is_admin(message.from_user.id):
        return
    await state.set_state(UserStates.waiting_for_code)
    await message.answer(
        "🔢 <b>Kino kodini kiriting:</b>\n\nMasalan: <code>1</code>",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )

@dp.message(F.text == "ℹ️ Yordam")
async def help_cmd(message: types.Message):
    await message.answer(
        "ℹ️ <b>Yordam:</b>\n\n"
        "1️⃣ Kino kodini yuboring (masalan: <code>1</code>)\n\n"
        "2️⃣ Bot sizga kinoni yuboradi\n\n"
        "👨‍💻Admin: @vakhob_dev",
        parse_mode="HTML"
    )

@dp.message(F.text == "❌ Bekor qilish")
async def cancel_action(message: types.Message, state: FSMContext):
    await state.clear()
    if is_admin(message.from_user.id):
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_keyboard())
    else:
        await state.set_state(UserStates.waiting_for_code)
        await message.answer("❌ Bekor qilindi.", reply_markup=user_keyboard())

# ─── User: Kod yuborish ───────────────────────────────────────────────────────
@dp.message(StateFilter(UserStates.waiting_for_code))
async def handle_movie_code(message: types.Message, state: FSMContext):
    code = message.text.strip()
    if not code.isdigit():
        await message.answer("⚠️ Faqat raqam yuboring. Masalan: <code>22</code>", parse_mode="HTML")
        return

    movie = db.get_movie_by_code(code)
    if not movie:
        await message.answer(
            f"❌ <b>Kod: {code}</b> bo'yicha kino topilmadi.\n\n"
            "🔢 Boshqa kod kiriting:",
            parse_mode="HTML"
        )
        return

    db.log_download(message.from_user.id, code)

    # movie: (id, code, file_id, file_type, caption)
    _, movie_code, file_id, file_type, caption = movie
    cap = caption or f"🎬 Kod: {movie_code}"

    try:
        if file_type == "video":
            await bot.send_video(message.chat.id, file_id, caption=cap, parse_mode="HTML")
        elif file_type == "document":
            await bot.send_document(message.chat.id, file_id, caption=cap, parse_mode="HTML")
        elif file_type == "photo":
            await bot.send_photo(message.chat.id, file_id, caption=cap, parse_mode="HTML")
        else:
            await bot.send_video(message.chat.id, file_id, caption=cap, parse_mode="HTML")

        await message.answer(
            "✅ Kino muvaffaqiyatli yuborildi!\n\n🔢 Boshqa kino kodini kiriting:",
            reply_markup=user_keyboard()
        )
        await state.set_state(UserStates.waiting_for_code)
    except Exception as e:
        logger.error(f"Kino yuborishda xato: {e}")
        await message.answer("⚠️ Kinoni yuborishda xatolik yuz berdi. Iltimos, qayta urinib ko'ring.")

# ═══════════════════════════════════════════════════════════════════════════════
#                              ADMIN PANEL
# ═══════════════════════════════════════════════════════════════════════════════

@dp.message(F.text == "👥 Foydalanuvchilar soni")
async def admin_users_count(message: types.Message):
    if not is_admin(message.from_user.id): return
    count = db.get_users_count()
    await message.answer(
        f"👥 <b>Jami foydalanuvchilar:</b> <code>{count}</code> ta",
        parse_mode="HTML"
    )

@dp.message(F.text == "🎬 Jami yuklanganlar")
async def admin_total_downloads(message: types.Message):
    if not is_admin(message.from_user.id): return
    count = db.get_total_downloads()
    movies = db.get_movies_count()
    await message.answer(
        f"📊 <b>Statistika:</b>\n\n"
        f"🎬 Jami kinolar: <code>{movies}</code> ta\n"
        f"📥 Jami yuklanganlar: <code>{count}</code> ta",
        parse_mode="HTML"
    )

@dp.message(F.text == "📊 Kunlik aktivlar")
async def admin_daily_active(message: types.Message):
    if not is_admin(message.from_user.id): return
    today = db.get_daily_active()
    top = db.get_top_movies(5)
    text = f"📅 <b>Bugungi aktiv foydalanuvchilar:</b> <code>{today}</code> ta\n\n"
    if top:
        text += "🏆 <b>Top 5 kino:</b>\n"
        for i, (code, cnt) in enumerate(top, 1):
            text += f"{i}. Kod <code>{code}</code> — {cnt} marta\n"
    await message.answer(text, parse_mode="HTML")

# ─── Admin: Kino joylash ──────────────────────────────────────────────────────
@dp.message(F.text == "🎥 Kino joylash")
async def admin_add_movie(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.set_state(AdminStates.waiting_for_movie)
    await message.answer(
        "🎥 <b>Kino joylash:</b>\n\n"
        "Kinoni yuboring va <b>izohida</b> (caption) quyidagi formatda kod yozing:\n\n"
        "<code>Kod: 1</code>\n\n"
        "⚠️ Izoh majburiy! Aks holda kino saqlanmaydi.",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )

@dp.message(StateFilter(AdminStates.waiting_for_movie), F.video | F.document | F.photo)
async def save_movie(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return

    caption = message.caption or ""
    # Kod ni topamiz
    code = None
    for line in caption.split("\n"):
        line = line.strip()
        if line.lower().startswith("kod:") or line.lower().startswith("kod :"):
            parts = line.split(":", 1)
            if len(parts) == 2:
                code = parts[1].strip()
                break

    if not code or not code.isdigit():
        await message.answer(
            "⚠️ Izohda kod topilmadi!\n\n"
            "Iltimos kinoni qayta yuboring va izohga:\n"
            "<code>Kod: 1</code>\n"
            "deb yozing.",
            parse_mode="HTML"
        )
        return

    if message.video:
        file_id = message.video.file_id
        file_type = "video"
    elif message.document:
        file_id = message.document.file_id
        file_type = "document"
    else:
        file_id = message.photo[-1].file_id
        file_type = "photo"

    existing = db.get_movie_by_code(code)
    if existing:
        db.update_movie(code, file_id, file_type, caption)
        await message.answer(
            f"♻️ <b>Kod: {code}</b> yangilandi!",
            parse_mode="HTML",
            reply_markup=admin_keyboard()
        )
    else:
        db.add_movie(code, file_id, file_type, caption)
        await message.answer(
            f"✅ <b>Kino muvaffaqiyatli saqlandi!</b>\n\n"
            f"🔢 Kod: <code>{code}</code>\n"
            f"📁 Tur: {file_type}",
            parse_mode="HTML",
            reply_markup=admin_keyboard()
        )
    await state.clear()

# ─── Admin: Reklama ───────────────────────────────────────────────────────────
@dp.message(F.text == "📢 Reklama/Post")
async def admin_ad(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.set_state(AdminStates.waiting_for_ad_media)
    await message.answer(
        "📢 <b>Reklama/Post yuborish:</b>\n\n"
        "Reklama matnini yoki media faylni yuboring.\n"
        "Bu barcha foydalanuvchilarga yuboriladi.",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )

@dp.message(StateFilter(AdminStates.waiting_for_ad_media))
async def send_ad(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    users = db.get_all_users()
    sent, failed = 0, 0

    await message.answer(f"📤 Yuborilmoqda... ({len(users)} ta foydalanuvchi)")

    for user_id in users:
        try:
            await message.copy_to(user_id)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1

    await state.clear()
    await message.answer(
        f"✅ <b>Reklama yuborildi!</b>\n\n"
        f"📨 Yuborildi: {sent} ta\n"
        f"❌ Xato: {failed} ta",
        parse_mode="HTML",
        reply_markup=admin_keyboard()
    )

# ─── Admin: Barchaga xabar ────────────────────────────────────────────────────
@dp.message(F.text == "📣 Barchaga xabar")
async def admin_broadcast(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    await state.set_state(AdminStates.waiting_for_broadcast)
    await message.answer(
        "📣 <b>Barchaga xabar yuborish:</b>\n\n"
        "Xabar matnini yuboring:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )

@dp.message(StateFilter(AdminStates.waiting_for_broadcast))
async def send_broadcast(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id): return
    users = db.get_all_users()
    sent, failed = 0, 0

    await message.answer(f"📤 Yuborilmoqda... ({len(users)} ta foydalanuvchi)")

    for user_id in users:
        try:
            await message.copy_to(user_id)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1

    await state.clear()
    await message.answer(
        f"✅ <b>Xabar yuborildi!</b>\n\n"
        f"📨 Yuborildi: {sent} ta\n"
        f"❌ Xato: {failed} ta",
        parse_mode="HTML",
        reply_markup=admin_keyboard()
    )

# ─── Admin: Kinolar ro'yxati ─────────────────────────────────────────────────
MOVIES_PER_PAGE = 10

def movies_list_keyboard(movies: list, page: int, total: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for _, code, file_type, added_at in movies:
        icon = "🎬" if file_type == "video" else ("📄" if file_type == "document" else "🖼")
        builder.button(
            text=f"{icon} Kod: {code}",
            callback_data=f"movie_info:{code}"
        )
    builder.adjust(2)

    # Pagination
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️ Oldingi", callback_data=f"movies_page:{page-1}"))
    if (page + 1) * MOVIES_PER_PAGE < total:
        nav.append(InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"movies_page:{page+1}"))
    if nav:
        builder.row(*nav)
    return builder.as_markup()

@dp.message(F.text == "📋 Kinolar ro'yxati")
async def admin_movies_list(message: types.Message):
    if not is_admin(message.from_user.id): return
    await show_movies_page(message, page=0)

async def show_movies_page(message: types.Message, page: int):
    total = db.get_movies_count()
    if total == 0:
        await message.answer("📭 Hozircha hech qanday kino yo'q.")
        return

    movies = db.get_all_movies(limit=MOVIES_PER_PAGE, offset=page * MOVIES_PER_PAGE)
    start = page * MOVIES_PER_PAGE + 1
    end   = start + len(movies) - 1

    text = (
        f"📋 <b>Kinolar ro'yxati</b> ({start}–{end} / {total})\n\n"
        "Kino ustiga bosing — batafsil ma'lumot va o'chirish tugmasi chiqadi."
    )
    await message.answer(text, parse_mode="HTML",
                         reply_markup=movies_list_keyboard(movies, page, total))

@dp.callback_query(F.data.startswith("movies_page:"))
async def movies_pagination(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    page = int(callback.data.split(":")[1])
    total = db.get_movies_count()
    movies = db.get_all_movies(limit=MOVIES_PER_PAGE, offset=page * MOVIES_PER_PAGE)
    start = page * MOVIES_PER_PAGE + 1
    end   = start + len(movies) - 1

    text = (
        f"📋 <b>Kinolar ro'yxati</b> ({start}–{end} / {total})\n\n"
        "Kino ustiga bosing — batafsil ma'lumot va o'chirish tugmasi chiqadi."
    )
    await callback.message.edit_text(text, parse_mode="HTML",
                                     reply_markup=movies_list_keyboard(movies, page, total))
    await callback.answer()

@dp.callback_query(F.data.startswith("movie_info:"))
async def movie_info(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    code = callback.data.split(":", 1)[1]
    movie = db.get_movie_by_code(code)
    if not movie:
        await callback.answer("❌ Kino topilmadi", show_alert=True)
        return

    _, movie_code, file_id, file_type, caption = movie
    dl_count = db.get_movie_download_count(code)

    icon = "🎬" if file_type == "video" else ("📄" if file_type == "document" else "🖼")
    text = (
        f"{icon} <b>Kino ma'lumoti</b>\n\n"
        f"🔢 Kod: <code>{movie_code}</code>\n"
        f"📁 Tur: {file_type}\n"
        f"📥 Yuklangan: {dl_count} marta\n"
        f"📝 Izoh: {caption[:100] if caption else '—'}"
    )

    confirm_kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"delete_confirm:{code}"),
        InlineKeyboardButton(text="◀️ Orqaga",    callback_data="movies_page:0")
    ]])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=confirm_kb)
    await callback.answer()

@dp.callback_query(F.data.startswith("delete_confirm:"))
async def delete_confirm(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    code = callback.data.split(":", 1)[1]

    confirm_kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Ha, o'chirish", callback_data=f"delete_yes:{code}"),
        InlineKeyboardButton(text="❌ Yo'q",          callback_data=f"movie_info:{code}")
    ]])
    await callback.message.edit_text(
        f"⚠️ <b>Kod: {code}</b> kinoni o'chirishni tasdiqlaysizmi?\n\n"
        "Bu amalni qaytarib bo'lmaydi!",
        parse_mode="HTML",
        reply_markup=confirm_kb
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("delete_yes:"))
async def delete_yes(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    code = callback.data.split(":", 1)[1]
    success = db.delete_movie(code)

    if success:
        total = db.get_movies_count()
        movies = db.get_all_movies(limit=MOVIES_PER_PAGE, offset=0)
        start, end = 1, len(movies)
        text = (
            f"✅ <b>Kod: {code}</b> o'chirildi!\n\n"
            f"📋 <b>Kinolar ro'yxati</b> ({start}–{end} / {total})\n"
            "Kino ustiga bosing — batafsil ma'lumot va o'chirish tugmasi chiqadi."
        )
        await callback.message.edit_text(
            text, parse_mode="HTML",
            reply_markup=movies_list_keyboard(movies, 0, total) if movies else None
        )
        await callback.answer(f"✅ Kod {code} o'chirildi", show_alert=True)
    else:
        await callback.answer("❌ O'chirishda xato yuz berdi", show_alert=True)

# ─── Admin bo'lmagan xabarlarni ushlash ──────────────────────────────────────
@dp.message()
async def handle_unknown(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if is_admin(message.from_user.id):
        if current_state == AdminStates.waiting_for_movie:
            await message.answer("⚠️ Iltimos kino fayl yuboring (video/document/photo).")
        else:
            await message.answer("❓ Noma'lum buyruq.", reply_markup=admin_keyboard())
    else:
        if current_state != UserStates.waiting_for_code:
            await state.set_state(UserStates.waiting_for_code)
        await message.answer(
            "🔢 Kino kodini yuboring. Masalan: <code>11</code>",
            parse_mode="HTML"
        )

# ─── Main ─────────────────────────────────────────────────────────────────────
async def main():
    db.init_db()
    logger.info("Bot ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
