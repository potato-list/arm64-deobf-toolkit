import requests
import time
import pandas as pd
import re
import json
import os
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# ========== 配置 ==========
HEADERS_APP = {
    'User-Agent': "Hexin_Gphone/11.59.03 (Royal Flush) hxtheme/0 innerversion/G037.09.163.1.32 followPhoneSystemTheme/0 userid/-886754511 getHXAPPAccessibilityMode/0 hxNewFont/1 isVip/0 getHXAPPFontSetting/normal getHXAPPAdaptOldSetting/0 okhttp/4.9.0",
    'Connection': "Keep-Alive",
    'Accept-Encoding': "gzip"
}

HEADERS_WEB = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://www.10jqka.com.cn/',
}

REQUEST_DELAY = 0.2          # 每个请求间隔（秒），多线程下每个线程内部使用
MAX_RETRIES = 3
SCAN_DELAY = 0.05            # 港股板块扫描间隔（秒）

# K线类型配置（日线优先使用 last，若无效则降级到年份接口）
KLINE_TYPES = {
    'daily':  {'period': '01', 'count': 'last', 'name': '日K线'},
    'weekly': {'period': '11', 'count': 'last', 'name': '周K线'},
    'monthly':{'period': '21', 'count': 'last', 'name': '月K线'},
}
ENABLE_KLINE_TYPES = ['daily', 'weekly', 'monthly']

# ★ 新增：是否获取实时数据（分时最新快照）
ENABLE_REALTIME = True

# 多线程配置
MAX_WORKERS = 8              # 同时处理的板块数量（请根据网络和API限制调整）
THREAD_DELAY = 0.1           # 每个线程内部请求间隔（秒）

# ========== 市场配置 ==========
MARKET_CONFIG = {
    'us': {
        'name': '美股',
        'market_id': '89',
        'sector_api': 'https://eq.10jqka.com.cn/open/api/gmg_homepage_sector/us/sector/v1/list',
        'output_dir': 'us_sector_kline',
        'list_file': 'us_sectors_combined.csv',
    },
    'hk': {
        'name': '港股',
        'market_id': '89',
        'sector_api': None,
        'output_dir': 'hk_sector_kline',
        'list_file': 'hk_sectors_combined.csv',
    }
}

# 线程锁（用于文件写入和打印）
print_lock = threading.Lock()
file_lock = threading.Lock()

# ========== 获取美股板块列表 ==========
def fetch_us_sectors() -> List[Dict]:
    config = MARKET_CONFIG['us']
    url = config['sector_api']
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
        resp = requests.get(url, params=params, headers=HEADERS_APP, timeout=10).json()
        if resp.get('status_code') != 0:
            print(f"  tag={tag} 请求失败: {resp.get('status_msg')}")
            continue
        data = resp.get('data', {})
        sector_list = data.get('sector_list', [])
        print(f"  tag={tag}, 总数={data.get('total',0)}, 返回={len(sector_list)}")
        for item in sector_list:
            code = item.get('sector_code')
            if code and code not in seen_codes:
                seen_codes.add(code)
                item['market'] = 'us'
                item['tag'] = tag
                all_sectors.append(item)
    print(f"  美股合并去重后共 {len(all_sectors)} 个板块")
    return all_sectors

