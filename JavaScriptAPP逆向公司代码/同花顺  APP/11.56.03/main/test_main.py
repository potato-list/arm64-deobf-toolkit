# -*- coding: utf-8 -*-
import requests
import time
import pandas as pd
import re
import json
import os
import urllib3
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed, ProcessPoolExecutor
from typing import List, Dict, Optional
from datetime import datetime
import argparse

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ========== 配置 ==========
HEADERS_WEB = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://q.10jqka.com.cn/',
    'Accept': '*/*',
}

HEADERS_APP = {
    'User-Agent': 'Hexin_Gphone/11.59.03 (Royal Flush) okhttp/4.9.0',
    'Accept': '*/*',
}

# ============ 关键配置（可调） ============
THREAD_COUNT = 8            # K线爬取并发线程数
MAX_RETRIES = 5             # 失败重试次数
RETRY_BACKOFF = 1.5         # 重试退避系数
SCAN_DELAY = 0.08           # 港股板块扫描间隔（秒）【调低】
THREAD_DELAY = 0.15         # 每个线程每次请求后的延迟（秒）
SCAN_GAP_THRESHOLD = 60     # 连续空码阈值（调低可提前终止）
HK_SCAN_CONCURRENCY = 4     # 港股代码并行探测线程数（新增）

# K线类型
KLINE_TYPES = {
    'daily':   {'period': '01', 'count': 'last', 'name': '日K线'},
    'weekly':  {'period': '11', 'count': 'last', 'name': '周K线'},
    'monthly': {'period': '21', 'count': 'last', 'name': '月K线'},
}
ENABLE_KLINE_TYPES = ['daily', 'weekly', 'monthly']

# ========== 市场配置 ==========
MARKET_CONFIG = {
    'us': {
        'name': '美股',
        'market_id': '89',
        'sector_api': 'https://eq.10jqka.com.cn/open/api/gmg_homepage_sector/us/sector/v1/list',
        'output_dir': 'us_sector_kline',
        'list_file': 'us_sectors_combined.csv',
        'code_prefix': '86',
    },
    'hk': {
        'name': '港股',
        'market_id': '89',
        'sector_api': None,
        'output_dir': 'hk_sector_kline',
        'list_file': 'hk_sectors_combined.csv',
        'code_prefix': '87',
        'cache_file': 'hk_sectors_cached.csv',  # 新增缓存文件
    }
}

# 实时行情字段映射
REALTIME_FIELDS = {
    '5': 'code',
    '6': 'prev_close',
    '7': 'open',
    '8': 'high',
    '9': 'low',
    '10': 'price',
    '12': 'limit_status',
    '13': 'volume',
    '19': 'amount',
    '49': 'current_lot',
    '264648': 'change',
    '199112': 'change_pct',
    '1968584': 'turnover_rate',
    '3153': 'pe_ratio',
    '1771976': 'amplitude',
}

# 线程锁
_print_lock = threading.Lock()
_file_lock = threading.Lock()
_thread_local = threading.local()


def _get_session() -> requests.Session:
    if not hasattr(_thread_local, 'session'):
        session = requests.Session()
        session.headers.update(HEADERS_WEB)
        session.verify = False
        _thread_local.session = session
    return _thread_local.session


def _safe_print(*args, **kwargs):
    with _print_lock:
        print(*args, **kwargs)


def _request_with_retry(url: str, max_retries: int = MAX_RETRIES, timeout: int = 15) -> Optional[str]:
    session = _get_session()
    for attempt in range(max_retries):
        try:
            resp = session.get(url, timeout=timeout)
            if resp.status_code == 200:
                return resp.text
            elif resp.status_code in [502, 504]:
                wait = RETRY_BACKOFF ** attempt + THREAD_DELAY
                if attempt < max_retries - 1:
                    time.sleep(wait)
                    continue
                return None
            else:
                return None
        except requests.RequestException:
            if attempt < max_retries - 1:
                time.sleep(RETRY_BACKOFF ** attempt)
                continue
            return None
    return None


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
        try:
            resp = requests.get(url, params=params, headers=HEADERS_APP, timeout=10, verify=False).json()
        except Exception as e:
            _safe_print(f"  tag={tag} 请求失败: {e}")
            continue
        if resp.get('status_code') != 0:
            _safe_print(f"  tag={tag} 请求失败: {resp.get('status_msg')}")
            continue
        data = resp.get('data', {})
        total = int(data.get('total', 0) or 0)
        sector_list = data.get('sector_list', [])
        _safe_print(f"  tag={tag}, 总数={total}, 返回={len(sector_list)}")
        for item in sector_list:
            code = item.get('sector_code')
            if code and code not in seen_codes:
                seen_codes.add(code)
                item['market'] = 'us'
                item['tag'] = tag
                item['sector_name'] = item.get('sector_name', '')
                all_sectors.append(item)

    _safe_print(f"  美股合并去重后共 {len(all_sectors)} 个板块")
    return all_sectors


