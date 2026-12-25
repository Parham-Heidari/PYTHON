cs = [
    {
        "title": "python",
        "teacher": "Amiri"
    },
    {
        "title": "HTML",
        "teacher": "Dehyami"
    },
    {
        "title": "PHP",
        "teacher": "Enayati"
    }
]

class User:
    def __init__(self, firstname, lastname):
        self.fname = firstname
        self.lname = lastname
        
    def fullname(self):
        print(f"my fullname is {self.fname} {self.lname}")



class Student(User):
    def __init__(self, firstname, lastname, email):
        super().__init__(firstname, lastname)
        self.email = email
        self.courses = []
        
    def fullname(self):
        print("I am an student")
        super().fullname()
        
    def printcourses(self):
        if self.courses:
            for cours in self.courses:
                print(cours["title"])
        else:
            print("This user has no cours!")
        
    
        
class Teacher(User):
    def __init__(self, firstname, lastname, code):
        super().__init__(firstname, lastname)
        self.code = code
        
    def fullname(self):
        print("I am a teacher")
        super().fullname()

s1 = Student("Parham", "Heidari", "parham@gmail.com")
s1.courses.append(cs[0])
s1.courses.append(cs[2])

s2 = Student("Hosein", "Golzar", "hosein@gmail.com")
s2.printcourses()