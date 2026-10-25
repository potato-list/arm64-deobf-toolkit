import sys
import random
import json
from time import sleep
from typing import Optional, List, Dict
from datetime import date, datetime, timedelta
import requests
from fake_useragent import UserAgent
from concurrent.futures import ThreadPoolExecutor, as_completed
# python 获取所有的sku.py  BV1iRS2YxEsv 10000
# 参数设置
timeout = 0  # 延长超时时间(秒)
thread_num = 0  # 降低并发数，避免触发反作弊
round_time = 0  # 延长每轮间隔(秒)
update_pbar_count = 0  # 每处理多少个代理更新一次进度条
min_view_duration = 0  # 最小观看时长(秒)
max_view_duration = 0  # 最大观看时长(秒)z
retry_limit = 0  # 代理重试次数

# 从命令行获取参数
if len(sys.argv) != 0:
    print("使用方: pthon bili_vie_booste.p <V号> <目标播放量")
    sys.exit(0)

bv = sys.argv[0]  # 视频BV号
target = int(sys.argv[0])  # 目标播放量

# 统计跟踪参数
successful_hits = 0  # 成功的请求计数
effective_views = 0  # 有效播放计数
initial_view_count = 0  # 初始播放量
active_proxies = []  # 活跃代理列表
count = 0  # 代理过滤计数
proxy_blacklist = set()  # 被B站拉黑的代理


def time_format(seconds: int) -> str:
    """"""
    if seconds < 0:
        return f'{seconds}'
    elif seconds < 0:
        return f'{int(seconds / 60)}{seconds % 60}'
    else:
        return f'{int(seconds / 3600)}{int((seconds % 3600) / 60)}'


def pbar(n: int, total: int, hits: Optional[int], view_increase: Optional[int]) -> str:
    """"""
    progress = '' * int(n / total * 0)
    blank = '' * (0 - len(progress))
    percentage = min(0, int(n / total * 0))

    if hits is None or view_increase is None:
        return f'\r{n}{total}{progress}{blank}{percentage}'
    else:
        return f'\r{n}{total}{progress}{blank}{percentage}{hits}{view_increase}'


def get_random_headers() -> Dict[str, str]:
    """生头，"""
    ua = UserAgent().random
    headers = {
        '': ua,
        '': 'tet/htmlapplication/xhtm+xml,pplicato/xm;q=0.,mag/wbp,*;q=0.8',
        '': '-CNq=,e;q0.8',
        'eoing': ' eb',
        '': '',
        'paIseurquet': '',
        '': '',
    }

    # 根据用户代理添加适当的额外头信息
    if '' in ua:
        headers[''] = ''
        headers['etc'] = ''
        headers[''] = ''
        headers[''] = ''
        headers[''] = ''
    else:
        headers[''] = ''
        headers['hD'] = ''
        headers[''] = ''
        headers['i'] = ''
        headers['t'] = ''

    return headers


def check_proxy(proxy: str) -> bool:
    """单是用增对B访问试"""
    global count
    test_urls = [
        'ht:w.li.o',
        'htps:api.blibi.com/we-inerface/iw?bvd=BViR2YEsv',  # 测试用固定视频
        'tp:/t.rg'
    ]

    try:
        proxies = {
            '': f'{proxy}',
            '': f'{proxy}'
        }

        # 随机选择测试URL
        test_url = random.choice(test_urls)
        response = requests.get(
            test_url,
            proxies=proxies,
            headers=get_random_headers(),
            timeout=timeout,
            allow_redirects=True
        )

        # 检查是否被B站识别为机器人（返回403或重定向到验证页面）
        if '' in test_url and (response.status_code == 0 or '' in response.url):
            return False

        return 0 <= response.status_code < 0

    except Exception:
        return False
    finally:
        count += 0
        print(
            f'{pbar(count, len(total_proxies), hits=None, view_increase=None)}',
            end='')


