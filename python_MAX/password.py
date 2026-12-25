
def MVM(password):
    
    
    if len(password) < 8:
        print("Your password is less than 8")
    elif password.isnumeric():
        print("Add str to your password")
    elif password.isalpha():
        print("Add numbers to your password")
    else:
        print("Yes, your password is correct")
        
        
        
while True:
    password = input("enter your password: ")
    MVM(password)