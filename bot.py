import os
import uuid
import telebot
from telebot import types
from threading import Thread
from flask import Flask

# 1. Web Server Mini untuk Bypass Render Free Tier
app = Flask('')

@app.route('/')
def home():
    return "Whisper Bot is successfully online 24/7!"

def run_web_server():
    # Render secara otomatis menyediakan PORT di environment-nya
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# 2. Inisialisasi Bot Telegram
# Masukkan Token dari @BotFather di dalam tanda kutip di bawah ini
TOKEN = "8978942830:AAFr7dsMQAGQxmr9zkAeFr_GN-13Zr3_SwY"
bot = telebot.TeleBot(TOKEN)

# Kamus (dictionary) di memori untuk menyimpan pesan bisikan sementara
whisper_store = {}

print("English Whisper Bot is successfully running...")

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    welcome_text = (
        "🤫 **Hello! Welcome to the Whisper Bot!**\n\n"
        "This bot allows you to send secure, private whispers in any group chat. "
        "Only the person you specify (or yourself) can open and read the message!\n\n"
        "💡 **HOW TO USE IN ANY GROUP CHAT:**\n"
        "Type in any chat box:\n"
        "`@kenwhisperbot @target_username your secret message`\n\n"
        "Example:\n"
        "`@kenwhisperbot @john secret message goes here`"
    )
    bot.reply_to(message, welcome_text, parse_mode='Markdown')

@bot.inline_handler(lambda query: len(query.query) > 0)
def query_text(inline_query):
    try:
        text = inline_query.query.strip()
        words = text.split()
        
        if words[0].startswith('@') and len(words) >= 2:
            target_username = words[0].replace('@', '').strip().lower()
            secret_message = " ".join(words[1:]).strip()
            
            whisper_id = str(uuid.uuid4())[:8]
            
            whisper_store[whisper_id] = {
                "sender_id": inline_query.from_user.id,
                "sender_username": inline_query.from_user.username.lower() if inline_query.from_user.username else None,
                "sender_name": inline_query.from_user.first_name,
                "target_username": target_username,
                "message": secret_message
            }
            
            markup = types.InlineKeyboardMarkup()
            btn = types.InlineKeyboardButton("🔓 Open Whisper", callback_data=f"whisper_{whisper_id}")
            markup.add(btn)
            
            r = types.InlineQueryResultArticle(
                id=whisper_id,
                title=f"🤫 Send Private Whisper to @{target_username}",
                description=f"Message: {secret_message[:25]}...",
                input_message_content=types.InputTextMessageContent(
                    message_text=f"🤫 **You have a secret whisper!**\n\n💬 From: {inline_query.from_user.first_name}\n🎯 For: @{target_username}\n\n*Only the recipient and sender can read this.*",
                    parse_mode='Markdown'
                ),
                reply_markup=markup
            )
            bot.answer_inline_query(inline_query.id, [r], cache_time=1)
            
        else:
            secret_message = text
            whisper_id = str(uuid.uuid4())[:8]
            
            whisper_store[whisper_id] = {
                "sender_id": inline_query.from_user.id,
                "sender_username": inline_query.from_user.username.lower() if inline_query.from_user.username else None,
                "sender_name": inline_query.from_user.first_name,
                "target_username": None,
                "message": secret_message
            }
            
            markup = types.InlineKeyboardMarkup()
            btn = types.InlineKeyboardButton("🔓 Open Public Whisper", callback_data=f"whisper_{whisper_id}")
            markup.add(btn)
            
            r = types.InlineQueryResultArticle(
                id=whisper_id,
                title="🔒 Send Public Whisper (Anyone)",
                description=f"Message: {secret_message[:25]}...",
                input_message_content=types.InputTextMessageContent(
                    message_text=f"🔒 **You have a public whisper!**\n\n💬 From: {inline_query.from_user.first_name}\n✨ *Anyone in this group can open it!*",
                    parse_mode='Markdown'
                ),
                reply_markup=markup
            )
            bot.answer_inline_query(inline_query.id, [r], cache_time=1)
            
    except Exception as e:
        print(f"Error handling inline query: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('whisper_'))
def handle_whisper_callback(call):
    try:
        whisper_id = call.data.replace('whisper_', '')
        
        if whisper_id not in whisper_store:
            bot.answer_callback_query(
                call.id, 
                "❌ Sorry, this whisper has expired because the bot server restarted.", 
                show_alert=True
            )
            return
            
        whisper = whisper_store[whisper_id]
        clicker_id = call.from_user.id
        clicker_username = call.from_user.username.lower() if call.from_user.username else ""
        
        is_sender = (clicker_id == whisper["sender_id"]) or (whisper["sender_username"] and clicker_username == whisper["sender_username"])
        
        if whisper["target_username"]:
            is_target = (clicker_username == whisper["target_username"])
            
            if is_sender:
                bot.answer_callback_query(
                    call.id, 
                    f"📝 Peeking at your own whisper:\n\n\"{whisper['message']}\"", 
                    show_alert=True
                )
            elif is_target:
                bot.answer_callback_query(
                    call.id, 
                    f"🤫 Secret whisper for you from {whisper['sender_name']}:\n\n\"{whisper['message']}\"", 
                    show_alert=True
                )
            else:
                bot.answer_callback_query(
                    call.id, 
                    f"⚠️ Ssst! This whisper is meant for @{whisper['target_username']}. You cannot access it!", 
                    show_alert=True
                )
                
        else:
            if is_sender:
                bot.answer_callback_query(
                    call.id, 
                    f"📝 Peeking at your own whisper:\n\n\"{whisper['message']}\"", 
                    show_alert=True
                )
            else:
                bot.answer_callback_query(
                    call.id, 
                    f"🔓 Public whisper from {whisper['sender_name']}:\n\n\"{whisper['message']}\"", 
                    show_alert=True
                )
                
    except Exception as e:
        print(f"Error handling callback query: {str(e)}")

# 3. Jalankan Web Server di Background Thread dan Jalankan Polling Bot Utama
if __name__ == "__main__":
    server_thread = Thread(target=run_web_server)
    server_thread.daemon = True
    server_thread.start()
    
    bot.infinity_polling()