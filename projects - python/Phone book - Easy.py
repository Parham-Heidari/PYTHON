import json
import os


def save(data):
    with open("phone-book", 'w', encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def load():
    if os.path.exists('phone-book'):
        with open("phone-book", 'r', encoding="utf-8") as f:
            return json.load(f)
    else:
        return []

history = load()

strings = {
    'اضافه کردن مخاطب 1-': 1,
    'نمایش همه مخاطبین 2-': 2,
    'جست و جوی مخاطبان 3-': 3,
    'حذف مخاطبان 4-': 4
}

while True:
    try:

        for item in strings:
            print(item)

        entered = int(input('\nانتخاب کن یکی از گزینه هارو:'))

        #-----1-----
        if entered == 1:
            name = input('نام: ')
            numbers = input('شماره: ')
            history.append(f'{name}: {numbers}')
            print(f'{name}: {numbers} با موفقیت به دفترچه تلفن اضافه شد.')
            save(history)

        #-----2-----
        elif entered == 2:
            print('---- دفترچه تلفن ----')
            for i in history:
                print(i)
            print('---------------------')

        #-----3-----
        elif entered == 3:
            search = input('نام یا شماره موبایل شخص را وارد کن: ')
            found = False
            for item in history:
                if search in item:
                 print(item)
                 found = True
            if not found:
                print('چیزی پیدا نشد...')

        #-----4-----
        elif entered == 4:
            search = input('نام یا شماره موبایل شخص را وارد کن: ')
            found = False
            for item in history:
                if search in item:
                    found = True
                    Delete = input(f'آیا میخواهید این مخاطب ({item}) را حذف کنید؟ «بله/نه»')
                    if Delete == 'بله':
                        history.remove(item)
                        save(history)
                        print('مخاطب با موفقیت از داخل «دفترچه تلفن» پاک شد.')
                    elif Delete == 'نه':
                        print('باشه..')
            if not found:
                print('همچین نام یا شماره ای در دفترچه تلفن ذخیره نشده')

        #-----continue or break-----
        continue_ = input('\n«آیا میخوای به صفحه اول برگردی؟ «بله/نه ')
        if continue_ == 'بله':
            continue
        elif continue_ == 'نه':
            break

    except ValueError:
        print('لطفا از بین گزینه ها انتخاب کن')