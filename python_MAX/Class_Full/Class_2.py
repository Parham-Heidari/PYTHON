class Car:
    
    car_numbers = 0
    
    def __init__(self, name, price):
        self.name = name
        self.price = price
        self.status = False
        Car.car_numbers += 1
        
        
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
car2 = Car("benz", "190,000")
car3 = Car("pride", "1")
print(Car.car_numbers)