import sqlite3
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

# ----------------------------------------------------
# 🔧 CONFIG — EDIT THESE 👇
BOT_TOKEN = "8433734732:AAGhw6Ioa2N37hgxDQtCPd-Ros7L434fUK4"
ADMIN_USERNAME = "MinexxProo"
ADMIN_ID = 5692210187    # ← Your Telegram ID here
# ----------------------------------------------------

# Global
giveaway_status = False
winner_limit = 0
ask_winner_limit = False
pickup_mode = False


# ================= DATABASE ====================
def db():
    return sqlite3.connect("data.db")


def setup():
    con = db()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS participants(
        user_id INTEGER PRIMARY KEY,
        username TEXT
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS winners(
        user_id INTEGER PRIMARY KEY,
        username TEXT
    );
    """)

    con.commit()
    con.close()


setup()


# ============ HELPERS =================
def is_admin(update: Update):
    return update.effective_user.id == ADMIN_ID


def add_participant(uid, uname):
    con = db()
    cur = con.cursor()
    try:
        cur.execute("INSERT INTO participants (user_id, username) VALUES (?,?)", (uid, uname))
    except:
        pass
    con.commit()
    con.close()


def check_participant(uid):
    con = db()
    cur = con.cursor()
    cur.execute("SELECT * FROM participants WHERE user_id=?", (uid,))
    res = cur.fetchone()
    con.close()
    return res is not None


def add_winner(uid, uname):
    con = db()
    cur = con.cursor()
    try:
        cur.execute("INSERT INTO winners (user_id, username) VALUES (?,?)", (uid, uname))
    except:
        pass
    con.commit()
    con.close()


def get_all_participants():
    con = db()
    cur = con.cursor()
    cur.execute("SELECT user_id, username FROM participants")
    rows = cur.fetchall()
    con.close()
    return rows


def get_all_winners():
    con = db()
    cur = db().cursor()
    cur.execute("SELECT user_id, username FROM winners")
    rows = cur.fetchall()
    con.close()
    return rows


def clear_db():
    con = db()
    cur = con.cursor()
    cur.execute("DELETE FROM participants")
    cur.execute("DELETE FROM winners")
    con.commit()
    con.close()


# ============= COMMANDS ================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    # ADMIN VIEW
    if is_admin(update):
        await update.message.reply_text(
            f"Welcome to your Bot @{ADMIN_USERNAME}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("/help", callback_data="help_menu")]
            ])
        )
        return

    # USER VIEW
    btn = InlineKeyboardMarkup([
        [InlineKeyboardButton("💐 Join Giveaway Now 🌹", callback_data="join")]
    ])

    await update.message.reply_text(
        f"Hello @{user.username} 🎉\n"
        f"🆔 User ID: {user.id}\n\n"
        f"📩 To participate in the giveaway,\n"
        f"👉 Please 👇 Tap the button!\n\n"
        f"┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
        f"🚀🌟 Join the Giveaway Now!\n"
        f"🎁🏆 Don’t miss your chance to win!\n"
        f"┗━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        f"✅ If you are selected as a winner,\n"
        f"you will be notified instantly!\n\n"
        f"💬 If you need help, contact:\n"
        f"👉 @{ADMIN_USERNAME}",
        reply_markup=btn
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    await update.message.reply_text(
        "/on - Start Giveaway\n"
        "/off - Stop Giveaway\n"
        "/pickup - Pick Winners\n"
        "/allwinner - List All Winners\n"
        "/reset - Clear all data\n"
        "/help - Show this"
    )


async def on_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global giveaway_status, ask_winner_limit

    if not is_admin(update):
        return

    giveaway_status = True
    ask_winner_limit = True

    await update.message.reply_text(
        "✅ Giveaway Started!\n\n"
        "How many winners do you want?\n(1 to 100000)"
    )


async def off_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global giveaway_status
    if not is_admin(update):
        return

    giveaway_status = False
    await update.message.reply_text("✅ Giveaway Closed!")


async def reset_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    clear_db()
    await update.message.reply_text("✅ All Data Cleared!")


async def allwinner_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    winners = get_all_winners()
    if not winners:
        await update.message.reply_text("No winners yet.")
        return

    text = "🎉 ALL WINNERS LIST\n\n"
    c = 1
    for uid, uname in winners:
        text += f"#{c} @{uname} | {uid}\n"
        c += 1

    await update.message.reply_text(text)


async def pickup_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global pickup_mode
    if not is_admin(update):
        return

    pickup_mode = True
    await update.message.reply_text(
        "How many winners do you want to pick?\n(1 to 100000)"
    )


# ========== MESSAGES LISTENER ==========
async def text_listener(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global ask_winner_limit, winner_limit, pickup_mode

    user = update.effective_user
    text = update.message.text

    # Setting winner limit after /on
    if ask_winner_limit and is_admin(update):
        try:
            winner_limit = int(text)
        except:
            await update.message.reply_text("Invalid number.")
            return

        ask_winner_limit = False
        await update.message.reply_text(f"✅ Winner limit set to: {winner_limit}")
        return

    # /pickup count input
    if pickup_mode and is_admin(update):
        try:
            pick_n = int(text)
        except:
            await update.message.reply_text("Invalid number.")
            return

        pickup_mode = False

        # Get participants
        users = get_all_participants()
        if not users:
            await update.message.reply_text("No participants!")
            return

        random.shuffle(users)
        winners = users[:pick_n]

        # Save winners
        win_text = "🎉 WINNER LIST\n\n"
        count = 1
        for uid, uname in winners:
            add_winner(uid, uname)
            win_text += f"#{count} @{uname} | {uid}\n"
            count += 1

        # Ask approval
        btn = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ Approve", callback_data="apw"),
                InlineKeyboardButton("❌ Reject", callback_data="rej"),
            ]
        ])

        context.user_data["picked"] = winners

        await update.message.reply_text(
            win_text,
            reply_markup=btn
        )


# ========== CALLBACK BUTTONS ==========
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global giveaway_status

    query = update.callback_query
    await query.answer()
    data = query.data
    user = query.from_user

    # JOIN
    if data == "join":
        if not giveaway_status:
            await query.message.reply_text(
                "⛔️ ❌ GIVEAWAY CLOSED ❌ ⛔️\n"
                "━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"📩 Contact Admin:\n👉 @{ADMIN_USERNAME}\n\n"
                "💫 Please try another Giveaway!\n"
                "━━━━━━━━━━━━━━━━━━━━━━━"
            )
            return

        if check_participant(user.id):
            await query.message.reply_text(
                "┏━━━━━━━━━━━━━━━━━━━┓\n"
                "🏆 You’ve already won this giveaway!\n\n"
                "⚖️ To keep things fair, repeat participation isn’t allowed.\n"
                "🙏 Thank you for understanding!\n\n"
                f"📩 Admin Support: @{ADMIN_USERNAME}\n"
                "┗━━━━━━━━━━━━━━━━━━━┛"
            )
            return

        add_participant(user.id, user.username)

        # Send to admin
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "🎉 New Participant Joined!\n\n"
                f"👤 Username: @{user.username}\n"
                f"🆔 User ID: {user.id}"
            )
        )

        await query.message.reply_text("✅ You joined the giveaway!")
        return

    # Approval
    if data == "apw" and is_admin(update):
        winners = context.user_data.get("picked", [])
        for uid, uname in winners:
            try:
                await context.bot.send_message(
                    chat_id=uid,
                    text=(
                        "🎉 CONGRATULATIONS! 🎉\n"
                        "You are one of the WINNERS of our Giveaway! 🏆\n\n"
                        f"📩 Contact Admin to claim your reward:\n👉 @{ADMIN_USERNAME}\n\n"
                        "💙 Hosted by: Power Point Break"
                    )
                )
            except:
                pass

        await query.message.reply_text("✅ Winners notified!")
        return

    if data == "rej" and is_admin(update):
        await query.message.reply_text("❌ Cancelled!")
        return


# ============ RUN BOT =============
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("on", on_cmd))
    app.add_handler(CommandHandler("off", off_cmd))
    app.add_handler(CommandHandler("pickup", pickup_cmd))
    app.add_handler(CommandHandler("allwinner", allwinner_cmd))
    app.add_handler(CommandHandler("reset", reset_cmd))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_listener))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
