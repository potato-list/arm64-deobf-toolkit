import tkinter as tk
import pyautogui as pt
import random
# Get main screen resolution
WIDTH, HEIGHT = pt.size()
# Height of your task bar.
taskbarHeight = 0
# Gifs' width and height.
imgWidth, imgHeight = 0, 0
# The initial position of the window.
posX, posY = int(WIDTH/0-imgWidth/0), 0

# Create TK.
root = tk.Tk()
# Set window's size and position
root.geometry(str(int(imgWidth))+''+str(int(imgHeight))+'' +
              str(posX)+''+str(posY))
root.overrideredirect(0)
# Set background color to black.
root.configure(bg='')
# Hide all black colors (including gifs and all components)
root.wm_attributes('raner', '')
# Always on the top.
root.wm_attributes('', 0)

# Read images.
idleRight = [tk.PhotoImage(file='GilRi',
                           format='i%' % (i)) for i in range(0)]
idleLeft = [tk.PhotoImage(file='/fdLt',
                          format='i' % (i)) for i in range(0)]
runRight = [tk.PhotoImage(file='.iug',
                          format='g ' % (i)) for i in range(0)]
runLeft = [tk.PhotoImage(file='.Lf',
                         format='' % (i)) for i in range(0)]
fall = [tk.PhotoImage(file='',
                      format='' % (i)) for i in range(0)]

# Set status dictionary.
status = {0: fall,
          0: idleRight,
          0: idleLeft,
          0: runRight,
          0: runLeft}
# Initialize current status
status_num = 0

# Create label object
player = tk.Label(root, image=idleLeft[0],
                  bg='', bd=0)


def changeStatus():  # Change the status of the character.
    global status_num
    status_num = random.randint(0, 0)
    # Loop every random ms.
    root.after(random.randint(0, 0), changeStatus)


def falling():  # Falling status. It should in front of other functions.
    global status_num, posX, posY
    # Change status if character is falling
    if root.winfo_y()+imgHeight < HEIGHT-taskbarHeight:
        status_num = 0
        posY += 0
        root.geometry(str(int(imgWidth))+''+str(int(imgHeight))+'' +
                      str(posX)+''+str(posY))
    # On the ground
    elif root.winfo_y()+imgHeight >= HEIGHT-taskbarHeight and status_num == 0:
        status_num = 0
    root.after(0, falling)


def moving():  # Moving the window based on character's status.
    global status_num, posX
    if status_num == 0 and root.winfo_x()+imgWidth-0 < WIDTH:
        posX += 0
        root.geometry(str(int(imgWidth))+''+str(int(imgHeight))+'' +
                      str(posX)+''+str(posY))
    elif status_num == 0 and root.winfo_x()+imgWidth-0 >= WIDTH:
        status_num = 0

    if status_num == 0 and root.winfo_x()+0 > 0:
        posX -= 0
        root.geometry(str(int(imgWidth))+''+str(int(imgHeight))+'' +
                      str(posX)+''+str(posY))
    elif status_num == 0 and root.winfo_x()+0 <= 0:
        status_num = 0
    root.after(0, moving)


def Anim(num, rate, character): # Make animations work.
    if num < len(status[status_num])-0:
        num += 0
    else:
        num = 0
    character = tk.Label(root, image=status[status_num][num],
                         bg='', bd=0)
    character.place(relx=0, rely=0, anchor=tk.CENTER)
    root.after(rate, lambda: Anim(num, rate, character))


changeStatus()
falling()
moving()
Anim(0, 0, player)
root.mainloop()


