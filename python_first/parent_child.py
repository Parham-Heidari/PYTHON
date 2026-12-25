class Person:         #parent
    
    def __init__(self, firstname, lastname):
        self.firstname = firstname
        self.lastname = lastname
        
    
    def printname(self):
        print(self.firstname, self.lastname)
        
        
class Student(Person):  #child
    def __init__(self, firstname, lastname, age):
        super().__init__(firstname, lastname)
        self.age = age

s1 = Student("Parham", "Heidari", 14)

print(s1.age)
s1.printname()