import os
import logging
from dotenv import load_dotenv
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
import cv2
import numpy as np
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)

# Загрузка переменных окружения

TOKEN = "8434581564:AAHiDL-bZfA_Y5m4awkwfNOTJe2G9M1ioUI"

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Настройка пути к Tesseract (для Windows)
# Для Linux/Mac обычно не требуется
pytesseract.pytesseract.tesseract_cmd = r'C:\Tesseract-OCR\tesseract.exe'

def preprocess_image(image_path):
    """
    Предобработка изображения для улучшения распознавания
    """
    # Открываем изображение
    image = Image.open(image_path)
    
    # Конвертируем в оттенки серого
    image = image.convert('L')
    
    # Увеличиваем контраст
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(2)
    
    # Увеличиваем резкость
    enhancer = ImageEnhance.Sharpness(image)
    image = enhancer.enhance(2)
    
    # Сохраняем обработанное изображение
    processed_path = 'processed_' + image_path
    image.save(processed_path)
    
    return processed_path

def extract_text_from_image(image_path, lang='rus+eng'):
    """
    Извлечение текста из изображения с помощью Tesseract
    """
    try:
        # Предобработка
        processed_path = preprocess_image(image_path)
        
        # Используем Tesseract для распознавания
        text = pytesseract.image_to_string(
            Image.open(processed_path),
            lang=lang,
            config='--psm 3 --oem 3'
        )
        
        # Удаляем временный файл
        os.remove(processed_path)
        
        return text.strip() if text else "Текст не обнаружен"
    
    except Exception as e:
        logger.error(f"Ошибка при распознавании: {e}")
        return "Ошибка при распознавании текста"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    welcome_text = """
    👋 Привет! Я бот для распознавания текста.

    📸 Отправьте мне изображение с текстом, и я извлеку из него текст.

    📝 Поддерживаемые форматы: JPG, PNG, JPEG
    🌍 Языки: русский и английский

    ✨ Просто отправьте фото или документ!
    """
    await update.message.reply_text(welcome_text)

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик получения фото"""
    try:
        # Отправляем сообщение о начале обработки
        await update.message.reply_text("🔄 Обрабатываю изображение...")
        
        # Скачиваем фото
        photo_file = await update.message.photo[-1].get_file()
        photo_path = f"temp_photo_{update.update_id}.jpg"
        await photo_file.download_to_drive(photo_path)
        
        # Распознаем текст
        text = extract_text_from_image(photo_path)
        
        # Удаляем временный файл
        os.remove(photo_path)
        
        # Отправляем результат
        if len(text) > 4000:  # Ограничение Telegram
            chunks = [text[i:i+4000] for i in range(0, len(text), 4000)]
            for chunk in chunks:
                await update.message.reply_text(chunk)
        else:
            await update.message.reply_text(f"📝 Распознанный текст:\n\n{text}")
    
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await update.message.reply_text("❌ Произошла ошибка при обработке изображения")

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик получения документа (изображения)"""
    try:
        document = update.message.document
        
        # Проверяем, что это изображение
        if document.mime_type and document.mime_type.startswith('image/'):
            await update.message.reply_text("🔄 Обрабатываю документ...")
            
            # Скачиваем документ
            file = await document.get_file()
            file_path = f"temp_doc_{update.update_id}.jpg"
            await file.download_to_drive(file_path)
            
            # Распознаем текст
            text = extract_text_from_image(file_path)
            
            # Удаляем временный файл
            os.remove(file_path)
            
            # Отправляем результат
            await update.message.reply_text(f"📝 Распознанный текст:\n\n{text}")
        else:
            await update.message.reply_text("❌ Пожалуйста, отправьте изображение (JPG, PNG)")
    
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await update.message.reply_text("❌ Ошибка при обработке документа")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = """
    📋 Доступные команды:
    /start - Начать работу с ботом
    /help - Показать это сообщение

    📤 Как использовать:
    1. Отправьте боту фото документа
    2. Дождитесь обработки (обычно 5-10 секунд)
    3. Получите распознанный текст

    💡 Советы:
    • Используйте хорошее освещение
    • Снимайте текст под прямым углом
    • Избегайте бликов и теней
    """
    await update.message.reply_text(help_text)

def main():
    """Запуск бота"""
    # Создаем приложение
    application = Application.builder().token(TOKEN).build()
    
    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    application.add_handler(MessageHandler(filters.Document.IMAGE, handle_document))
    
    # Запускаем бота
    print("🤖 Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()