# ========== 扫描港股板块列表 ==========
def scan_hk_sectors() -> List[Dict]:
    market_id = MARKET_CONFIG['hk']['market_id']
    all_sectors = []
    seen_codes = set()
    scan_ranges = [
        ('industry', 871001, 871500),
        ('concept',  875001, 875500),
    ]
    GAP_THRESHOLD = 50
    print("  开始扫描港股板块代码（通过K线API探测名称）...")
    session = requests.Session()
    session.headers.update(HEADERS_WEB)
    for tag, start, end in scan_ranges:
        found = 0
        gap = 0
        for code_num in range(start, end + 1):
            code = str(code_num)
            url = f"https://d.10jqka.com.cn/v6/line/{market_id}_{code}/01/last1.js"
            try:
                resp = session.get(url, timeout=5)
                is_valid = False
                if resp.status_code == 200 and 'name' in resp.text:
                    m_name = re.search(r'"name":"([^"]*)"', resp.text)
                    m_total = re.search(r'"total":(\d+)', resp.text)
                    if m_name:
                        name_raw = m_name.group(1)
                        try:
                            name = name_raw.encode().decode('unicode_escape')
                        except:
                            name = name_raw
                        if '[HK]' in name and code not in seen_codes:
                            seen_codes.add(code)
                            total = int(m_total.group(1)) if m_total else 0
                            all_sectors.append({
                                'sector_code': code,
                                'sector_name': name.replace('[HK]', '').strip(),
                                'market': 'hk',
                                'tag': tag,
                                'kline_total': total,
                                'sector_market_id': int(market_id),
                            })
                            found += 1
                            gap = 0
                            is_valid = True
                if not is_valid:
                    gap += 1
            except:
                gap += 1
            if gap >= GAP_THRESHOLD and found > 0:
                break
            time.sleep(SCAN_DELAY)
        tag_name = '行业' if tag == 'industry' else '概念'
        print(f"  港股{tag_name}板块: 找到 {found} 个")
    print(f"  港股合并去重后共 {len(all_sectors)} 个板块")
    return all_sectors

# ========== 获取板块列表（统一入口） ==========
def fetch_all_sectors(markets: List[str] = None) -> Dict[str, List[Dict]]:
    if markets is None:
        markets = ['us', 'hk']
    result = {}
    for market in markets:
        config = MARKET_CONFIG[market]
        print(f"\n{'='*50}")
        print(f"获取{config['name']}板块列表...")
        print('='*50)
        if market == 'us':
            result[market] = fetch_us_sectors()
        elif market == 'hk':
            result[market] = scan_hk_sectors()
    return result

# ========== 解析K线 ==========
def parse_kline_response(text: str) -> Optional[Dict]:
    match = re.search(r'\((\{.*\})\)', text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except:
        return None

def parse_kline_data(data_str: str) -> List[Dict]:
    klines = []
    if not data_str:
        return klines
    for line in data_str.split(';'):
        line = line.strip()
        if not line:
            continue
        fields = line.split(',')
        if len(fields) < 7:
            continue
        date_str = fields[0]
        if len(date_str) > 8:
            date_str = date_str[:8]
        try:
            klines.append({
                'date': date_str,
                'open': float(fields[1]),
                'close': float(fields[2]),
                'high': float(fields[3]),
                'low': float(fields[4]),
                'volume': int(fields[5]),
                'amount': float(fields[6]),
            })
        except:
            continue
    return klines

# ========== 获取单个板块的某类型K线（含年份降级） ==========
def fetch_kline(sector_code: str, sector_name: str, market: str, kline_type: str) -> Optional[pd.DataFrame]:
    if kline_type not in KLINE_TYPES:
        return None
    config = KLINE_TYPES[kline_type]
    period = config['period']
    count = config['count']
    market_id = MARKET_CONFIG[market]['market_id']
    url = f"https://d.10jqka.com.cn/v6/line/{market_id}_{sector_code}/{period}/{count}.js"
    
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(url, headers=HEADERS_WEB, timeout=15)
            if resp.status_code == 200:
                data = parse_kline_response(resp.text)
                if data:
                    total = int(data.get('total', 0) or 0)
                    kline_list = parse_kline_data(data.get('data', ''))
                    if kline_list and total > 0:
                        df = pd.DataFrame(kline_list)
                        df['sector_code'] = sector_code
                        df['sector_name'] = sector_name
                        df['market'] = market
                        df['kline_type'] = kline_type
                        return df
                    else:
                        # 日K线且返回空，尝试年份接口
                        if kline_type == 'daily':
                            df_year = fetch_kline_by_year(sector_code, sector_name, market)
                            if df_year is not None and not df_year.empty:
                                return df_year
                        return None
                else:
                    if attempt < MAX_RETRIES - 1:
                        time.sleep(1)
                        continue
            elif resp.status_code in [502, 504]:
                time.sleep(1 * (attempt + 1))
                continue
            else:
                return None
        except:
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)
                continue
    return None

