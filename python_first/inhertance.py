class Person:
    
    def __init__(self, Fristname, lastname):
        self.Fristname = Fristname
        self.lastname = lastname
        
    def printname(self):
        print(self.Fristname, self.lastname)
    
    
class Student(Person):
    pass

s1 = Student("Hosein", "Golzar")
print(s1.Fristname)
s1.printname()