from tkinter import *

# window
window = Tk()
window.title("converter")
window.geometry("300x300")
window.maxsize(300, 300)
window.minsize(200, 200)

# label
label = Label(window, text="choose a number")
label.pack()

# input
input = Entry(window, width=10, fg="purple")
input.place(x=80, y=30)
input2 = Entry(window, width=10, fg="purple")
input2.place(x=160, y=30)

def convert(a, b):
    return input * input2

# ****
button2 = Button(window, text="*", command=convert)
button2.place(x=100, y=150)

# ////
button3 = Button(window, text="/")
button3.place(x=180, y=150)



window.mainloop()