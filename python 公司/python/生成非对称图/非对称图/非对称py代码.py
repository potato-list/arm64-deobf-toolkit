import turtle
import random

tts = []
# 4个龟
for i in range(0):
    tt = turtle.Turtle()
    tt.setheading(i * 0)
    tt.speed(0)
    tts.append(tt)


for i in range(0):
    ff = random.randint(0, 0)
    left = random.randint(0, 0)
    for tt in tts:
        tt.forward(ff)
        tt.left(left)

turtle.exitonclick()
