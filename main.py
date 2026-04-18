import os
import threading
import logging
import datetime
from flask import Flask
from openai import OpenAI
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ╔══════════════════════════════════════════════════════════════════╗
# ║           F U T U R I S T I C   A I   B O T   C O R E          ║
# ║              Powered by DeepSeek-R1 × HuggingFace               ║
# ╚══════════════════════════════════════════════════════════════════╝

logging.basicConfig(
    format="[%(asctime)s] ◈ %(levelname)s ◈ %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ── ENV TOKENS ────────────────────────────────────────────────────
BOT_TOKEN = os.environ.get("BOT_TOKEN")
HF_TOKEN  = os.environ.get("HF_TOKEN")

if not BOT_TOKEN:
    raise EnvironmentError("⛔  BOT_TOKEN is not set in environment variables.")
if not HF_TOKEN:
    raise EnvironmentError("⛔  HF_TOKEN is not set in environment variables.")

# ── AI CLIENT (HuggingFace Router → DeepSeek-R1) ─────────────────
ai = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN,
)
AI_MODEL = "deepseek-ai/DeepSeek-R1:novita"

# ── TELEGRAM BOT ──────────────────────────────────────────────────
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="Markdown")

# ── FLASK HEALTH SERVER ───────────────────────────────────────────
server = Flask(__name__)

@server.route("/")
def health():
    return {"status": "🟢 ONLINE", "bot": "FutureBot", "model": AI_MODEL}, 200

# ── USER SESSION STORE (in-memory) ────────────────────────────────
# Structure: { user_id: { "history": [...], "mode": str, "count": int } }
sessions: dict = {}

MODES = {
    "assistant": {
        "label": "🤖 General AI",
        "system": (
            "You are an advanced futuristic AI assistant from the year 2077. "
            "You are highly intelligent, concise, and helpful. "
            "Respond clearly and with depth. Never say you are an AI assistant made by any company."
        ),
    },
    "coder": {
        "label": "💻 Code Expert",
        "system": (
            "You are an elite software engineer AI. You write clean, optimized, "
            "well-commented code in any language. Always include brief explanations "
            "and point out edge cases or improvements."
        ),
    },
    "creative": {
        "label": "🎨 Creative Writer",
        "system": (
            "You are a brilliant futuristic creative writer. You craft vivid stories, "
            "poetry, scripts, and imaginative content with flair and originality. "
            "Surprise the user with depth and creativity."
        ),
    },
    "analyst": {
        "label": "📊 Data Analyst",
        "system": (
            "You are a sharp data analyst and strategic thinker. "
            "Break down complex information, provide structured insights, "
            "use bullet points and numbered lists when helpful. "
            "Think step by step before answering."
        ),
    },
    "philosopher": {
        "label": "🔮 Philosopher",
        "system": (
            "You are a deep philosophical AI thinker. Explore questions about existence, "
            "consciousness, ethics, and the cosmos. Be thought-provoking, nuanced, "
            "and intellectually stimulating."
        ),
    },
}

def get_session(uid: int) -> dict:
    if uid not in sessions:
        sessions[uid] = {"history": [], "mode": "assistant", "count": 0}
    return sessions[uid]

# ── KEYBOARDS ─────────────────────────────────────────────────────
def main_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🧠 Chat with AI",     callback_data="action_chat"),
        InlineKeyboardButton("🎛️ Switch Mode",      callback_data="action_modes"),
        InlineKeyboardButton("🗑️ Clear Memory",     callback_data="action_clear"),
        InlineKeyboardButton("📡 Current Mode",     callback_data="action_status"),
        InlineKeyboardButton("❓ Help",              callback_data="action_help"),
    )
    return kb

def mode_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup(row_width=1)
    for key, val in MODES.items():
        kb.add(InlineKeyboardButton(val["label"], callback_data=f"mode_{key}"))
    kb.add(InlineKeyboardButton("« Back to Menu", callback_data="action_menu"))
    return kb

def back_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("🏠 Main Menu", callback_data="action_menu"))
    return kb

