users = {
    "parham": "12345",
    "ali": "56789",
    "hosein": "13795"
}

entered_username = input("enter your username: ")
entered_password = input("enter your password: ")


if entered_username in users and users[entered_username] == entered_password:
    print("you loged in")
else:
    print("your password or username is wrong")
    
while entered_password or entered_username != users:
    print("oh your password or username is wrong, enter again: ")