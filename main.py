import telebot
import random
from logic import DB_Manager
from config import TOKEN, DATABASE

bot = telebot.TeleBot(TOKEN)
db = DB_Manager(DATABASE)

#/start
@bot.message_handler(commands=['start'])
def start_command(message):
    bot.send_message(
        message.chat.id,
        """Привет! Я бот-казино 🎰
Чтобы начать играть — нужна регистрация.
Напиши /register чтобы продолжить. Для вывода доступных команд нажми /help.
"""
    )

#/help
@bot.message_handler(commands=['help'])
def start_command(message):
    bot.send_message(
        message.chat.id,
        """ /start - Начало взаимодействия с ботом
            /help - Эта команда
            /register - Регистрация
            /spin - Крутить рулетку
    """
    )

#/register
@bot.message_handler(commands=['register'])
def register_handler(message):
    user_id = message.from_user.id

    if db.is_registered(user_id):
        bot.reply_to(message, "Ты уже зарегистрирован!")
        return

    msg = bot.send_message(message.chat.id, "Введите ваше имя для регистрации:")
    bot.register_next_step_handler(msg, process_name_step)


def process_name_step(message):
    user_id = message.from_user.id
    username = message.text.strip()

    if not username:
        msg = bot.send_message(message.chat.id, "Имя не может быть пустым. Введите снова:")
        bot.register_next_step_handler(msg, process_name_step)
        return

    db.register_user(user_id, username)
    bot.send_message(message.chat.id, f"Регистрация завершена! Добро пожаловать, {username}!")


#Команда /spin
@bot.message_handler(commands=['spin'])
def spin_handler(message):
    user_id = message.from_user.id

    # Проверка регистрации
    if not db.is_registered(user_id):
        bot.reply_to(message, "Вы не зарегистрированы! Напишите /register")
        return

    username = message.from_user.username or "unknown"

    # Получаем комбинации
    combinations = db._DB_Manager__select_data("SELECT combination, payout FROM win_combinations")

    if not combinations:
        bot.reply_to(message, "Комбинации ещё не добавлены в базу данных.")
        return

    # Выбираем случайную комбинацию
    combo, payout = random.choice(combinations)

    # Проверяем, есть ли пользователь в таблице winners
    existing = db._DB_Manager__select_data(
        "SELECT total_win FROM winners WHERE user_id = ?",
        (user_id,)
    )

    if existing:
        new_total = existing[0][0] + payout
        db._DB_Manager__executemany(
            "UPDATE winners SET total_win = ?, username = ? WHERE user_id = ?",
            [(new_total, username, user_id)]
        )
    else:
        db._DB_Manager__executemany(
            "INSERT INTO winners (user_id, username, total_win) VALUES (?, ?, ?)",
            [(user_id, username, payout)]
        )
    bot.reply_to(
        message,
        f"🎰 Комбинация: {combo}\n💰 Вы выиграли: {payout}\nИграй ещё!"
    )
    
if __name__ == '__main__':
    bot.infinity_polling()
