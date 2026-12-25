import random
import json
import os

entered = random.randrange(1, 100)
History = "history-guess.json"

def save_data(data):
    with open(History, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_data():
    if os.path.exists(History):
        with open(History, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        return []

start = 0
stop = 3
last_data = load_data()

while True:
    try:
        Guess = int(input('\nchoose number between 1 & 100: '))

        if Guess < entered:
            print(' عددت کوچکتر از عدد منه! برو بالاتر\n')
        elif Guess > entered:
            print('عددت بزرگتر از عدد منه! برو پایینتر\n')


        if Guess == entered:
            print("تبریک میگم تو بردی!😎")
            last_data.append(f"برد! عدد {entered} بود")
            save_data(last_data)

            G = input('\nآیا میخوای تاریخچه برد و باختتو بهت نشون بدم؟ (بله/نه) ')
            if G == "بله":
                print("\n--- تاریخچه ---")
                for i in last_data:
                    print(i)
                print("----------------\n")

            b = input('آیا میخوای بازیو ادامه بدی؟ (بله/نه) ')
            if b == 'نه':
                break
            elif b == 'بله':
                entered = random.randrange(1, 100)
                start = 0
                continue

        start += 1


        if start == stop:
            print(f'عدد {entered} بود متاسفانه باختی...😖')
            last_data.append(f"باخت! عدد {entered} بود")
            save_data(last_data)

            G = input('\nآیا میخوای تاریخچه برد و باختتو بهت نشون بدم؟ (بله/نه) ')
            if G == "بله":
                print("\n--- تاریخچه ---")
                for i in last_data:
                    print(i)
                print("----------------\n")

            b = input('آیا میخوای بازیو ادامه بدی؟ (بله/نه) ')
            if b == 'نه':
                break
            elif b == 'بله':
                entered = random.randrange(1, 100)
                start = 0
                continue

    except ValueError:
        print("Please enter a number between 1 & 100")