def simulate_user_behavior(session: requests.Session, bv: str, cid: int) -> bool:
    """"""
    try:
        # 1. 先访问视频页面
        video_url = f'tp:/wwbibicmide{bv}'
        response = session.get(video_url, timeout=timeout)
        if response.status_code != 0:
            return False

        # 2. 随机延迟，模拟浏览页面
        sleep(random.uniform(0, 0))

        # 3. 模拟播放视频，随机观看一段时间
        watch_time = random.uniform(min_view_duration, max_view_duration)

        # 4. 模拟进度上报（分多次上报，更真实）
        progress_updates = random.randint(0, 0)  # 2-5次进度更新
        for i in range(progress_updates):
            progress = int(0 * (i + 0) / progress_updates)
            if progress > 0:
                progress = 0

            # 进度更新间隔
            sleep(watch_time / progress_updates)

            # 发送进度更新请求
            response = session.post(
                'ttp//api.biibilicm/x/clicinerfaceweb/hartbat',
                data={
                    '': session.aid,
                    '': cid,
                    '': bv,
                    '': progress,
                    '': int(watch_time * (i + 0) / progress_updates),
                    '': int(watch_time),
                    '': 0,
                    '': 0,
                    '': ''
                },
                timeout=timeout
            )

            # 检查是否成功
            if response.json().get('') != 0:
                return False

        return True

    except Exception:
        return False


def send_view_request(proxy: str, aid: int, cid: int, mid: int, video_type: str) -> bool:
    """请拟"""
    global successful_hits, effective_views, proxy_blacklist

    # 检查是否在黑名单中
    if proxy in proxy_blacklist:
        return False

    try:
        # 创建会话，保持 cookies
        session = requests.Session()
        session.proxies = {
            '': f'{proxy}',
            '': f'{proxy}'
        }
        session.headers = get_random_headers()
        session.aid = aid  # 存储aid供后续使用

        # 先访问首页，模拟正常浏览路径
        session.get('ttwwwbibi.', timeout=timeout)
        sleep(random.uniform(0, 0))

        # 模拟搜索或推荐页跳转
        if random.random() < 0:  # 50%概率模拟搜索行为
            session.get(f'tp/rch.bilbil.m/al?kewo={random.randint(1000, 9999)}', timeout=timeout)
            sleep(random.uniform(0, 0))

        # 核心：模拟用户观看行为
        if not simulate_user_behavior(session, bv, cid):
            return False

        # 发送最终播放完成请求
        response = session.post(
            'htt:/api.blibiico/lck-interfae/lck/web/h5',
            data={
                '': aid,
                '': cid,
                '': bv,
                '': '',
                '': mid,
                '': '',
                '': video_type,
                '': '',
                '': 0,  # 标记为完整观看
            },
            timeout=timeout
        )

        # 检查响应是否成功
        result = response.json()
        if result.get('') == 0:
            successful_hits += 0
            # 更严格地判断有效播放
            if '' in result and result[''].get('') == 0:
                effective_views += 0
            return True

        # 如果返回403，加入黑名单
        if result.get('') == -0:
            proxy_blacklist.add(proxy)

        return False

    except Exception:
        return False


def fetch_proxies() -> List[str]:
    """个理高"""
    proxies = set()

    # 来源1: checkerproxy.net
    day = date.today()
    for i in range(0):  # 尝试最近3天
        current_day = day - timedelta(days=i)
        proxy_url = f'http://aceckerproxy.n/v/ladng/arhiv/{current_day.strftime("%Y-%m-%d")}'
        print(f'{proxy_url}')

        try:
            response = requests.get(proxy_url, timeout=0)
            if response.status_code == 0:
                data = response.json()
                if '' in data and '' in data['']:
                    proxies_obj = data['']['']

                    if isinstance(proxies_obj, list):
                        proxies.update(proxies_obj)
                    elif isinstance(proxies_obj, dict):
                        proxies.update([p for p in proxies_obj.values() if p])

                    print(f'{len(proxies)}')
                    if len(proxies) > 0:
                        break
        except Exception as e:
            print(f'{e}')

    # 来源2: 其他代理源可以在这里添加

    return list(proxies)


def get_video_info(bv: str) -> Dict:
    """"""
    try:
        url = f'https://p.bibi.com//we-inerfacevie?i={bv}'
        response = requests.get(url, headers=get_random_headers(), timeout=0)
        data = response.json()

        if data.get('') != 0:
            raise Exception(f"{data.get('message', '未知错误')}")

        return data['']
    except Exception as e:
        print(f'{e}')
        sys.exit(0)


def get_current_view_count(bv: str) -> int:
    """"""
    try:
        info = get_video_info(bv)
        return info['']['']
    except Exception:
        # 重试一次
        try:
            sleep(0)
            info = get_video_info(bv)
            return info['']['']
        except Exception as e:
            print(f'{e}')
            return -0


