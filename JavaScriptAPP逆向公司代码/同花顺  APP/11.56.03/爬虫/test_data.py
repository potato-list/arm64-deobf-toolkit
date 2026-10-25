import requests
import time
import pandas as pd
import re
import os
from typing import List, Dict, Optional

# ---------- 配置 ----------
KLINE_URL_TEMPLATE = "https://d.10jqka.com.cn/v4/line/{code}/01/300.js"  # 请替换为实际接口
KLINE_HEADERS = {
    'User-Agent': "Hexin_Gphone/11.59.03 (Royal Flush) hxtheme/0 innerversion/G037.09.163.1.32 followPhoneSystemTheme/0 userid/-886754511 getHXAPPAccessibilityMode/0 hxNewFont/1 isVip/0 getHXAPPFontSetting/normal getHXAPPAdaptOldSetting/0 okhttp/4.9.0",
    'Connection': "Keep-Alive",
    'Accept-Encoding': "gzip"
}
REQUEST_DELAY = 0.5          # 每个板块请求间隔（秒）
OUTPUT_DIR = "sector_kline"  # 保存K线的文件夹


# ---------- 获取板块列表（原代码） ----------
def fetch_all_sectors_combined() -> List[Dict]:
    url = "https://eq.10jqka.com.cn/open/api/gmg_homepage_sector/us/sector/v1/list"
    headers = {
        'User-Agent': "Hexin_Gphone/11.59.03 (Royal Flush) hxtheme/0 innerversion/G037.09.163.1.32 followPhoneSystemTheme/0 userid/-886754511 getHXAPPAccessibilityMode/0 hxNewFont/1 isVip/0 getHXAPPFontSetting/normal getHXAPPAdaptOldSetting/0 okhttp/4.9.0",
        'Connection': "Keep-Alive",
        'Accept-Encoding': "gzip"
    }
    all_sectors = []
    seen_codes = set()

    tags = ['industry', 'concept']
    for tag in tags:
        params = {
            'api_type': '1',
            'snapshot': str(int(time.time() * 1000))
        }
        if tag:
            params['tag'] = tag
        resp = requests.get(url, params=params, headers=headers).json()
        if resp.get('status_code') != 0:
            print(f"tag={tag} 请求失败: {resp.get('status_msg')}")
            continue
        data = resp.get('data', {})
        total = data.get('total', 0)
        sector_list = data.get('sector_list', [])
        print(f"tag={tag}, 总数={total}, 返回={len(sector_list)}")
        for item in sector_list:
            code = item.get('sector_code')
            if code and code not in seen_codes:
                seen_codes.add(code)
                all_sectors.append(item)

    print(f"合并去重后共 {len(all_sectors)} 个板块")
    return all_sectors


# ---------- 获取单个板块K线 ----------
def fetch_kline(sector_code: str, count: int = 300) -> Optional[pd.DataFrame]:
    """
    根据板块代码获取K线数据（日线）
    返回DataFrame，包含 columns: date, open, close, high, low, volume
    """
    # 构造请求URL（可根据实际抓包调整）
    url = KLINE_URL_TEMPLATE.format(code=sector_code)
    params = {
        '_': int(time.time() * 1000)  # 防止缓存
    }

    try:
        resp = requests.get(url, params=params, headers=KLINE_HEADERS, timeout=10)
        resp.encoding = 'utf-8'
        text = resp.text

        # 尝试解析JS格式（同花顺常见格式：var data = [...]）
        # 使用正则提取数组部分
        match = re.search(r'\[.*\]', text, re.DOTALL)
        if not match:
            print(f"板块 {sector_code} 返回数据格式无法解析")
            return None
        data_str = match.group(0)
        # 转成JSON列表
        import json
        try:
            data_list = json.loads(data_str)
        except json.JSONDecodeError:
            # 某些接口返回的可能是带注释的，尝试清理
            data_str = re.sub(r'/\*.*?\*/', '', data_str, flags=re.DOTALL)
            data_list = json.loads(data_str)

        if not data_list:
            return None

        # 同花顺K线数据结构通常为: [日期, 开盘, 收盘, 最高, 最低, 成交量, ...]
        # 只取前6列
        columns = ['date', 'open', 'close', 'high', 'low', 'volume']
        df = pd.DataFrame(data_list, columns=columns[:len(data_list[0])])
        # 日期转换（可能是时间戳或字符串）
        if 'date' in df.columns:
            # 如果日期是毫秒时间戳
            if isinstance(df['date'].iloc[0], (int, float)):
                df['date'] = pd.to_datetime(df['date'], unit='ms')
            else:
                df['date'] = pd.to_datetime(df['date'])
        return df
    except Exception as e:
        print(f"获取板块 {sector_code} K线出错: {e}")
        return None


# ---------- 批量获取所有板块K线 ----------
def fetch_all_klines(sectors: List[Dict], max_test: int = None):
    """
    遍历板块列表，获取K线并保存到CSV文件
    max_test: 用于测试，只取前N个板块
    """
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    total = len(sectors)
    if max_test:
        sectors = sectors[:max_test]
        total = len(sectors)
        print(f"测试模式：只处理前 {total} 个板块")

    success_count = 0
    for idx, sector in enumerate(sectors):
        code = sector.get('sector_code')
        name = sector.get('sector_name', code)
        print(f"[{idx+1}/{total}] 正在获取板块 {code} ({name}) ...")

        df_kline = fetch_kline(code)
        if df_kline is not None and not df_kline.empty:
            # 保存为CSV，文件名包含板块代码
            filename = f"{code}_kline.csv"
            filepath = os.path.join(OUTPUT_DIR, filename)
            df_kline.to_csv(filepath, index=False, encoding='utf-8-sig')
            print(f"  -> 保存成功: {filepath} (共{len(df_kline)}条)")
            success_count += 1
        else:
            print(f"  -> 获取失败或数据为空")

        # 请求间隔，避免频率过高
        time.sleep(REQUEST_DELAY)

    print(f"完成！成功获取 {success_count}/{total} 个板块的K线数据，保存在目录 {OUTPUT_DIR}")


# ---------- 主程序 ----------
if __name__ == '__main__':
    # 1. 获取板块列表
    sectors = fetch_all_sectors_combined()
    if not sectors:
        print("未获取到板块列表，程序退出")
        exit()

    # 2. 保存板块列表（原功能保留）
    df_sectors = pd.DataFrame(sectors)
    df_sectors.to_csv('us_sectors_combined.csv', index=False, encoding='utf-8-sig')
    print(f"板块列表保存至 us_sectors_combined.csv，共 {len(df_sectors)} 条")

    # 3. 获取每个板块的K线数据（可选：先测试前5个）
    # 若想全部获取，将 max_test=None 或注释掉测试参数
    fetch_all_klines(sectors, max_test=5)   # 建议先测试，确认接口可用后再改为 None