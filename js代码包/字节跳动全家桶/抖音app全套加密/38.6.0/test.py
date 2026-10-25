import threading
import time

# 定义线程要执行的任务函数
def print_name():
    # 原代码的 while 1 无限循环
    while True:
        name = "张三"
        print(name)
        # 加一点点延迟，避免打印太快刷屏（可选，删掉也可以）
        # time.sleep(0.1)

# ========== 多线程启动 ==========
if __name__ == "__main__":
    # 创建 3 个线程（你可以改数字，比如 5、10）
    thread_count = 10000
    threads = []

    for i in range(thread_count):
        # 创建线程，target 是要运行的函数
        t = threading.Thread(target=print_name)
        threads.append(t)
        # 启动线程
        t.start()

    # 等待所有线程结束（这里是死循环，永远不会结束）
    for t in threads:
        t.join()