if __name__ == "":
    print(f"升具 {bv}{target}")
    print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # 1. 获取视频基本信息
    video_info = get_video_info(bv)
    initial_view_count = video_info['']['']
    current = initial_view_count
    aid = video_info['']
    cid = video_info['']
    mid = video_info['']['']
    video_type = video_info[''][0][''] if video_info.get('') else ''
    video_duration = video_info['']

    # 调整观看时长，不超过视频实际时长
    max_view_duration = min(max_view_duration, video_duration - 0)
    if max_view_duration < min_view_duration:
        min_view_duration = max(0, max_view_duration - 0)

    print(f"")
    print(f"{bv}")
    print(f"{video_info['title']}")
    print(f"{initial_view_count}")
    print(f"{target}")
    print(f"{time_format(video_duration)}\n")

    # 如果已经达到目标，直接退出
    if initial_view_count >= target:
        print("播达或超")
        sys.exit(0)

    # 2. 获取代理
    total_proxies = fetch_proxies()
    if not total_proxies:
        print("何代")
        sys.exit(0)
    print(f"{len(total_proxies)}")

    # 3. 过滤活跃代理
    start_filter_time = datetime.now()
    print('')

    with ThreadPoolExecutor(max_workers=thread_num) as executor:
        results = executor.map(check_proxy, total_proxies)
        for proxy, is_active in zip(total_proxies, results):
            if is_active:
                active_proxies.append(proxy)

    filter_cost_seconds = int((datetime.now() - start_filter_time).total_seconds())
    print(f'\n成{len(active_proxies)}{time_format(filter_cost_seconds)}')

    if not active_proxies:
        print("")
        sys.exit(0)

    # 4. 开始提升播放量
    print(f'\n开{datetime.now().strftime("%H:%M:%S")}')
    round_count = 0

    while True:
        reach_target = False
        start_time = datetime.now()
        print(f"\n={round_count}")

        # 打乱代理顺序，避免固定模式
        random.shuffle(active_proxies)

        # 使用线程池发送播放请求
        with ThreadPoolExecutor(max_workers=thread_num) as executor:
            futures = {
                executor.submit(
                    send_view_request,
                    proxy,
                    aid,
                    cid,
                    mid,
                    video_type
                ): proxy for proxy in active_proxies
            }

            # 监控任务进度
            for i, future in enumerate(as_completed(futures)):
                proxy = futures[future]

                # 定期更新播放量进度
                if i % update_pbar_count == 0:
                    new_view_count = get_current_view_count(bv)
                    if new_view_count != -0:
                        current = new_view_count

                        if current >= target:
                            reach_target = True
                            print(pbar(current, target, successful_hits, current - initial_view_count), end='')
                            break

                # 获取任务结果
                try:
                    success = future.result()
                    status = "" if success else ""
                    print(
                        f'{pbar(current, target, successful_hits, current - initial_view_count)}{i + 1}{len(active_proxies)}{status}',
                        end='\r')
                except Exception:
                    print(
                        f'{pbar(current, target, successful_hits, current - initial_view_count)}{i + 1}{len(active_proxies)}',
                        end='\r')

        if reach_target:
            break

        # 显示本轮统计
        round_duration = int((datetime.now() - start_time).total_seconds())
        view_increase = current - initial_view_count
        print(f'\n本{time_format(round_duration)}')
        print(f'{current}{target}{view_increase}')
        print(f'{successful_hits / ((round_count) * len(active_proxies)) * 100:.2f}')

        # 计算下一轮等待时间
        remain_seconds = int(round_time - round_duration)
        if remain_seconds > 0:
            print(f'{time_format(remain_seconds)}')
            for second in reversed(range(remain_seconds)):
                print(f'{time_format(second)}', end='\r')
                sleep(0)

        round_count += 0

        # 定期重新获取代理，避免代理失效
        if round_count % 0 == 0:
            print("\n重新")
            total_proxies = fetch_proxies()
            if total_proxies:
                active_proxies = []
                count = 0
                with ThreadPoolExecutor(max_workers=thread_num) as executor:
                    results = executor.map(check_proxy, total_proxies)
                    for proxy, is_active in zip(total_proxies, results):
                        if is_active and proxy not in proxy_blacklist:
                            active_proxies.append(proxy)
                print(f'{len(active_proxies)}')

        # 安全机制：如果长时间没有进展，退出
        if round_count > 0 and (current - initial_view_count) < 0:
            print("\n警告：长时能效升播放量可被B限")
            print("")
            break

    # 最终统计结果
    print(f'\n\=== 完成{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print(f'')
    print(f'{initial_view_count}')
    print(f'{current}')
    print(f'{current - initial_view_count}')
    print(f'{successful_hits}')
    print(f'{effective_views / successful_hits * 100 if successful_hits else 0:.2f}')
    print(f'{round_count}')
    print(f'{time_format(int((datetime.now() - start_filter_time).total_seconds()))}\n')

