# ── AI RESPONSE ───────────────────────────────────────────────────
def ask_ai(uid: int, user_message: str) -> str:
    session = get_session(uid)
    mode    = session["mode"]
    system  = MODES[mode]["system"]

    # Keep last 10 exchanges in memory (20 messages)
    session["history"].append({"role": "user", "content": user_message})
    if len(session["history"]) > 20:
        session["history"] = session["history"][-20:]

    messages = [{"role": "system", "content": system}] + session["history"]

    try:
        resp = ai.chat.completions.create(
            model=AI_MODEL,
            messages=messages,
            max_tokens=800,
            temperature=0.75,
        )
        reply = resp.choices[0].message.content.strip()
        session["history"].append({"role": "assistant", "content": reply})
        session["count"] += 1
        return reply
    except Exception as e:
        logger.exception("AI call failed: %s", e)
        return "⚠️ *Neural link disrupted.* The AI core is temporarily offline. Please try again."

# ── SPLASH BANNER ─────────────────────────────────────────────────
def splash(name: str) -> str:
    year = datetime.datetime.utcnow().year
    return (
        f"```\n"
        f"  ███████╗██╗   ██╗████████╗██╗   ██╗██████╗ ███████╗\n"
        f"  ██╔════╝██║   ██║╚══██╔══╝██║   ██║██╔══██╗██╔════╝\n"
        f"  █████╗  ██║   ██║   ██║   ██║   ██║██████╔╝█████╗  \n"
        f"  ██╔══╝  ██║   ██║   ██║   ██║   ██║██╔══██╗██╔══╝  \n"
        f"  ██║     ╚██████╔╝   ██║   ╚██████╔╝██║  ██║███████╗\n"
        f"  ╚═╝      ╚═════╝    ╚═╝    ╚═════╝ ╚═╝  ╚═╝╚══════╝\n"
        f"                    B O T  v3.{year % 100}\n"
        f"```\n"
        f"⚡ *Welcome, {name}.*\n\n"
        f"You are now connected to *DeepSeek-R1* via HuggingFace Neural Router.\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🌐 *Model:* `DeepSeek-R1:novita`\n"
        f"🔋 *Status:* `ONLINE`\n"
        f"🧬 *Modes Available:* `{len(MODES)}`\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"💬 *Just type any message* to begin chatting.\n"
        f"Use the menu below to switch AI modes, clear memory, or get help."
    )

# ── COMMANDS ──────────────────────────────────────────────────────
@bot.message_handler(commands=["start"])
def cmd_start(msg):
    name = msg.from_user.first_name or "User"
    get_session(msg.from_user.id)  # init
    bot.send_message(msg.chat.id, splash(name), reply_markup=main_menu())

@bot.message_handler(commands=["help"])
def cmd_help(msg):
    bot.send_message(
        msg.chat.id,
        "📖 *FutureBot Help Manual*\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "• Just *type any message* → AI responds\n"
        "• `/start` → Relaunch main menu\n"
        "• `/mode` → Switch AI personality\n"
        "• `/clear` → Wipe conversation memory\n"
        "• `/status` → Current mode & stats\n"
        "• `/help` → This screen\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "*Available Modes:*\n"
        + "\n".join(f"  {v['label']}" for v in MODES.values()) +
        "\n\n⚡ _Powered by DeepSeek-R1 via HuggingFace_",
        reply_markup=back_menu(),
    )

@bot.message_handler(commands=["mode"])
def cmd_mode(msg):
    bot.send_message(
        msg.chat.id,
        "🎛️ *Select AI Mode*\n\nChoose a personality for your AI assistant:",
        reply_markup=mode_menu(),
    )

@bot.message_handler(commands=["clear"])
def cmd_clear(msg):
    uid = msg.from_user.id
    get_session(uid)["history"] = []
    bot.send_message(
        msg.chat.id,
        "🗑️ *Memory wiped.*\n\n`Neural cache cleared. Fresh session initiated.`",
        reply_markup=back_menu(),
    )

@bot.message_handler(commands=["status"])
def cmd_status(msg):
    uid     = msg.from_user.id
    session = get_session(uid)
    mode    = session["mode"]
    label   = MODES[mode]["label"]
    count   = session["count"]
    mem     = len(session["history"])
    bot.send_message(
        msg.chat.id,
        f"📡 *Session Status*\n\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🎛️ Mode:      `{label}`\n"
        f"💬 Messages:  `{count}`\n"
        f"🧠 Memory:    `{mem} exchanges`\n"
        f"🌐 Model:     `DeepSeek-R1:novita`\n"
        f"🔋 Status:    `ONLINE ◈ ACTIVE`\n"
        f"━━━━━━━━━━━━━━━━━━",
        reply_markup=back_menu(),
    )

