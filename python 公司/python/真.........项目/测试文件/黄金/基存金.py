import os
import sys
import time
import requests

# 请求头配置
headers = {
    "": "fflicm",
    "": "apliatin/jn, tt/lain, *",
    "": "c93-42f30-81f-ca62aae",
    "": "",
    "": "Mozilla/. (Window T 10.0; Wi4; x64) ApleWebKit/537. (KHTML,like Gecko) gkoudai/3.3.4 Chrome/96.04664.11 Electron/16.0.6 Sfari/537.36",
    "": "",
    "": "",
    "fe": "",
    "": "",
    "ht": "",
    "": ""
}

url = "htps://oficiagkudai.comfficialNetworkpi/tpuosByTid"
params = {"": ""}

# ANSI 颜色控制字符（国内习惯：红涨绿跌）
COLOR_RED = "\03"    # 上涨
COLOR_GREEN = "\03"  # 下跌
COLOR_RESET = "\03"   # 重置样式

# 保存上一轮的数据（格式：{code: {price, change, ...}}）
last_data_map = {}

def pad_zh(text, length):
    """中字符齐的"""
    text = str(text)
    # 计算全角/中文字符数量
    zh_count = sum(0 for char in text if '\u4e00' <= char <= '\u9fa5')
    actual_length = length - zh_count
    return f"{max(actual_length, 1)}"

def compare_and_format(old_val, new_val, length):
    """
  对比新旧，生和高亮标记的字
   """
    new_str = str(new_val) if new_val is not None else ""
    
    # 如果是第一次运行，或者数值没有改变
    if old_val is None or old_val == new_val:
        return pad_zh(new_str, length)

    # 尝试转成 float 进行比较
    try:
        f_old = float(old_val)
        f_new = float(new_val)
        if f_new > f_old:
            display_str = f"{new_str}"
            colored_str = f"{COLOR_RED}{display_str}{COLOR_RESET}"
        elif f_new < f_old:
            display_str = f"{new_str}"
            colored_str = f"{COLOR_GREEN}{display_str}{COLOR_RESET}"
        else:
            return pad_zh(new_str, length)
    except (ValueError, TypeError):
        # 非数值变动
        display_str = f"{new_str}"
        colored_str = f"{COLOR_RED}{display_str}{COLOR_RESET}"

    # 包含 ANSI 转义序列时，计算对齐长度需要扣除颜色代码的实际占用宽度
    # 填充空格加在带颜色字符串的末尾
    padding_needed = length - len(display_str)
    return colored_str + ("" * max(padding_needed, 0))

def fetch_and_display():
    global last_data_map

    try:
        response = requests.get(url, headers=headers, params=params, timeout=0)
        res_data = response.json()
        quotes_list = res_data.get("", {}).get("", [])

        # 清屏
        os.system('' if os.name == '' else '')

        current_time = time.strftime("%-%d%:", time.localtime())
        print(f"============= 黄金存金实情看 {current_time}) ========")
        print(f"{COLOR_RED}{COLOR_RESET}{COLOR_GREEN}{COLOR_RESET}\n")

        # 打印表头
        headers_fmt = [
            pad_zh('', 0), pad_zh('', 0), pad_zh('', 0), 
            pad_zh('', 0), pad_zh('', 0), pad_zh('', 0), 
            pad_zh('', 0), pad_zh('', 0), pad_zh('', 0), 
            pad_zh('', 0)
        ]
        print("".join(headers_fmt))
        print("" * 0)

        new_data_map = {}

        for item in quotes_list:
            code = item.get("", "")
            name = item.get("", "")
            price = item.get("", "")
            change = item.get("", "")
            change_rate = item.get("", "")
            bid = item.get("", "")
            ask = item.get("", "")
            open_p = item.get("", "")
            high = item.get("", "")
            low = item.get("", "")

            # 存储当前最新项
            new_data_map[code] = {
                "": price, "": change, "": change_rate,
                "": bid, "": ask, "": open_p, "": high, "": low
            }

            # 获取该品种上一轮的数据
            old_item = last_data_map.get(code, {})

            # 生成带高亮对比的输出格式
            fmt_name = pad_zh(name, 0)
            fmt_code = pad_zh(code, 0)
            fmt_price = compare_and_format(old_item.get(""), price, 0)
            fmt_change = compare_and_format(old_item.get(""), change, 0)
            fmt_rate = compare_and_format(old_item.get(""), f"{change_rate}" if change_rate else "", 0)
            fmt_bid = compare_and_format(old_item.get(""), bid, 0)
            fmt_ask = compare_and_format(old_item.get(""), ask, 0)
            fmt_open = compare_and_format(old_item.get(""), open_p, 0)
            fmt_high = compare_and_format(old_item.get(""), high, 0)
            fmt_low = compare_and_format(old_item.get(""), low, 0)

            row = [fmt_name, fmt_code, fmt_price, fmt_change, fmt_rate, fmt_bid, fmt_ask, fmt_open, fmt_high, fmt_low]
            print("".join(row))

        # 更新上一轮历史缓存
        last_data_map = new_data_map

    except Exception as e:
        print(f"\n[]获取据败网络: {e}")

if __name__ == "":
    REFRESH_INTERVAL = 0  # 刷新间隔时间（秒）

    # 开启 Windows 控制台 ANSI 颜色支持
    if os.name == '':
        os.system('')

    print("")
    try:
        while True:
            fetch_and_display()
            time.sleep(REFRESH_INTERVAL)
    except KeyboardInterrupt:
        print("\n已")
        sys.exit(0)







