import logging
import requests
import time
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# قراءة التوكنات من إعدادات النظام (Environment Variables)
# هذه القيم ستقوم بإضافتها في لوحة تحكم Northflank
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# إعداد السجلات
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✅ البوت يعمل بنجاح على Northflank.\nأرسل الكلمة المفتاحية لبدء البحث.")

async def handle_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyword = update.message.text.strip()
    output_file = f"{keyword}.txt"
    
    # التأكد من وجود التوكنات
    if not GITHUB_TOKEN or not TELEGRAM_BOT_TOKEN:
        await update.message.reply_text("❌ خطأ: التوكنات غير معرفة في Environment Variables.")
        return

    await update.message.reply_text(f"🔍 جاري البحث عن: {keyword}...")

    query = f'{keyword} extension:env'
    base_url = "https://api.github.com/search/code"
    headers = {"Authorization": f"token {GITHUB_TOKEN}", "Accept": "application/vnd.github.v3+json"}

    found_count = 0
    page = 1
    max_results = 100

    try:
        with open(output_file, "w", encoding="utf-8") as f:
            while found_count < max_results:
                params = {'q': query, 'page': page, 'per_page': 100}
                response = requests.get(base_url, headers=headers, params=params, timeout=15)
                
                if response.status_code == 200:
                    items = response.json().get('items', [])
                    if not items: break

                    for item in items:
                        if found_count >= max_results: break
                        repo_url = item['repository']['url']
                        repo_info = requests.get(repo_url, headers=headers).json()
                        year = int(repo_info.get('updated_at', '2000')[:4])

                        if year >= 2020:
                            f.write(f"{item['html_url']} (Updated: {year})\n")
                            found_count += 1
                    
                    page += 1
                    time.sleep(2)
                elif response.status_code == 403:
                    time.sleep(60)
                else:
                    break
        
        if found_count > 0:
            with open(output_file, 'rb') as document:
                await context.bot.send_document(chat_id=update.effective_chat.id, document=document, caption=f"✅ تم العثور على {found_count} نتيجة.")
        else:
            await update.message.reply_text("❌ لم يتم العثور على نتائج حديثة.")

    except Exception as e:
        await update.message.reply_text(f"❌ حدث خطأ: {str(e)}")
    
    if os.path.exists(output_file):
        os.remove(output_file)

def main():
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_search))
    application.run_polling()

if __name__ == '__main__':
    main()
