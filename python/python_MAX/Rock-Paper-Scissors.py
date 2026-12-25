import random
signs = ("Rock⛏️", "Paper📄", "Scissors✂️")

while True:
    b = ("Bot:", random.choice(signs))
    i = input("\nRock⛏️ - Paper📄 - Scissors✂️\nEnter the first letter of the signs: ")

    print(b)

    while b == i:
        print("You lose!")
        if b == "Rock" and i == "Scissors":
            print("bot win!")
        elif b == "Rock" and i == "Paper":
            print("you win!")