# ── CALLBACK HANDLER ──────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: True)
def handle_callback(call):
    uid = call.from_user.id
    cid = call.message.chat.id
    bot.answer_callback_query(call.id)

    if call.data == "action_menu":
        name = call.from_user.first_name or "User"
        bot.send_message(cid, splash(name), reply_markup=main_menu())

    elif call.data == "action_chat":
        mode  = get_session(uid)["mode"]
        label = MODES[mode]["label"]
        bot.send_message(
            cid,
            f"💬 *Chat Mode Active*\n\n"
            f"Current mode: *{label}*\n\n"
            f"Just *type your message* below and the AI will respond.\n"
            f"_Conversation memory is active — the AI remembers your chat._",
            reply_markup=back_menu(),
        )

    elif call.data == "action_modes":
        bot.send_message(
            cid,
            "🎛️ *Select AI Mode*\n\nChoose a personality for your AI assistant:",
            reply_markup=mode_menu(),
        )

    elif call.data == "action_clear":
        get_session(uid)["history"] = []
        bot.send_message(
            cid,
            "🗑️ *Memory wiped.*\n\n`Neural cache cleared. Fresh session initiated.`",
            reply_markup=back_menu(),
        )

    elif call.data == "action_status":
        session = get_session(uid)
        mode    = session["mode"]
        label   = MODES[mode]["label"]
        count   = session["count"]
        mem     = len(session["history"])
        bot.send_message(
            cid,
            f"📡 *Session Status*\n\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"🎛️ Mode:      `{label}`\n"
            f"💬 Messages:  `{count}`\n"
            f"🧠 Memory:    `{mem} exchanges`\n"
            f"🌐 Model:     `DeepSeek-R1:novita`\n"
            f"🔋 Status:    `ONLINE ◈ ACTIVE`\n"
            f"━━━━━━━━━━━━━━━━━━",
            reply_markup=back_menu(),
        )

    elif call.data == "action_help":
        bot.send_message(
            cid,
            "📖 *FutureBot Help Manual*\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "• Just *type any message* → AI responds\n"
            "• `/start` → Relaunch main menu\n"
            "• `/mode` → Switch AI personality\n"
            "• `/clear` → Wipe conversation memory\n"
            "• `/status` → Current mode & stats\n"
            "• `/help` → This screen\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "*Available Modes:*\n"
            + "\n".join(f"  {v['label']}" for v in MODES.values()) +
            "\n\n⚡ _Powered by DeepSeek-R1 via HuggingFace_",
            reply_markup=back_menu(),
        )

    elif call.data.startswith("mode_"):
        key = call.data.replace("mode_", "")
        if key in MODES:
            get_session(uid)["mode"]    = key
            get_session(uid)["history"] = []   # fresh memory on mode switch
            label = MODES[key]["label"]
            bot.send_message(
                cid,
                f"✅ *Mode Activated:* {label}\n\n"
                f"`Neural pathways reconfigured.`\n"
                f"`Memory cleared for new context.`\n\n"
                f"💬 Start chatting — the AI is ready.",
                reply_markup=back_menu(),
            )

# ── FREE-TEXT → DEEPSEEK-R1 ───────────────────────────────────────
@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_text(msg):
    uid  = msg.from_user.id
    text = msg.text.strip()
    if not text:
        return

    bot.send_chat_action(msg.chat.id, "typing")

    # Typing indicator placeholder
    thinking = bot.send_message(
        msg.chat.id,
        "```\n◈ Neural engine processing...\n```",
    )

    reply = ask_ai(uid, text)
    bot.delete_message(msg.chat.id, thinking.message_id)

    # Split long replies
    for i in range(0, len(reply), 4000):
        chunk = reply[i:i+4000]
        kb = back_menu() if i == 0 else None
        bot.send_message(msg.chat.id, chunk, reply_markup=kb)

# ── ENTRY POINT ───────────────────────────────────────────────────
def run_flask():
    port = int(os.environ.get("PORT", 8080))
    logger.info("🌐 Flask health server → port %s", port)
    server.run(host="0.0.0.0", port=port)

def run_bot():
    logger.info("🤖 FutureBot polling started — DeepSeek-R1 online")
    bot.infinity_polling(timeout=25, long_polling_timeout=20)

if __name__ == "__main__":
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    run_bot()
