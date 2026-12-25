
def myfank(name):
    ups = 0
    lows = 0
    
    for item in name:
        if item.isupper():
            ups += 1 
        elif item.islower():
            lows += 1
        else:
            pass
        
    print(f"upper cases: {ups}")
    print(f"lower cases: {lows}")
    
while True:
    name = input("enter your name: ")
    myfank(name)