# ========== 港股扫描（并行优化 + 缓存） ==========
def _check_hk_code(code: str, market_id: str) -> Optional[Dict]:
    """探测单个港股代码是否为有效板块，返回板块信息或None"""
    url = f"https://d.10jqka.com.cn/v6/line/{market_id}_{code}/01/last.js"
    text = _request_with_retry(url, max_retries=2, timeout=8)
    if not text:
        return None
    m_name = re.search(r'"name":"([^"]*)"', text)
    m_total = re.search(r'"total":"?(\d+)"?', text)
    if not m_name:
        return None
    name_raw = m_name.group(1)
    try:
        name = name_raw.encode().decode('unicode_escape')
    except:
        name = name_raw
    if '[HK]' in name:
        total = int(m_total.group(1)) if m_total else 0
        clean_name = name.replace('[HK]', '').strip()
        return {
            'sector_code': code,
            'sector_name': clean_name,
            'market': 'hk',
            'tag': 'unknown',  # 稍后通过范围判断
            'kline_total': total,
            'sector_market_id': int(market_id),
            'has_data': total > 0,
        }
    return None


def scan_hk_sectors_parallel(force_rescan: bool = False) -> List[Dict]:
    """并行扫描港股板块列表，支持缓存"""
    config = MARKET_CONFIG['hk']
    cache_file = config['cache_file']

    # 如果缓存存在且不强制重扫，直接加载
    if not force_rescan and os.path.exists(cache_file):
        _safe_print(f"  发现港股板块缓存文件 {cache_file}，直接加载...")
        try:
            df = pd.read_csv(cache_file, encoding='utf-8-sig')
            sectors = df.to_dict('records')
            _safe_print(f"  从缓存加载 {len(sectors)} 个板块（有数据: {sum(1 for s in sectors if s.get('has_data'))} 个）")
            return sectors
        except Exception as e:
            _safe_print(f"  缓存加载失败，重新扫描: {e}")

    _safe_print("  开始并行扫描港股板块代码（通过K线API探测）...")
    market_id = MARKET_CONFIG['hk']['market_id']
    scan_ranges = [
        ('industry', 871001, 871499),
        ('concept',  875001, 875499),
    ]
    all_sectors = []
    seen_codes = set()
    found_count = 0
    gap_count = 0

    for tag, start, end in scan_ranges:
        _safe_print(f"  扫描 {tag} 代码段 {start}-{end} ...")
        codes_to_check = [str(num) for num in range(start, end + 1)]
        # 使用线程池并行探测
        with ThreadPoolExecutor(max_workers=HK_SCAN_CONCURRENCY) as executor:
            future_to_code = {executor.submit(_check_hk_code, code, market_id): code for code in codes_to_check}
            for future in as_completed(future_to_code):
                code = future_to_code[future]
                try:
                    result = future.result(timeout=10)
                except Exception:
                    result = None
                if result:
                    if code not in seen_codes:
                        seen_codes.add(code)
                        result['tag'] = tag
                        all_sectors.append(result)
                        found_count += 1
                        gap_count = 0
                    else:
                        gap_count += 1
                else:
                    gap_count += 1
                # 提前终止条件
                if gap_count >= SCAN_GAP_THRESHOLD and found_count > 0:
                    _safe_print(f"  连续 {SCAN_GAP_THRESHOLD} 个空码，提前终止 {tag} 扫描")
                    # 取消剩余任务（不优雅，但可忽略）
                    break
                time.sleep(SCAN_DELAY)  # 控制总体请求速率

        tag_name = '行业' if tag == 'industry' else '概念'
        has_data_count = sum(1 for s in all_sectors if s['tag'] == tag and s.get('has_data'))
        _safe_print(f"  港股{tag_name}板块: 找到 {found_count} 个（其中有K线数据: {has_data_count} 个）")

    total_with_data = sum(1 for s in all_sectors if s.get('has_data'))
    _safe_print(f"  港股合并去重后共 {len(all_sectors)} 个板块（有K线数据: {total_with_data} 个）")

    # 保存缓存
    if all_sectors:
        df = pd.DataFrame(all_sectors)
        df.to_csv(cache_file, index=False, encoding='utf-8-sig')
        _safe_print(f"  港股板块列表已缓存至 {cache_file}")
    return all_sectors