def fetch_kline_by_year(sector_code: str, sector_name: str, market: str) -> Optional[pd.DataFrame]:
    """按年份获取日K线（备用方案）"""
    market_id = MARKET_CONFIG[market]['market_id']
    period = '01'
    all_klines = []
    for year in range(2018, 2027):
        url = f"https://d.10jqka.com.cn/v6/line/{market_id}_{sector_code}/{period}/{year}.js"
        try:
            resp = requests.get(url, headers=HEADERS_WEB, timeout=10)
            if resp.status_code == 200:
                data = parse_kline_response(resp.text)
                if data:
                    kline_list = parse_kline_data(data.get('data', ''))
                else:
                    kline_list = parse_kline_data(resp.text.strip())
                if kline_list:
                    all_klines.extend(kline_list)
            elif resp.status_code in [502, 504]:
                time.sleep(0.5)
                continue
            else:
                break
        except:
            continue
        time.sleep(0.1)
    if all_klines:
        seen = set()
        unique = []
        for k in all_klines:
            if k['date'] not in seen:
                seen.add(k['date'])
                unique.append(k)
        unique.sort(key=lambda x: x['date'])
        df = pd.DataFrame(unique)
        df['sector_code'] = sector_code
        df['sector_name'] = sector_name
        df['market'] = market
        df['kline_type'] = 'daily'
        return df
    return None

def fetch_realtime(sector_code: str, sector_name: str, market: str) -> Optional[Dict]:
    """
    获取实时行情数据（最新价、涨跌幅、成交量、成交额等）
    优先使用 real 接口，若失败则尝试 minute 接口提取最后一条分时
    """
    market_id = MARKET_CONFIG[market]['market_id']
    
    # ---- 尝试1：使用 real 接口（最准确） ----
    real_url = f"https://d.10jqka.com.cn/v6/real/{market_id}_{sector_code}.js"
    try:
        resp = requests.get(real_url, headers=HEADERS_WEB, timeout=8)
        if resp.status_code == 200:
            data = parse_kline_response(resp.text)
            if data:
                # real接口返回结构通常为 {"data": {"price":..., "change":..., "change_pct":..., "open":..., "high":..., "low":..., "volume":..., "amount":..., "turnover":..., "pre_close":..., "time":...}}
                real_data = data.get('data', {})
                if real_data:
                    # 提取字段（转成合适类型）
                    price = float(real_data.get('price', 0))
                    pre_close = float(real_data.get('pre_close', 0))
                    change = float(real_data.get('change', 0))
                    change_pct = float(real_data.get('change_pct', 0))
                    open_price = float(real_data.get('open', 0))
                    high = float(real_data.get('high', 0))
                    low = float(real_data.get('low', 0))
                    volume = int(real_data.get('volume', 0))
                    amount = float(real_data.get('amount', 0))
                    turnover = float(real_data.get('turnover', 0)) if real_data.get('turnover') else None
                    time_str = real_data.get('time', '')
                    return {
                        'sector_code': sector_code,
                        'sector_name': sector_name,
                        'market': market,
                        'time': time_str,
                        'price': price,
                        'pre_close': pre_close,
                        'change': change,
                        'change_pct': change_pct,
                        'open': open_price,
                        'high': high,
                        'low': low,
                        'volume': volume,
                        'amount': amount,
                        'avg_price': None,  # real接口无均价
                        'turnover': turnover,
                    }
    except Exception as e:
        # 可以取消注释下面一行以调试
        # print(f"real接口异常 {sector_code}: {e}")
        pass
    
    # ---- 尝试2：使用 minute 接口（从分时最后一条提取） ----
    minute_url = f"https://d.10jqka.com.cn/v6/line/{market_id}_{sector_code}/01/minute.js"
    try:
        resp = requests.get(minute_url, headers=HEADERS_WEB, timeout=8)
        if resp.status_code == 200:
            data = parse_kline_response(resp.text)
            if data and 'data' in data:
                data_str = data['data']
                if data_str:
                    lines = data_str.split(';')
                    if lines:
                        # 取最后一条非空行
                        last_line = None
                        for line in reversed(lines):
                            if line.strip():
                                last_line = line.strip()
                                break
                        if last_line:
                            fields = last_line.split(',')
                            if len(fields) >= 3:
                                time_str = fields[0]
                                price = float(fields[1]) if fields[1] else 0.0
                                volume = int(fields[2]) if fields[2] else 0
                                avg_price = float(fields[3]) if len(fields) > 3 and fields[3] else price
                                amount = float(fields[4]) if len(fields) > 4 and fields[4] else 0.0
                                pre_close = float(data.get('pre', 0))
                                change = price - pre_close
                                change_pct = (change / pre_close * 100) if pre_close != 0 else 0.0
                                return {
                                    'sector_code': sector_code,
                                    'sector_name': sector_name,
                                    'market': market,
                                    'time': time_str,
                                    'price': price,
                                    'pre_close': pre_close,
                                    'change': change,
                                    'change_pct': change_pct,
                                    'open': None,
                                    'high': None,
                                    'low': None,
                                    'volume': volume,
                                    'amount': amount,
                                    'avg_price': avg_price,
                                    'turnover': None,
                                }
    except Exception as e:
        # print(f"minute接口异常 {sector_code}: {e}")
        pass

    return None
