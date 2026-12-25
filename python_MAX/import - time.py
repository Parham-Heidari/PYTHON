import time

#Decorator
def tiger(func):

    #wraper
    def inner(*args, **kwargs):
        start = time.time()
        func(*args, **kwargs)
        end = time.time()
        print(f"total time: {end - start}")
    return inner


@tiger
def test(name):
    time.sleep(3)
    print(f"Hello {name}")

test("parsa")