# ========== 获取板块列表（入口） ==========
def fetch_all_sectors(markets: List[str] = None, force_hk_rescan: bool = False) -> Dict[str, List[Dict]]:
    if markets is None:
        markets = ['us', 'hk']
    result = {}
    for market in markets:
        config = MARKET_CONFIG[market]
        _safe_print(f"\n{'='*50}")
        _safe_print(f"获取{config['name']}板块列表...")
        _safe_print('='*50)
        if market == 'us':
            result[market] = fetch_us_sectors()
        elif market == 'hk':
            result[market] = scan_hk_sectors_parallel(force_rescan=force_hk_rescan)
    return result


# ========== 解析K线JSONP ==========
def parse_kline_response(text: str) -> Optional[Dict]:
    match = re.search(r'\((\{.*\})\)', text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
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
        date_str = fields[0][:8]
        try:
            klines.append({
                'date': date_str,
                'open': float(fields[1]),
                'close': float(fields[2]),
                'high': float(fields[3]),
                'low': float(fields[4]),
                'volume': int(float(fields[5])),
                'amount': float(fields[6]),
            })
        except (ValueError, IndexError):
            continue
    return klines


# ========== 实时行情 ==========
def fetch_realtime(sector_code: str, market: str = 'us') -> Optional[Dict]:
    market_id = MARKET_CONFIG[market]['market_id']
    url = f"https://d.10jqka.com.cn/v6/realhead/{market_id}_{sector_code}/last.js"
    text = _request_with_retry(url, max_retries=MAX_RETRIES, timeout=10)
    if not text:
        return None
    data = parse_kline_response(text)
    if not data:
        return None
    items = data.get('items', {})
    result = {}
    for fid, fname in REALTIME_FIELDS.items():
        val = items.get(fid, '')
        if val != '':
            try:
                result[fname] = float(val)
            except (ValueError, TypeError):
                result[fname] = val
        else:
            result[fname] = None
    result['name'] = items.get('name', '')
    result['update_time'] = items.get('updateTime', '')
    result['market'] = market
    result['fetch_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    return result


# ========== 获取单个板块K线 ==========
def fetch_kline_single(sector_code: str, sector_name: str, market: str,
                       kline_type: str) -> Optional[pd.DataFrame]:
    config = KLINE_TYPES[kline_type]
    period = config['period']
    count = config['count']
    market_id = MARKET_CONFIG[market]['market_id']
    url = f"https://d.10jqka.com.cn/v6/line/{market_id}_{sector_code}/{period}/{count}.js"
    text = _request_with_retry(url, max_retries=MAX_RETRIES, timeout=20)
    if not text:
        return None
    data = parse_kline_response(text)
    if not data:
        return None
    total = int(data.get('total', 0) or 0)
    kline_list = parse_kline_data(data.get('data', ''))
    if not kline_list or total == 0:
        return None
    df = pd.DataFrame(kline_list)
    df['sector_code'] = sector_code
    df['sector_name'] = sector_name
    df['market'] = market
    df['kline_type'] = kline_type
    return df


# ========== 单个板块爬取任务 ==========
def crawl_sector_task(sector: Dict, market: str, output_dir: str,
                      progress: Dict, progress_lock: threading.Lock) -> Dict:
    code = sector.get('sector_code')
    name = sector.get('sector_name', code)
    result = {
        'code': code,
        'name': name,
        'success': {kt: False for kt in ENABLE_KLINE_TYPES},
        'kline_count': {kt: 0 for kt in ENABLE_KLINE_TYPES},
        'realtime': None,
    }
    try:
        rt = fetch_realtime(code, market)
        if rt:
            result['realtime'] = rt
        for kt in ENABLE_KLINE_TYPES:
            kt_name = KLINE_TYPES[kt]['name']
            filename = f"{code}_{kt}.csv"
            filepath = os.path.join(output_dir, filename)
            if os.path.exists(filepath):
                try:
                    df_existing = pd.read_csv(filepath, encoding='utf-8-sig')
                    if len(df_existing) > 0:
                        result['success'][kt] = True
                        result['kline_count'][kt] = len(df_existing)
                        continue
                except:
                    pass
            df_kline = fetch_kline_single(code, name, market, kt)
            if df_kline is not None and not df_kline.empty:
                with _file_lock:
                    df_kline.to_csv(filepath, index=False, encoding='utf-8-sig')
                result['success'][kt] = True
                result['kline_count'][kt] = len(df_kline)
            time.sleep(THREAD_DELAY)
    except Exception:
        pass

    with progress_lock:
        progress['done'] += 1
        d = progress['done']
        t = progress['total']
        pct = d / t * 100 if t > 0 else 0
        status_parts = []
        for kt in ENABLE_KLINE_TYPES:
            kn = KLINE_TYPES[kt]['name']
            if result['success'][kt]:
                status_parts.append(f"{kn}:{result['kline_count'][kt]}条")
            else:
                status_parts.append(f"{kn}:无")
        status = ' '.join(status_parts)
        rt_info = ''
        if result['realtime']:
            rp = result['realtime'].get('price', '-')
            rcp = result['realtime'].get('change_pct', '-')
            if rcp is not None and rcp != '-':
                sign = '+' if float(rcp) > 0 else ''
                rt_info = f" 现价:{rp}({sign}{rcp}%)"
        _safe_print(f"  [{d}/{t} {pct:.1f}%] {code} {name} {status}{rt_info}")
    return result


# ========== 多线程批量爬取 ==========
def fetch_all_klines_threaded(sectors: List[Dict], market: str, max_test: int = None):
    config = MARKET_CONFIG[market]
    output_dir = config['output_dir']
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    total = len(sectors)
    if max_test:
        sectors = sectors[:max_test]
        total_todo = len(sectors)
        _safe_print(f"\n测试模式：只处理前 {total_todo} 个{config['name']}板块")
    else:
        total_todo = total

    _clean_empty_cache(output_dir)
    progress = {'done': 0, 'total': total_todo}
    progress_lock = threading.Lock()

    all_kline_data = {kt: [] for kt in ENABLE_KLINE_TYPES}
    all_realtime = []
    success_count = {kt: 0 for kt in ENABLE_KLINE_TYPES}
    empty_count = {kt: 0 for kt in ENABLE_KLINE_TYPES}
    fail_count = 0
    rt_success = 0

    _safe_print(f"\n{'='*60}")
    _safe_print(f"开始爬取{config['name']}板块（{THREAD_COUNT}线程并发）")
    _safe_print(f"{'='*60}")

    with ThreadPoolExecutor(max_workers=THREAD_COUNT, thread_name_prefix='crawler') as executor:
        futures = {
            executor.submit(crawl_sector_task, s, market, output_dir, progress, progress_lock): s
            for s in sectors
        }
        for future in as_completed(futures):
            try:
                res = future.result()
            except Exception:
                continue
            for kt in ENABLE_KLINE_TYPES:
                if res['success'][kt]:
                    success_count[kt] += 1
                    filepath = os.path.join(output_dir, f"{res['code']}_{kt}.csv")
                    try:
                        df = pd.read_csv(filepath, encoding='utf-8-sig')
                        all_kline_data[kt].append(df)
                    except:
                        pass
                else:
                    empty_count[kt] += 1
            if res['realtime']:
                all_realtime.append(res['realtime'])
                rt_success += 1
            if not any(res['success'].values()):
                fail_count += 1

    _safe_print(f"\n{'='*60}")
    _safe_print(f"{config['name']}板块K线爬取结果:")
    for kt in ENABLE_KLINE_TYPES:
        kt_name = KLINE_TYPES[kt]['name']
        if all_kline_data[kt]:
            combined = pd.concat(all_kline_data[kt], ignore_index=True)
            combined_path = os.path.join(output_dir, f"all_sectors_{kt}.csv")
            with _file_lock:
                combined.to_csv(combined_path, index=False, encoding='utf-8-sig')
            _safe_print(f"  {kt_name}: 成功 {success_count[kt]}/{total_todo}, 无数据 {empty_count[kt]}, 共 {len(combined)} 条K线 -> {combined_path}")
        else:
            _safe_print(f"  {kt_name}: 无数据 (共{empty_count[kt]}个板块返回空)")

    if all_realtime:
        df_rt = pd.DataFrame(all_realtime)
        rt_path = os.path.join(output_dir, "realtime_quotes.csv")
        with _file_lock:
            df_rt.to_csv(rt_path, index=False, encoding='utf-8-sig')
        _safe_print(f"  实时行情: 成功 {rt_success}/{total_todo} -> {rt_path}")
        _safe_print(f"  实时行情字段: 代码、名称、现价、涨跌额、涨跌幅、开盘、最高、最低、昨收、成交量、成交额、换手率、振幅、PE等")

    _safe_print(f"  完全失败(所有K线类型均无数据): {fail_count} 个板块")
    _safe_print(f"  数据保存在目录: {os.path.abspath(output_dir)}")
    return all_kline_data, all_realtime


def _clean_empty_cache(output_dir: str):
    if not os.path.exists(output_dir):
        return
    for f in os.listdir(output_dir):
        if f.endswith('.csv'):
            fpath = os.path.join(output_dir, f)
            try:
                if os.path.getsize(fpath) < 50:
                    os.remove(fpath)
            except:
                pass


# ========== 主程序 ==========
def main():
    parser = argparse.ArgumentParser(description='同花顺板块K线爬虫（优化版）')
    parser.add_argument('--markets', nargs='+', default=['us', 'hk'], choices=['us', 'hk'],
                        help='要爬取的市场，如 us hk')
    parser.add_argument('--max-test', type=int, default=None,
                        help='测试模式下只爬取前N个板块')
    parser.add_argument('--force-hk-rescan', action='store_true',
                        help='强制重新扫描港股板块列表（忽略缓存）')
    args = parser.parse_args()

    start_time = time.time()
    all_market_sectors = {}

    # 获取板块列表
    all_sectors_dict = fetch_all_sectors(markets=args.markets, force_hk_rescan=args.force_hk_rescan)

    for market in args.markets:
        config = MARKET_CONFIG[market]
        sectors = all_sectors_dict.get(market, [])
        if not sectors:
            _safe_print(f"\n未获取到{config['name']}板块列表，跳过")
            continue
        df_sectors = pd.DataFrame(sectors)
        list_path = config['list_file']
        df_sectors.to_csv(list_path, index=False, encoding='utf-8-sig')
        _safe_print(f"\n{config['name']}板块列表保存至 {list_path}，共 {len(df_sectors)} 条")
        all_market_sectors[market] = sectors

    # 爬取K线
    for market in args.markets:
        config = MARKET_CONFIG[market]
        sectors = all_market_sectors.get(market, [])
        if not sectors:
            continue
        _safe_print(f"\n{'#'*60}")
        _safe_print(f"# 开始爬取{config['name']}板块K线+实时行情")
        _safe_print(f"{'#'*60}")
        fetch_all_klines_threaded(sectors, market, max_test=args.max_test)

    elapsed = time.time() - start_time
    _safe_print(f"\n{'#'*60}")
    _safe_print(f"# 全部完成！耗时 {elapsed:.1f} 秒")
    _safe_print(f"{'#'*60}")
    for market in args.markets:
        config = MARKET_CONFIG[market]
        list_path = config['list_file']
        output_dir = config['output_dir']
        _safe_print(f"  {config['name']}: 板块列表={list_path}, K线目录={output_dir}/")
        _safe_print(f"    实时行情: {output_dir}/realtime_quotes.csv")


if __name__ == '__main__':
    main()