# ========== 多线程处理单个板块（三种K线 + 实时） ==========
def process_sector(sector: Dict, market: str, output_dir: str, stats: dict) -> Dict:
    """处理一个板块的所有K线类型，并获取实时数据"""
    code = sector.get('sector_code')
    name = sector.get('sector_name', code)
    tag = sector.get('tag', 'unknown')
    result = {'code': code, 'name': name, 'success': False, 'types': {}}
    
    # ---- 1. 爬取K线 ----
    for kt in ENABLE_KLINE_TYPES:
        kt_name = KLINE_TYPES[kt]['name']
        filename = f"{code}_{kt}.csv"
        filepath = os.path.join(output_dir, filename)
        
        # 检查缓存
        if os.path.exists(filepath):
            try:
                df_existing = pd.read_csv(filepath, encoding='utf-8-sig')
                if len(df_existing) > 0:
                    result['types'][kt] = {'status': 'cached', 'count': len(df_existing)}
                    result['success'] = True
                    continue
            except:
                pass
        
        # 请求数据
        df = fetch_kline(code, name, market, kt)
        if df is not None and not df.empty:
            with file_lock:
                df.to_csv(filepath, index=False, encoding='utf-8-sig')
            result['types'][kt] = {'status': 'success', 'count': len(df)}
            result['success'] = True
        else:
            result['types'][kt] = {'status': 'empty', 'count': 0}
        
        time.sleep(THREAD_DELAY)  # 每个线程内请求间隔
    
    # ---- 2. 爬取实时数据（快照） ----
    realtime_info = None
    if ENABLE_REALTIME:
        rt = fetch_realtime(code, name, market)
        if rt:
            realtime_info = rt
            # 保存实时数据到csv
            rt_path = os.path.join(output_dir, f"{code}_realtime.csv")
            with file_lock:
                pd.DataFrame([rt]).to_csv(rt_path, index=False, encoding='utf-8-sig')
    
    # ---- 3. 打印进度 ----
    with print_lock:
        stats['total'] += 1
        for kt in ENABLE_KLINE_TYPES:
            status = result['types'].get(kt, {}).get('status', 'empty')
            count = result['types'].get(kt, {}).get('count', 0)
            if status == 'success' or status == 'cached':
                stats['success'][kt] += 1
            elif status == 'empty':
                stats['empty'][kt] += 1
        if not result['success']:
            stats['fail'] += 1
        
        # 构建输出信息
        info_parts = []
        for kt in ENABLE_KLINE_TYPES:
            st = result['types'].get(kt, {}).get('status', 'empty')
            cnt = result['types'].get(kt, {}).get('count', 0)
            if st == 'cached':
                info_parts.append(f"[{KLINE_TYPES[kt]['name']}:缓存{cnt}条]")
            elif st == 'success':
                info_parts.append(f"[{KLINE_TYPES[kt]['name']}:{cnt}条]")
            else:
                info_parts.append(f"[{KLINE_TYPES[kt]['name']}:无数据]")
        # 添加实时信息
        if realtime_info:
            rt_str = f"[实时] {realtime_info['price']:.2f} {realtime_info['change_pct']:+.2f}% 量:{realtime_info['volume']} 额:{realtime_info['amount']:.2f}"
        else:
            rt_str = "[实时] 无"
        print(f"[{stats['total']}/{stats['total_todo']}] {code} {name} " + " ".join(info_parts) + " " + rt_str)
    
    return result

