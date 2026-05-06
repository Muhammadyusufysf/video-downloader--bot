import logging
import os
import re
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN", "8749722105:AAElEX6xM-UC24d7uWnPu4tFAc8zy1WAttc")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user
    await update.message.reply_html(
        f"Assalomu alaykum, {user.mention_html()}!\n\n"
        f"Men YouTube, Instagram va TikTok'dan video yuklab oluvchi botman.\n\n"
        f"Foydalanish juda oson:\n"
        f"1. Menga YouTube, Instagram yoki TikTok video havolasini yuboring\n"
        f"2. Men videoni yuklab, sizga qaytarib yuboraman\n\n"
        f"Boshlash uchun istalgan video linkini yuboring!"
    )


async def download_video(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Download video from the provided URL and send it back to the user."""
    url = update.message.text.strip()
    chat_id = update.effective_chat.id

    # Check if the message contains a valid URL
    url_pattern = re.compile(
        r'(https?://(www\.)?(youtube\.com|youtu\.be|instagram\.com|tiktok\.com|vm\.tiktok\.com))'
    )
    if not url_pattern.search(url):
        await context.bot.send_message(
            chat_id=chat_id,
            text="Iltimos, YouTube, Instagram yoki TikTok video havolasini yuboring."
        )
        return

    await context.bot.send_message(chat_id=chat_id, text="⏳ Video yuklab olinmoqda... Iltimos kuting.")

    try:
        # Create a temporary directory for downloads
        download_dir = f"./downloads/{chat_id}"
        os.makedirs(download_dir, exist_ok=True)

        # yt-dlp command to download the video
        command = [
            "yt-dlp",
            "-f", "bestvideo[ext=mp4][filesize<50M]+bestaudio[ext=m4a]/best[ext=mp4][filesize<50M]/best[filesize<50M]/best",
            "--max-filesize", "50M",
            "--output", f"{download_dir}/%(title)s.%(ext)s",
            "--no-playlist",
            url
        ]

        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            error_msg = stderr.decode()
            logger.error(f"yt-dlp failed: {error_msg}")
            await context.bot.send_message(
                chat_id=chat_id,
                text="❌ Videoni yuklab olishda xatolik yuz berdi. Havola to'g'riligini tekshiring."
            )
            return

        # Find the downloaded file
        downloaded_files = [f for f in os.listdir(download_dir) if os.path.isfile(os.path.join(download_dir, f))]
        if not downloaded_files:
            await context.bot.send_message(chat_id=chat_id, text="❌ Yuklab olingan video topilmadi.")
            return

        video_path = os.path.join(download_dir, downloaded_files[0])
        file_size = os.path.getsize(video_path)

        if file_size > 50 * 1024 * 1024:
            await context.bot.send_message(
                chat_id=chat_id,
                text="❌ Video hajmi 50 MB dan katta. Telegram cheklovi tufayli yuborib bo'lmaydi."
            )
        else:
            with open(video_path, 'rb') as video_file:
                await context.bot.send_video(
                    chat_id=chat_id,
                    video=video_file,
                    supports_streaming=True
                )
            await context.bot.send_message(chat_id=chat_id, text="✅ Video muvaffaqiyatli yuborildi!")

    except Exception as e:
        logger.error(f"An error occurred: {e}")
        await context.bot.send_message(
            chat_id=chat_id,
            text="❌ Kutilmagan xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko'ring."
        )
    finally:
        # Clean up downloaded files and directory
        if 'download_dir' in locals() and os.path.exists(download_dir):
            for f in os.listdir(download_dir):
                os.remove(os.path.join(download_dir, f))
            os.rmdir(download_dir)


def main() -> None:
    """Start the bot."""
    application = Application.builder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_video))
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
