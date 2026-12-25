class Car:
    
    def __init__(self, name, price):
        self.name = name
        self.price = price
        self.status = False
        
        
    def start(self):
        if self.status == False:
            self.status = True
            print(f"{self.name} is starting")
        else:
            print("your car is on, dont start please")
            
            
    def off(self):
        if self.status == True:
            self.status = False  
            print(f"{self.name} is off now")
        else:
            print("your car is off, please start frist")
            
            
car1 = Car("bmw", "150,000")

car1.start()
car1.start()

car1.off()
car1.off()