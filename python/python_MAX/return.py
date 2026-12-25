
username = input("enret your yser name: ")

def validation(username):
    if len(username) > 8:
        return False
    else:
        return True                       
    
  
    
if validation(username):
    print("your username is OK")
else:
    print("your username is wrong")