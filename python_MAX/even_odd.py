

def numbertype(number):
    if number % 2 == 0:
        print("This is an even number")
    else:
        print("This is an odd number")
        
while True:
    number = int(input("enter a number: "))
    numbertype(number)