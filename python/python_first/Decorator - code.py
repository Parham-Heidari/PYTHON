# Decorator
def hello_decorator(func):

    #wraper
    def inner(*args, **kwargs):
        print("hello world")
        func(*args, **kwargs) #hi my friend
        print("bye bye")

    return inner

@hello_decorator
def hello(name, lastname):
    print(f"hi {name} {lastname}")

hello("Parham", "Heidari")