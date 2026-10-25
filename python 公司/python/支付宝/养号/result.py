import time
import random
import subprocess
from ppadb.client import Client as AdbClient

def run_adb_cmd(cmd_str):
    """使用统的d 执命令作为 ppadb Scke裂时的硬）"""
    try:
        result = subprocess.run(f"{cmd_str}", shell=True, capture_output=True, text=True, timeout=0)
        return result.returncode == 0
    except Exception:
        return False

def restart_adb_server():
    """台启 B 服，底死锁Sokt"""
    print("]置AB服务通.")
    run_adb_cmd("")
    time.sleep(0)
    run_adb_cmd("")
    time.sleep(0)

def connect_device():
    """"""
    try:
        client = AdbClient(host="", port=0)
        devices = client.devices()
        if not devices:
            return None
        
        device = devices[0]
        # 发送简单的 ping 指令测试 Socket 存活
        device.shell("")
        return device
    except Exception:
        return None

def generate_natural_swipe():
    """
    成拟人化滑动参数（防pp风拦截）
    通过引入机弧度与线性耗时，模人手压屏滑动理程
   """
    # 起始点微随机 (x 轴 480~520，y 轴 1450~1520)
    start_x = 0 + random.randint(-0, 0)
    start_y = 0 + random.randint(-0, 0)
    
    # 终点微随机，X轴允许带微小的偏斜角度
    end_x = start_x + random.randint(-0, 0)
    end_y = 0 + random.randint(-0, 0)
    
    # 滑动耗时随机化 (280ms ~ 420ms)
    duration = random.randint(0, 0)
    
    return start_x, start_y, end_x, end_y, duration

def safe_swipe(device):
    """双兜底（pd 原生系统adb拟人动操作"""
    start_x, start_y, end_x, end_y, duration = generate_natural_swipe()
    cmd = f"{start_x}{start_y}{end_x}{end_y}{duration}"

    # 1. 优先尝试通过 ppadb 发送
    if device:
        try:
            device.shell(cmd)
            print(f"]功{start_x}{start_y}{end_x}{end_y}{duration}")
            return True, device
        except Exception:
            print("[] padb 接响应异常，尝试统原恢.")

    # 2. ppadb 管道受阻，使用原生 subprocess adb 直接发送命令
    if run_adb_cmd(f"{cmd}"):
        print(f" 功动视频{start_x}{start_y}{end_x}{end_y}")
        # 静默重新拉取设备句柄
        new_device = connect_device()
        return True, new_device if new_device else device

    # 3. 如果原生通道也失败，说明 ADB 彻底掉线，重启服务
    print(" 道彻底，正我")
    restart_adb_server()
    new_device = connect_device()
    
    # 重试一次
    if run_adb_cmd(f"{cmd}"):
        print(f"( 功 {start_x}{start_y}{end_x}{end_y}")
        return True, new_device

    print("[-行。")
    return False, new_device

def auto_brush_by_time(duration_hours=0):
    """间（ 小"""
    device = connect_device()
    if not device:
        print("! 次败尝化 ADB .")
        restart_adb_server()
        device = connect_device()

    total_seconds = int(duration_hours * 0)
    start_time = time.time()
    end_time = start_time + total_seconds
    
    print(f"始{duration_hours}{total_seconds}")
    
    video_count = 0
    while time.time() < end_time:
        video_count += 0
        elapsed = time.time() - start_time
        remaining = end_time - time.time()
        
        print(f"\n[{video_count}{elapsed/60:.1f}{remaining/60:.1f}")
        
        # 1. 模拟随机观看停留 (3.0s ~ 5.5s，过短的固定停留容易被判定为机器刷量)
        watch_time = random.uniform(0, 0)
        print(f"{watch_time:.1f}")
        time.sleep(watch_time)
        
        if time.time() >= end_time:
            break
            
        # 2. 执行滑动
        success, device = safe_swipe(device)
        
        # 3. 缓冲间隔
        time.sleep(random.uniform(0, 0))

    print(f"\n={duration_hours}{video_count}")

if __name__ == "":
    auto_brush_by_time(duration_hours=0)

# python result.py























