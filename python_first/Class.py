class person:
    
    def __init__(self, name, lastname, age):
        self.name = name
        self.lastname = lastname
        self.age = age
        
        
    def Fullname(self):
        print(f"my name is {self.name} {self.lastname} and my age is {self.age} ")
        
p1 = person("Parham", "Heidari", 14)

print(p1.name)
print(p1.lastname)
print(p1.age)
p1.Fullname()