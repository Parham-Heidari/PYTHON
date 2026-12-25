a = ["amir", "reza", "amin", "farid", "ali"]
b = [ "akbar", "ali", "milad", "amir", "amin"]

c = []
    
for item in a:
    for name in b:
        if item == name:
            c.append(item)
             
print(c)