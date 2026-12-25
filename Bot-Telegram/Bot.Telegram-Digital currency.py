import telebot
import requests

TOKEN = "8821369842:AAHC1ik_s-Uq-tjNbDXXA4AtEvyTGMAdz-Y"
bot = telebot.TeleBot(TOKEN)
URL = "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT"

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, """درود من پرهام بات هستم
چه کاری میتوانم برایتان بکنم؟ 😎""")


@bot.message_handler(func=lambda m: True)
def show_price(message):
    symbol = message.text.upper()
    response = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}")
    if response.status_code == 200:
        data = response.json()
        bot.reply_to(message, f"""نام: {data['symbol']} 
قیمت: {data['price']}""")
        print(data)

@bot.message_handler(content_types=['photo'])
def function_name(message):
    bot.reply_to(message, "عکستون دریافت شد، ممنونم😊❤")

bot.infinity_polling()