# ========== 批量多线程爬取 ==========
def fetch_all_klines_multithread(sectors: List[Dict], market: str, max_test: int = None):
    config = MARKET_CONFIG[market]
    output_dir = config['output_dir']
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    total = len(sectors)
    if max_test:
        sectors = sectors[:max_test]
        total_todo = len(sectors)
        print(f"\n测试模式：只处理前 {total_todo} 个{config['name']}板块")
    else:
        total_todo = total
    
    # 统计信息（线程安全）
    stats = {
        'total': 0,
        'total_todo': total_todo,
        'success': {kt: 0 for kt in ENABLE_KLINE_TYPES},
        'empty': {kt: 0 for kt in ENABLE_KLINE_TYPES},
        'fail': 0,
    }
    
    # 使用线程池并发处理
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = []
        for sector in sectors:
            futures.append(executor.submit(process_sector, sector, market, output_dir, stats))
        # 等待所有任务完成
        for future in as_completed(futures):
            _ = future.result()
    
    # 合并保存K线（单独文件已有）
    print(f"\n{'='*60}")
    print(f"{config['name']}板块K线爬取结果:")
    for kt in ENABLE_KLINE_TYPES:
        kt_name = KLINE_TYPES[kt]['name']
        all_files = []
        for sector in sectors:
            code = sector['sector_code']
            filepath = os.path.join(output_dir, f"{code}_{kt}.csv")
            if os.path.exists(filepath):
                try:
                    df = pd.read_csv(filepath, encoding='utf-8-sig')
                    if not df.empty:
                        all_files.append(df)
                except:
                    pass
        if all_files:
            combined = pd.concat(all_files, ignore_index=True)
            combined_path = os.path.join(output_dir, f"all_sectors_{kt}.csv")
            combined.to_csv(combined_path, index=False, encoding='utf-8-sig')
            print(f"  {kt_name}: 成功 {stats['success'][kt]}/{total_todo}, 无数据 {stats['empty'][kt]}, 共 {len(combined)} 条K线 -> {combined_path}")
        else:
            print(f"  {kt_name}: 无数据 (共{stats['empty'][kt]}个板块返回空)")
    print(f"  完全失败: {stats['fail']} 个板块")
    print(f"  数据保存在目录: {output_dir}")

# ========== 主程序 ==========
if __name__ == '__main__':
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    # 选择要爬取的市场
    TARGET_MARKETS = ['us', 'hk']   # 或 ['hk'] 仅港股
    MAX_TEST = None                 # 测试前N个，None表示全部
    
    # 1. 获取板块列表
    all_sectors_dict = fetch_all_sectors(TARGET_MARKETS)
    
    # 2. 保存列表
    all_market_sectors = {}
    for market in TARGET_MARKETS:
        config = MARKET_CONFIG[market]
        sectors = all_sectors_dict.get(market, [])
        if not sectors:
            print(f"\n未获取到{config['name']}板块列表，跳过")
            continue
        df_sectors = pd.DataFrame(sectors)
        df_sectors.to_csv(config['list_file'], index=False, encoding='utf-8-sig')
        print(f"\n{config['name']}板块列表保存至 {config['list_file']}，共 {len(df_sectors)} 条")
        all_market_sectors[market] = sectors
    
    # 3. 多线程爬取K线 + 实时数据
    for market in TARGET_MARKETS:
        config = MARKET_CONFIG[market]
        sectors = all_market_sectors.get(market, [])
        if not sectors:
            continue
        print(f"\n{'#'*60}")
        print(f"# 开始多线程爬取{config['name']}板块K线 + 实时数据 (线程数={MAX_WORKERS})")
        print(f"{'#'*60}")
        fetch_all_klines_multithread(sectors, market, max_test=MAX_TEST)
    
    print(f"\n{'#'*60}")
    print(f"# 全部完成！")
    print(f"{'#'*60}")
    for market in TARGET_MARKETS:
        config = MARKET_CONFIG[market]
        print(f"  {config['name']}: 板块列表={config['list_file']}, 数据目录={config['output_dir']}/")




