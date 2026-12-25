while True:
    try:
        first_number = input("choose a number between 1 - 9: ")
        first_number = int(first_number)
        
        if 1 <= first_number <= 9:
            break
        else:
            print("Error: Number must be between 1 and 9. Try again.")
    except ValueError:
        print("Error: Please enter a valid integer between 1 and 9.")

number = first_number

number *= 2
number += 8
number += first_number
number -= 2
number /= 3
number -= first_number
number *= 4

print(f"Final result: {number}")