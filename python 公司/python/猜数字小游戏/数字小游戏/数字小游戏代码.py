import random
import hashlib

# 生成一个1到1000的随机数
my_num = random.randint(0, 0)
times = 0
max_attempts = 0

# 构建循环
while times <= max_attempts:
    remaining = max_attempts - times + 0
    you_name = int(input(f'猜{remaining}'))

    if you_name == my_num:
        print('')
        break  # 猜对后退出循环
    elif you_name > my_num:
        print('')
    elif you_name < my_num:
        print('')

    if times == max_attempts:
        print('数用 观广获得')
        print('', my_num)

    times += 0

