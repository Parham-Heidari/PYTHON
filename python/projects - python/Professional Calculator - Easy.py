import json
import os

filename = "history.json"

def save_data():
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(last_data, f, ensure_ascii=False, indent=2)

def load_data():
    if os.path.exists(filename):
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        return []

last_data = load_data()
result = 0

while True:
    a = int(input('enter number: '))
    Operator = input('choose operator(+  -  *  /  ** ): ')
    b = int(input('enter number: '))

    def num():
        global result
        if Operator == '+':
            print(a + b)
            result = a + b
        elif Operator == '-':
            print(a - b)
            result = a - b
        elif Operator == '*':
            print(a * b)
            result = a * b
        elif Operator == '/':
            print(a / b)
            result = a / b
        elif Operator == '**':
            print(a ** b)
            result = a ** b

    num()

    last_data.append(f"{a} {Operator} {b} = {result}")
    save_data()   # ذخیره خودکار بعد هر محاسبه

    G = input("\n- Show last data? y/n: ")
    if G == 'y':
        print(last_data)
    elif G == 'n':
        print('Okay...')
    else:
        print('Please enter y or n')

    again = input('\n- continue? y/n: ')
    if again == 'n':
        break