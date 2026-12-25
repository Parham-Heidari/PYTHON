users = {
    "parham": "12345",
    "ali": "56789",
    "hosein": "13795"
}

entered_username = input("enter your username: ")
entered_password = input("enter your password: ")

while entered_username not in users or users[entered_username] != entered_password:
    print("your password or username is wrong")
    entered_username = input("enter your username again: ")
    entered_password = input("enter your password again: ")
    
print("you loged in")