a = {"name": "parham"}

try:
    print(a["lastname"])
except:
    print("im from except")
else:
    print("im from else block")
finally:
    print("im from finally")