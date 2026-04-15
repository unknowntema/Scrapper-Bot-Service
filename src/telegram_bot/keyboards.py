from telebot.types import ReplyKeyboardMarkup, KeyboardButton

keyboard = ReplyKeyboardMarkup()
btn = KeyboardButton("Пропустить")
keyboard.add(btn)
