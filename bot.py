import asyncio
import logging
import os
import random
import sqlite3
import string
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

bot = Bot(token=TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

# ==================== DATABASE (SQLite) ====================
conn = sqlite3.connect("mafia.db")
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    lang TEXT DEFAULT 'ru',
    coins INTEGER DEFAULT 100,
    games INTEGER DEFAULT 0,
    wins_peace INTEGER DEFAULT 0,
    wins_mafia INTEGER DEFAULT 0,
    wins_solo INTEGER DEFAULT 0,
    streak INTEGER DEFAULT 0,
    item_double_vote INTEGER DEFAULT 0,
    item_shield INTEGER DEFAULT 0
)
""")
conn.commit()


def get_user(user_id: int, name: str = "Player") -> dict:
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    if not row:
        cur.execute("INSERT INTO users (user_id, name) VALUES (?, ?)", (user_id, name))
        conn.commit()
        return get_user(user_id, name)
    keys = [
        "user_id", "name", "lang", "coins", "games",
        "wins_peace", "wins_mafia", "wins_solo", "streak",
        "item_double_vote", "item_shield"
    ]
    return dict(zip(keys, row))


def update_user_field(user_id: int, field_name: str, value):
    cur.execute(f"UPDATE users SET {field_name} = ? WHERE user_id = ?", (value, user_id))
    conn.commit()


# ==================== LOCALIZATION (RU / UZ / EN) ====================
TEXTS = {
    "ru": {
        "welcome": "🎭 <b>Мафия</b>\nВыбери действие или создай комнату с 5-значным кодом.",
        "create_room": "➕ Создать комнату",
        "join_hint": "🔑 Чтобы войти по коду, отправь: <code>/join КОД</code> (или добавь бота в группу и нажми /group_mafia)",
        "profile": "📊 Профиль и магазин",
        "top": "🏆 Топ игроков",
        "lang_btn": "🌐 Язык: RU",
        "lobby_title": "🎲 <b>Комната:</b> <code>{code}</code>\n👥 Игроки ({count}): {players}\n\n⚙️ <b>Настройки:</b>\n• Пресет: <b>{preset}</b>\n• Таймер: <b>{timer}с</b>\n• Режим вслепую: <b>{blind}</b>\n• Бусты: <b>{boosts}</b>",
        "join_btn": "✅ Войти",
        "leave_btn": "🚪 Выйти",
        "start_btn": "🚀 Старт игры",
        "preset_btn": "🎭 Пресет: {preset}",
        "timer_btn": "⏱ Таймер: {timer}с",
        "blind_btn": "🙈 Вслепую: {blind}",
        "boosts_btn": "⚡ Бусты: {boosts}",
        "min_players": "Минимум 4 игрока для старта!",
        "role_msg": "🎭 Твоя роль: <b>{role}</b>\n{desc}",
        "night_start": "🌙 <b>Ночь {day}.</b> Город засыпает. Активные роли получили кнопки в ЛС.",
        "day_start": "☀️ <b>День {day}.</b> Город просыпается.\n{events}\n\nОбсуждение и голосование ({timer}с):",
        "vote_prompt": "🗳 Кого казним сегодня?",
        "skip_vote": "⏭ Пропустить голосование",
        "night_action": "🌙 Ночь {day}. Выбери цель:",
        "frame_btn": "🎭 Подставить (1 раз за игру)",
        "afk_kick": "💤 {name} кикнут за АФК (2 пропуска подряд).",
        "game_over": "🏁 <b>Игра окончена! Победили: {winner}</b>\n\n📜 <b>Лог партии:</b>\n{log}",
        "shop_info": "👤 <b>{name}</b>\n💰 Монеты: <b>{coins}</b>\n🎮 Игр: {games} | Серия побед: {streak}\n🕊 Мирные: {wp} | 🔫 Мафия: {wm} | 🔪 Маньяк: {ws}\n\n🎒 Инвентарь:\n• Двойной голос: {dv} шт.\n• Щит на 1-ю ночь: {sh} шт.",
        "buy_dv": "🗳 Купить Двойной голос (50💰)",
        "buy_sh": "🛡 Купить Щит 1-й ночи (60💰)",
        "no_coins": "Недостаточно монет!",
        "bought": "Куплено!",
    },
    "uz": {
        "welcome": "🎭 <b>Mafiya</b>\nHarakatni tanlang yoki 5 xonali kodli xona yarating.",
        "create_room": "➕ Xona yaratish",
        "join_hint": "🔑 Kod orqali kirish: <code>/join KOD</code> (yoki guruhda /group_mafia yozing)",
        "profile": "📊 Profil va do'kon",
        "top": "🏆 Top o'yinchilar",
        "lang_btn": "🌐 Til: UZ",
        "lobby_title": "🎲 <b>Xona:</b> <code>{code}</code>\n👥 O'yinchilar ({count}): {players}\n\n⚙️ <b>Sozlamalar:</b>\n• Rejim: <b>{preset}</b>\n• Taymer: <b>{timer}s</b>\n• Ko'r-ko'rona: <b>{blind}</b>\n• Bustlar: <b>{boosts}</b>",
        "join_btn": "✅ Kirish",
        "leave_btn": "🚪 Chiqish",
        "start_btn": "🚀 O'yinni boshlash",
        "preset_btn": "🎭 Rejim: {preset}",
        "timer_btn": "⏱ Taymer: {timer}s",
        "blind_btn": "🙈 Ko'r-ko'rona: {blind}",
        "boosts_btn": "⚡ Bustlar: {boosts}",
        "min_players": "Boshlash uchun kamida 4 o'yinchi kerak!",
        "role_msg": "🎭 Sizning rolingiz: <b>{role}</b>\n{desc}",
        "night_start": "🌙 <b>Tun {day}.</b> Shahar uxlayapti. Faol rollar shaxsiy xabarda tugmalarni oldi.",
        "day_start": "☀️ <b>Kun {day}.</b> Shahar uyg'ondi.\n{events}\n\nMuhokama va ovoz berish ({timer}s):",
        "vote_prompt": "🗳 Bugun kimni jazolaymiz?",
        "skip_vote": "⏭ Ovoz berishni o'tkazish",
        "night_action": "🌙 Tun {day}. Nishonni tanlang:",
        "frame_btn": "🎭 Tuhmat qilish (o'yinda 1 marta)",
        "afk_kick": "💤 {name} AFK uchun chiqarildi (2 marta harakatsiz).",
        "game_over": "🏁 <b>O'yin tugadi! G'oliblar: {winner}</b>\n\n📜 <b>O'yin tarixi:</b>\n{log}",
        "shop_info": "👤 <b>{name}</b>\n💰 Tangalar: <b>{coins}</b>\n🎮 O'yinlar: {games} | G'alabalar seriyasi: {streak}\n🕊 Tinch aholi: {wp} | 🔫 Mafiya: {wm} | 🔪 Manyak: {ws}\n\n🎒 Inventar:\n• Ikki barobar ovoz: {dv} ta\n• 1-tun qalqoni: {sh} ta",
        "buy_dv": "🗳 Ikki barobar ovoz (50💰)",
        "buy_sh": "🛡 1-tun qalqoni (60💰)",
        "no_coins": "Tangalar yetarli emas!",
        "bought": "Sotib olindi!",
    },
    "en": {
        "welcome": "🎭 <b>Mafia</b>\nChoose an action or create a room with a 5-character code.",
        "create_room": "➕ Create Room",
        "join_hint": "🔑 Join by code: <code>/join CODE</code> (or add bot to a group and send /group_mafia)",
        "profile": "📊 Profile & Shop",
        "top": "🏆 Leaderboard",
        "lang_btn": "🌐 Lang: EN",
        "lobby_title": "🎲 <b>Room:</b> <code>{code}</code>\n👥 Players ({count}): {players}\n\n⚙️ <b>Settings:</b>\n• Preset: <b>{preset}</b>\n• Timer: <b>{timer}s</b>\n• Blind mode: <b>{blind}</b>\n• Boosts: <b>{boosts}</b>",
        "join_btn": "✅ Join",
        "leave_btn": "🚪 Leave",
        "start_btn": "🚀 Start Game",
        "preset_btn": "🎭 Preset: {preset}",
        "timer_btn": "⏱ Timer: {timer}s",
        "blind_btn": "🙈 Blind: {blind}",
        "boosts_btn": "⚡ Boosts: {boosts}",
        "min_players": "At least 4 players required!",
        "role_msg": "🎭 Your role: <b>{role}</b>\n{desc}",
        "night_start": "🌙 <b>Night {day}.</b> The city falls asleep. Active roles received buttons in DM.",
        "day_start": "☀️ <b>Day {day}.</b> The city wakes up.\n{events}\n\nDiscussion & Voting ({timer}s):",
        "vote_prompt": "🗳 Who do we eliminate today?",
        "skip_vote": "⏭ Skip Vote",
        "night_action": "🌙 Night {day}. Choose your target:",
        "frame_btn": "🎭 Frame player (1x per game)",
        "afk_kick": "💤 {name} was kicked for AFK (2 missed phases).",
        "game_over": "🏁 <b>Game Over! Winners: {winner}</b>\n\n📜 <b>Match Log:</b>\n{log}",
        "shop_info": "👤 <b>{name}</b>\n💰 Coins: <b>{coins}</b>\n🎮 Games: {games} | Win Streak: {streak}\n🕊 Town: {wp} | 🔫 Mafia: {wm} | 🔪 Maniac: {ws}\n\n🎒 Inventory:\n• Double Vote: {dv}\n• Night 1 Shield: {sh}",
        "buy_dv": "🗳 Buy Double Vote (50💰)",
        "buy_sh": "🛡 Buy Night 1 Shield (60💰)",
        "no_coins": "Not enough coins!",
        "bought": "Purchased!",
    }
}

ROLES_INFO = {
    "citizen": {"ru": ("Мирный житель", "Вычисляй мафию на дневном голосовании."),
                "uz": ("Tinch aholi", "Kunduzgi ovoz berishda mafiyani toping."),
                "en": ("Citizen", "Find the Mafia during the day vote.")},
    "mafia": {"ru": ("Мафия", "Убивай мирных ночью вместе с командой."),
              "uz": ("Mafiya", "Jamoa bilan tunda tinch aholini yo'q qiling."),
              "en": ("Mafia", "Eliminate citizens at night with your team.")},
    "don": {"ru": ("Дон мафии", "Глава мафии. Раз за игру можешь подставить игрока перед Комиссаром."),
            "uz": ("Mafiya Doni", "Mafiya boshlig'i. O'yinda 1 marta Komissar tekshiruvida o'yinchini mafiya qilib ko'rsata olasiz."),
            "en": ("Mafia Don", "Head of Mafia. Once per game, frame a player to look like Mafia to the Sheriff.")},
    "commissar": {"ru": ("Комиссар", "Проверяй игроков ночью, чтобы найти мафию."),
                  "uz": ("Komissar", "Mafiyani topish uchun tunda o'yinchilarni tekshiring."),
                  "en": ("Commissar", "Investigate players at night to find the Mafia.")},
    "doctor": {"ru": ("Доктор", "Лечи одного игрока каждую ночь."),
               "uz": ("Shifokor", "Har kecha bitta o'yinchini davolang."),
               "en": ("Doctor", "Heal one player each night.")},
    "maniac": {"ru": ("Маньяк", "Играешь сам за себя. Убивай любого ночью, останься последним выжившим."),
               "uz": ("Manyak", "O'zingiz uchun o'ynaysiz. Tunda istalgan odamni o'ldiring."),
               "en": ("Maniac", "Solo killer. Eliminate anyone at night and be the last one standing.")},
    "lover": {"ru": ("Любовница", "Блокируешь ночное действие выбранного игрока."),
              "uz": ("Ma'shuqa", "Tanlangan o'yinchining tungi harakatini bloklaysiz."),
              "en": ("Lover", "Block your target's night action.")},
    "bodyguard": {"ru": ("Телохранитель", "Защищаешь цель ночью, принимая удар на себя."),
                  "uz": ("Tansoqchi", "Tunda nishonni himoya qilasiz va zarbani o'zingizga olasiz."),
                  "en": ("Bodyguard", "Protect a target at night, taking the fatal hit yourself.")},
    "lucky": {"ru": ("Везунчик", "Переживаешь первое ночное покушение (одноразовый щит)."),
              "uz": ("Omadli", "Birinchi tungi hujumdan omon qolasiz."),
              "en": ("Lucky", "Survive the first night attack against you.")},
}


def t(user_id: int, key: str, **kwargs) -> str:
    lang = get_user(user_id)["lang"]
    return TEXTS[lang][key].format(**kwargs)


# ==================== GAME STATE MODELS ====================
@dataclass
class PlayerState:
    user_id: int
    name: str
    role: str = "citizen"
    alive: bool = True
    afk_count: int = 0
    lucky_shield: bool = False
    boost_shield: bool = False
    boost_double_vote: bool = False
    don_frame_used: bool = False


@dataclass
class GameRoom:
    code: str
    host_id: int
    chat_id: Optional[int] = None  # None = DM room, int = Telegram group
    players: Dict[int, PlayerState] = field(default_factory=dict)
    preset: str = "Classic"  # Classic / Chaos / Fast
    timer: int = 60          # 30 / 60 / 90
    blind_mode: bool = False
    boosts_enabled: bool = True
    started: bool = False
    phase: str = "lobby"     # lobby / night / day
    day_num: int = 0
    night_actions: Dict[int, tuple] = field(default_factory=dict)  # actor_id -> (action_type, target_id)
    day_votes: Dict[int, Optional[int]] = field(default_factory=dict)
    match_log: List[str] = field(default_factory=list)
    task: Optional[asyncio.Task] = None


ROOMS: Dict[str, GameRoom] = {}
USER_ROOM: Dict[int, str] = {}


def gen_code() -> str:
    chars = string.ascii_uppercase + string.digits
    while True:
        code = "".join(random.choices(chars, k=5))
        if code not in ROOMS:
            return code


# ==================== KEYBOARDS ====================
def main_menu_kb(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(user_id, "create_room"), callback_data="menu:create")],
        [
            InlineKeyboardButton(text=t(user_id, "profile"), callback_data="menu:profile"),
            InlineKeyboardButton(text=t(user_id, "top"), callback_data="menu:top"),
        ],
        [InlineKeyboardButton(text=t(user_id, "lang_btn"), callback_data="menu:lang")]
    ])


def lobby_kb(room: GameRoom, viewer_id: int) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text=t(viewer_id, "join_btn"), callback_data=f"room:join:{room.code}"),
            InlineKeyboardButton(text=t(viewer_id, "leave_btn"), callback_data=f"room:leave:{room.code}")
        ]
    ]
    if viewer_id == room.host_id:
        rows.append([
            InlineKeyboardButton(text=t(viewer_id, "preset_btn", preset=room.preset), callback_data=f"cfg:preset:{room.code}"),
            InlineKeyboardButton(text=t(viewer_id, "timer_btn", timer=room.timer), callback_data=f"cfg:timer:{room.code}")
        ])
        rows.append([
            InlineKeyboardButton(text=t(viewer_id, "blind_btn", blind="ON" if room.blind_mode else "OFF"), callback_data=f"cfg:blind:{room.code}"),
            InlineKeyboardButton(text=t(viewer_id, "boosts_btn", boosts="ON" if room.boosts_enabled else "OFF"), callback_data=f"cfg:boosts:{room.code}")
        ])
        rows.append([InlineKeyboardButton(text=t(viewer_id, "start_btn"), callback_data=f"room:start:{room.code}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ==================== BROADCAST HELPER ====================
async def broadcast(room: GameRoom, key: str, **kwargs):
    if room.chat_id:
        # Group mode: send in group using host's language
        await bot.send_message(room.chat_id, t(room.host_id, key, **kwargs), parse_mode="HTML")
    else:
        # Room code mode: send personalized message in EACH player's own language!
        for uid in room.players:
            try:
                await bot.send_message(uid, t(uid, key, **kwargs), parse_mode="HTML")
            except Exception:
                pass


# ==================== COMMANDS & MENU ====================
@router.message(Command("start"))
async def cmd_start(msg: Message):
    u = get_user(msg.from_user.id, msg.from_user.first_name)
    args = msg.text.split()
    if len(args) > 1 and args[1].upper() in ROOMS:
        await join_room_logic(msg.from_user.id, msg.from_user.first_name, args[1].upper(), msg)
        return
    await msg.answer(
        f"{t(u['user_id'], 'welcome')}\n\n{t(u['user_id'], 'join_hint')}",
        reply_markup=main_menu_kb(u["user_id"]),
        parse_mode="HTML"
    )


@router.message(Command("join"))
async def cmd_join(msg: Message):
    parts = msg.text.split()
    if len(parts) < 2:
        return await msg.answer("Usage: /join CODE")
    await join_room_logic(msg.from_user.id, msg.from_user.first_name, parts[1].upper(), msg)


@router.message(Command("group_mafia"))
async def cmd_group_mafia(msg: Message):
    if msg.chat.type == "private":
        return await msg.answer("Эта команда для Telegram-групп. В ЛС используйте /start.")
    get_user(msg.from_user.id, msg.from_user.first_name)
    code = gen_code()
    room = GameRoom(code=code, host_id=msg.from_user.id, chat_id=msg.chat.id)
    room.players[msg.from_user.id] = PlayerState(msg.from_user.id, msg.from_user.first_name)
    ROOMS[code] = room
    USER_ROOM[msg.from_user.id] = code
    await send_lobby(room, msg.chat.id, msg.from_user.id)


@router.callback_query(F.data.startswith("menu:"))
async def cb_menu(call: CallbackQuery):
    uid = call.from_user.id
    u = get_user(uid, call.from_user.first_name)
    action = call.data.split(":")[1]

    if action == "lang":
        order = ["ru", "uz", "en"]
        nxt = order[(order.index(u["lang"]) + 1) % 3]
        update_user_field(uid, "lang", nxt)
        await call.message.edit_text(
            f"{t(uid, 'welcome')}\n\n{t(uid, 'join_hint')}",
            reply_markup=main_menu_kb(uid),
            parse_mode="HTML"
        )
    elif action == "create":
        code = gen_code()
        room = GameRoom(code=code, host_id=uid, chat_id=None)
        room.players[uid] = PlayerState(uid, call.from_user.first_name)
        ROOMS[code] = room
        USER_ROOM[uid] = code
        await send_lobby(room, uid, uid)
    elif action == "profile":
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t(uid, "buy_dv"), callback_data="shop:dv")],
            [InlineKeyboardButton(text=t(uid, "buy_sh"), callback_data="shop:sh")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:back")]
        ])
        await call.message.edit_text(
            t(uid, "shop_info",
              name=u["name"], coins=u["coins"], games=u["games"], streak=u["streak"],
              wp=u["wins_peace"], wm=u["wins_mafia"], ws=u["wins_solo"],
              dv=u["item_double_vote"], sh=u["item_shield"]),
            reply_markup=kb,
            parse_mode="HTML"
        )
    elif action == "top":
        cur.execute("SELECT name, wins_peace + wins_mafia + wins_solo AS w, coins FROM users ORDER BY w DESC LIMIT 10")
        rows = cur.fetchall()
        board = "\n".join([f"{i+1}. <b>{r[0]}</b> — {r[1]} 🏆 ({r[2]}💰)" for i, r in enumerate(rows)]) or "Empty"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:back")]])
        await call.message.edit_text(f"🏆 <b>TOP 10:</b>\n\n{board}", reply_markup=kb, parse_mode="HTML")
    elif action == "back":
        await call.message.edit_text(
            f"{t(uid, 'welcome')}\n\n{t(uid, 'join_hint')}",
            reply_markup=main_menu_kb(uid),
            parse_mode="HTML"
        )
    await call.answer()


@router.callback_query(F.data.startswith("shop:"))
async def cb_shop(call: CallbackQuery):
    uid = call.from_user.id
    u = get_user(uid)
    item = call.data.split(":")[1]
    cost = 50 if item == "dv" else 60
    if u["coins"] < cost:
        return await call.answer(t(uid, "no_coins"), show_alert=True)
    update_user_field(uid, "coins", u["coins"] - cost)
    field_name = "item_double_vote" if item == "dv" else "item_shield"
    update_user_field(uid, field_name, u[field_name] + 1)
    await call.answer(t(uid, "bought"), show_alert=True)
    # Refresh profile
    call.data = "menu:profile"
    await cb_menu(call)


# ==================== LOBBY & SETTINGS ====================
async def send_lobby(room: GameRoom, chat_id: int, viewer_id: int):
    names = ", ".join([p.name for p in room.players.values()]) or "—"
    text = t(
        viewer_id, "lobby_title",
        code=room.code, count=len(room.players), players=names,
        preset=room.preset, timer=room.timer,
        blind="ON" if room.blind_mode else "OFF",
        boosts="ON" if room.boosts_enabled else "OFF"
    )
    await bot.send_message(chat_id, text, reply_markup=lobby_kb(room, viewer_id), parse_mode="HTML")


async def join_room_logic(uid: int, name: str, code: str, msg_or_call):
    get_user(uid, name)
    room = ROOMS.get(code)
    if not room or room.started:
        text = "❌ Комната не найдена или игра уже идёт."
        if isinstance(msg_or_call, Message):
            return await msg_or_call.answer(text)
        return await msg_or_call.answer(text, show_alert=True)
    room.players[uid] = PlayerState(uid, name)
    USER_ROOM[uid] = code
    if room.chat_id:
        await send_lobby(room, room.chat_id, room.host_id)
    else:
        for pid in room.players:
            await send_lobby(room, pid, pid)


@router.callback_query(F.data.startswith("cfg:"))
async def cb_config(call: CallbackQuery):
    _, param, code = call.data.split(":")
    room = ROOMS.get(code)
    if not room or call.from_user.id != room.host_id:
        return await call.answer()

    if param == "preset":
        presets = ["Classic", "Chaos", "Fast"]
        room.preset = presets[(presets.index(room.preset) + 1) % 3]
        if room.preset == "Fast":
            room.timer = 30
    elif param == "timer":
        timers = [30, 60, 90]
        room.timer = timers[(timers.index(room.timer) + 1) % 3]
    elif param == "blind":
        room.blind_mode = not room.blind_mode
    elif param == "boosts":
        room.boosts_enabled = not room.boosts_enabled

    names = ", ".join([p.name for p in room.players.values()])
    await call.message.edit_text(
        t(call.from_user.id, "lobby_title",
          code=room.code, count=len(room.players), players=names,
          preset=room.preset, timer=room.timer,
          blind="ON" if room.blind_mode else "OFF",
          boosts="ON" if room.boosts_enabled else "OFF"),
        reply_markup=lobby_kb(room, call.from_user.id),
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data.startswith("room:"))
async def cb_room(call: CallbackQuery):
    _, action, code = call.data.split(":")
    room = ROOMS.get(code)
    uid = call.from_user.id
    if not room:
        return await call.answer("Room expired", show_alert=True)

    if action == "join":
        await join_room_logic(uid, call.from_user.first_name, code, call)
    elif action == "leave":
        room.players.pop(uid, None)
        USER_ROOM.pop(uid, None)
        await call.answer("Left room")
    elif action == "start":
        if uid != room.host_id:
            return await call.answer()
        if len(room.players) < 4:
            return await call.answer(t(uid, "min_players"), show_alert=True)
        await start_game(room)
    await call.answer()


# ==================== ROLE ASSIGNMENT & GAME LOOP ====================
def assign_roles(room: GameRoom):
    pids = list(room.players.keys())
    random.shuffle(pids)
    n = len(pids)

    if room.preset == "Chaos" and n >= 6:
        pool = ["don", "mafia", "commissar", "doctor", "maniac", "lover", "bodyguard", "lucky"]
    else:
        pool = ["don", "commissar", "doctor"]
        if n >= 6:
            pool.append("mafia")
        if n >= 7:
            pool.append("lover")
        if n >= 8:
            pool.append("maniac")

    while len(pool) < n:
        pool.append("citizen")
    pool = pool[:n]
    random.shuffle(pool)

    for pid, role in zip(pids, pool):
        p = room.players[pid]
        p.role = role
        if role == "lucky":
            p.lucky_shield = True
        if room.boosts_enabled:
            u = get_user(pid)
            if u["item_shield"] > 0:
                p.boost_shield = True
                update_user_field(pid, "item_shield", u["item_shield"] - 1)
            if u["item_double_vote"] > 0:
                p.boost_double_vote = True
                update_user_field(pid, "item_double_vote", u["item_double_vote"] - 1)


async def start_game(room: GameRoom):
    room.started = True
    assign_roles(room)
    for pid, p in room.players.items():
        lang = get_user(pid)["lang"]
        r_name, r_desc = ROLES_INFO[p.role][lang]
        try:
            await bot.send_message(pid, t(pid, "role_msg", role=r_name, desc=r_desc), parse_mode="HTML")
        except Exception:
            pass
    room.task = asyncio.create_task(game_loop(room))


async def game_loop(room: GameRoom):
    while room.started:
        # --- NIGHT PHASE ---
        room.day_num += 1
        room.phase = "night"
        room.night_actions.clear()
        await broadcast(room, "night_start", day=room.day_num)
        await send_night_buttons(room)
        await asyncio.sleep(room.timer // 2)
        events = resolve_night(room)

        winner = check_winner(room)
        if winner:
            await finish_game(room, winner)
            return

        # --- DAY PHASE ---
        room.phase = "day"
        room.day_votes.clear()
        await broadcast(room, "day_start", day=room.day_num, events="\n".join(events) or "Без потерь.", timer=room.timer)
        await send_day_vote_buttons(room)
        await asyncio.sleep(room.timer)
        resolve_day(room)

        winner = check_winner(room)
        if winner:
            await finish_game(room, winner)
            return


# ==================== NIGHT ACTIONS ====================
async def send_night_buttons(room: GameRoom):
    alive = [p for p in room.players.values() if p.alive]
    active_roles = {"mafia", "don", "commissar", "doctor", "maniac", "lover", "bodyguard"}

    for p in alive:
        if p.role not in active_roles:
            continue
        rows = []
        for target in alive:
            if target.user_id == p.user_id and p.role not in {"doctor"}:
                continue
            rows.append([InlineKeyboardButton(
                text=target.name,
                callback_data=f"night:{room.code}:act:{target.user_id}"
            )])
            if p.role == "don" and not p.don_frame_used and target.role not in {"mafia", "don"}:
                rows.append([InlineKeyboardButton(
                    text=f"🎭 {target.name}",
                    callback_data=f"night:{room.code}:frame:{target.user_id}"
                )])
        try:
            await bot.send_message(
                p.user_id,
                t(p.user_id, "night_action", day=room.day_num),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
            )
        except Exception:
            pass


@router.callback_query(F.data.startswith("night:"))
async def cb_night(call: CallbackQuery):
    _, code, act, target_s = call.data.split(":")
    room = ROOMS.get(code)
    uid = call.from_user.id
    if not room or room.phase != "night" or uid not in room.players or not room.players[uid].alive:
        return await call.answer()

    target_id = int(target_s)
    if act == "frame":
        room.players[uid].don_frame_used = True
    room.night_actions[uid] = (act, target_id)
    await call.message.edit_text(f"✅ Выбор принят: <b>{room.players[target_id].name}</b>", parse_mode="HTML")
    await call.answer()


def resolve_night(room: GameRoom) -> List[str]:
    events = []
    blocked: Set[int] = set()
    healed: Set[int] = set()
    guarded: Dict[int, int] = {}  # target_id -> bodyguard_id
    framed: Set[int] = set()
    kills: List[tuple] = []  # (killer_role, target_id)

    # AFK check for active night roles
    for p in room.players.values():
        if p.alive and p.role in {"mafia", "don", "commissar", "doctor", "maniac", "lover", "bodyguard"}:
            if p.user_id not in room.night_actions:
                p.afk_count += 1
            else:
                p.afk_count = 0

    # 1. Lover blocks first
    for actor_id, (act, target_id) in room.night_actions.items():
        actor = room.players[actor_id]
        if actor.role == "lover":
            blocked.add(target_id)
            room.match_log.append(f"Ночь {room.day_num}: Любовница заблокировала {room.players[target_id].name}")

    # 2. Other actions
    for actor_id, (act, target_id) in room.night_actions.items():
        if actor_id in blocked:
            continue
        actor = room.players[actor_id]
        target = room.players[target_id]

        if actor.role == "doctor":
            healed.add(target_id)
            room.match_log.append(f"Ночь {room.day_num}: Доктор лечил {target.name}")
        elif actor.role == "bodyguard":
            guarded[target_id] = actor_id
            room.match_log.append(f"Ночь {room.day_num}: Телохранитель охранял {target.name}")
        elif actor.role in {"mafia", "don"}:
            if act == "frame":
                framed.add(target_id)
                room.match_log.append(f"Ночь {room.day_num}: Дон подставил {target.name}")
            else:
                kills.append(("Мафия", target_id))
        elif actor.role == "maniac":
            kills.append(("Маньяк", target_id))
        elif actor.role == "commissar":
            is_maf = (target.role in {"mafia", "don"}) or (target_id in framed)
            res = "🔫 МАФИЯ!" if is_maf else "🕊 Мирный"
            room.match_log.append(f"Ночь {room.day_num}: Комиссар проверил {target.name} ({res})")
            asyncio.create_task(bot.send_message(actor_id, f"🔍 {target.name}: <b>{res}</b>", parse_mode="HTML"))

    # 3. Resolve kills
    for source, target_id in kills:
        target = room.players[target_id]
        if not target.alive:
            continue
        if target_id in healed:
            events.append(f"💉 Доктор спас <b>{target.name}</b>!")
            continue
        if room.day_num == 1 and target.boost_shield:
            target.boost_shield = False
            events.append(f"🛡 <b>{target.name}</b> выжил благодаря щиту первой ночи!")
            continue
        if target.lucky_shield:
            target.lucky_shield = False
            events.append(f"🍀 Везунчик <b>{target.name}</b> чудом пережил покушение!")
            continue
        if target_id in guarded:
            bg = room.players[guarded[target_id]]
            bg.alive = False
            events.append(f"🛡 Телохранитель <b>{bg.name}</b> погиб, закрыв собой <b>{target.name}</b>!")
            room.match_log.append(f"Ночь {room.day_num}: Телохранитель {bg.name} погиб за {target.name}")
            continue

        target.alive = False
        role_reveal = "" if room.blind_mode else f" ({ROLES_INFO[target.role]['ru'][0]})"
        events.append(f"💀 Ночью убит <b>{target.name}</b>{role_reveal}.")
        room.match_log.append(f"Ночь {room.day_num}: {source} убил(а) {target.name}")

    return events


# ==================== DAY VOTING ====================
async def send_day_vote_buttons(room: GameRoom):
    alive = [p for p in room.players.values() if p.alive]
    rows = [[InlineKeyboardButton(text=p.name, callback_data=f"vote:{room.code}:{p.user_id}")] for p in alive]
    rows.append([InlineKeyboardButton(text="⏭ Skip", callback_data=f"vote:{room.code}:0")])
    kb = InlineKeyboardMarkup(inline_keyboard=rows)

    if room.chat_id:
        await bot.send_message(room.chat_id, t(room.host_id, "vote_prompt"), reply_markup=kb)
    else:
        for p in alive:
            try:
                await bot.send_message(p.user_id, t(p.user_id, "vote_prompt"), reply_markup=kb)
            except Exception:
                pass


@router.callback_query(F.data.startswith("vote:"))
async def cb_vote(call: CallbackQuery):
    _, code, target_s = call.data.split(":")
    room = ROOMS.get(code)
    uid = call.from_user.id
    if not room or room.phase != "day" or uid not in room.players or not room.players[uid].alive:
        return await call.answer()

    target_id = int(target_s)
    room.day_votes[uid] = None if target_id == 0 else target_id
    await call.answer("✅ Голос учтён!")


def resolve_day(room: GameRoom):
    tally: Dict[int, int] = {}
    for p in room.players.values():
        if not p.alive:
            continue
        if p.user_id not in room.day_votes:
            p.afk_count += 1
            if p.afk_count >= 2:
                p.alive = False
                room.match_log.append(f"День {room.day_num}: {p.name} удалён за АФК")
                asyncio.create_task(broadcast(room, "afk_kick", name=p.name))
            continue

        p.afk_count = 0
        target_id = room.day_votes[p.user_id]
        if target_id:
            weight = 2 if (room.day_num == 1 and p.boost_double_vote) else 1
            tally[target_id] = tally.get(target_id, 0) + weight

    if not tally:
        room.match_log.append(f"День {room.day_num}: Город никого не казнил.")
        return

    top_target, top_votes = max(tally.items(), key=lambda x: x[1])
    # Check tie
    if list(tally.values()).count(top_votes) > 1:
        room.match_log.append(f"День {room.day_num}: Ничья на голосовании.")
        return

    victim = room.players[top_target]
    victim.alive = False
    role_reveal = "" if room.blind_mode else f" ({ROLES_INFO[victim.role]['ru'][0]})"
    room.match_log.append(f"День {room.day_num}: Казнён {victim.name}{role_reveal}")
    asyncio.create_task(bot.send_message(
        room.chat_id or room.host_id,
        f"⚖️ По итогам голосования казнён <b>{victim.name}</b>{role_reveal}.",
        parse_mode="HTML"
    ))


# ==================== WIN CONDITION & REWARDS ====================
def check_winner(room: GameRoom) -> Optional[str]:
    alive = [p for p in room.players.values() if p.alive]
    mafia = [p for p in alive if p.role in {"mafia", "don"}]
    maniac = [p for p in alive if p.role == "maniac"]
    town = [p for p in alive if p.role not in {"mafia", "don", "maniac"}]

    if not mafia and not maniac:
        return "Peace"
    if len(mafia) >= len(town) + len(maniac) and not maniac:
        return "Mafia"
    if len(maniac) == 1 and len(alive) <= 2 and not mafia:
        return "Maniac"
    return None


async def finish_game(room: GameRoom, winner: str):
    room.started = False
    for pid, p in room.players.items():
        u = get_user(pid)
        update_user_field(pid, "games", u["games"] + 1)
        won = (
            (winner == "Peace" and p.role not in {"mafia", "don", "maniac"}) or
            (winner == "Mafia" and p.role in {"mafia", "don"}) or
            (winner == "Maniac" and p.role == "maniac")
        )
        if won:
            col = {"Peace": "wins_peace", "Mafia": "wins_mafia", "Maniac": "wins_solo"}[winner]
            update_user_field(pid, col, u[col] + 1)
            update_user_field(pid, "coins", u["coins"] + 40)
            update_user_field(pid, "streak", u["streak"] + 1)
        else:
            update_user_field(pid, "coins", u["coins"] + 10)
            update_user_field(pid, "streak", 0)
        USER_ROOM.pop(pid, None)

    log_text = "\n".join(room.match_log) or "—"
    await broadcast(room, "game_over", winner=winner, log=log_text)
    ROOMS.pop(room.code, None)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
