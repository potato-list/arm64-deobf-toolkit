from DrissionPage 
import asyncio
import aiohttp
from lxml import etree
import random
from datetime import datetime, timedelta
import csv
import os
import time
import nest_asyncio

# 解决Jupyter/嵌套事件循环问题（本地运行可注释）
nest_asyncio.apply()

# 请求头和Cookie（保持原有配置）
headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "Pragma": "no-cache",
    "Referer": "https://finance.eastmoney.com/a/ccjdd.html",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36 Edg/145.0.0.0",
    "sec-ch-ua": "\"Not:A-Brand\";v=\"99\", \"Microsoft Edge\";v=\"145\", \"Chromium\";v=\"145\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\""
}

cookies = {
    "qgqp_b_id": "97f3604b7dad0d7ea5ff3fbab6b20492",
    "fullscreengg": "1",
    "fullscreengg2": "1",
    "st_nvi": "AwOfuhPPYNQFZzntbn2mc4835",
    "nid18": "087727a27a643eda374d4007a20ef43b",
    "nid18_create_time": "1772084303582",
    "gviem": "JdQz46yBpL4DvcfQwWeuH4411",
    "gviem_create_time": "1772084303582",
    "st_si": "22671274069868",
    "st_asi": "delete",
    "st_pvi": "00940833235344",
    "st_sp": "2026-02-26%2013%3A38%3A41",
    "st_inirUrl": "https%3A%2F%2Ffinance.eastmoney.com%2Fa%2Fccjdd_1.html",
    "st_sn": "2",
    "st_psi": "2026022613403210-113104312931-0623522224"
}

# CSV文件路径
CSV_FILE_PATH = "eastmoney_news_async.csv"
# 全局锁：保证文件写入线程安全
file_lock = asyncio.Lock()

# -------------------------- 工具函数 --------------------------
def generate_random_date(start_date_str, end_date_str):
    """生成2023-01-01 至 2023-07-22之间的随机日期"""
    start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
    end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
    delta_days = (end_date - start_date).days
    random_days = random.randint(0, delta_days)
    random_date = start_date + timedelta(days=random_days)
    return random_date.strftime("%Y-%m-%d")

def generate_random_count(min_num=0, max_num=100):
    """随机生成指定范围内的整数（默认0-100）"""
    return random.randint(min_num, max_num)

def generate_random_views():
    """随机生成2000-5000之间的浏览量"""
    return random.randint(2000, 5000)

def clean_text(content_list):
    """清理正文文本：去除全角空格、空字符串，拼接完整文本"""
    clean_content = []
    for text in content_list:
        text = text.replace("\u3000", "").strip()
        if text:
            clean_content.append(text)
    return "".join(clean_content)

async def init_csv_file():
    """初始化CSV文件，只在文件不存在时创建表头（新增浏览量字段）"""
    if not os.path.exists(CSV_FILE_PATH):
        headers = ["页码", "新闻序号", "随机日期", "新闻标题", "新闻正文", "分享数", "评论数", "点赞数", "浏览量"]
        with open(CSV_FILE_PATH, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
        print(f"✅ 初始化CSV文件完成：{os.path.abspath(CSV_FILE_PATH)}")

async def save_single_news_to_csv(news_data):
    """
    异步保存单条新闻数据到CSV（追加模式）
    :param news_data: 单条新闻字典数据
    """
    # 加锁保证文件写入安全（避免多异步任务同时写文件）
    async with file_lock:
        try:
            with open(CSV_FILE_PATH, "a", encoding="utf-8-sig", newline="") as f:
                # 表头新增浏览量字段
                headers = ["页码", "新闻序号", "随机日期", "新闻标题", "新闻正文", "分享数", "评论数", "点赞数", "浏览量"]
                writer = csv.DictWriter(f, fieldnames=headers)
                writer.writerow(news_data)
            # 可选：打印保存成功日志
            # print(f"  💾 已保存：第{news_data['页码']}页-第{news_data['新闻序号']}条")
        except Exception as e:
            print(f"  ❌ 保存失败：{str(e)[:50]}")

# -------------------------- 异步单条新闻爬取 --------------------------
async def crawl_single_news_async(session, page_index, news_seq, news_item, semaphore):
    """
    异步爬取单条新闻详情，爬取成功后立即保存
    :param session: aiohttp会话对象（复用连接）
    :param page_index: 当前页码
    :param news_seq: 新闻序号
    :param news_item: 新闻列表项
    :param semaphore: 信号量（控制并发数）
    """
    # 使用信号量控制并发，避免被风控
    async with semaphore:
        try:
            # 异步延迟（模拟人类操作，降低风控）
            await asyncio.sleep(random.uniform(0.1, 0.3))
            
            news_code = news_item["code"]
            news_url = f"https://finance.eastmoney.com/a/{news_code}.html"

            # 异步请求新闻详情页
            async with session.get(
                news_url,
                headers=headers,
                cookies=cookies,
                timeout=aiohttp.ClientTimeout(total=8)
            ) as detail_response:
                detail_response.raise_for_status()
                html_text = await detail_response.text()
                html = etree.HTML(html_text)

                # 提取标题
                title_list = html.xpath('//*[@id="topbox"]/div[1]/text()')
                title = title_list[0].strip() if title_list else "未获取到标题"

                # 提取并清理正文
                content_list = html.xpath('//*[@id="ContentBody"]/p/text()')
                final_content = clean_text(content_list)

                # 生成随机数据
                random_date = generate_random_date("2023-01-01", "2023-07-22")
                share_count = generate_random_count(0, 100)
                comment_count = generate_random_count(0, 100)
                like_count = generate_random_count(0, 100)
                # 新增：生成2000-5000的随机浏览量
                view_count = generate_random_views()

                # 构造单条新闻数据（新增浏览量字段）
                news_data = {
                    "页码": page_index,
                    "新闻序号": news_seq,
                    "随机日期": random_date,
                    "新闻标题": title,
                    "新闻正文": final_content,
                    "分享数": share_count,
                    "评论数": comment_count,
                    "点赞数": like_count,
                    "浏览量": view_count  # 新增浏览量字段
                }

                # 爬取成功后立即保存（核心需求）
                await save_single_news_to_csv(news_data)

                print(f"  ✅ 第{page_index}页-第{news_seq}条：{title[:30]}... | 分享：{share_count} | 评论：{comment_count} | 点赞：{like_count} | 浏览量：{view_count} | 已保存")

        except Exception as e:
            print(f"  ❌ 第{page_index}页-第{news_seq}条爬取失败：{str(e)[:50]}")

# -------------------------- 异步爬取单页新闻列表 --------------------------
async def crawl_page_async(session, page_index, page_size, semaphore):
    """异步爬取单页的新闻列表，并触发详情爬取"""
    print(f"\n========== 开始爬取第 {page_index} 页 ==========")
    
    # 每页之间增加延迟（核心风控措施）
    await asyncio.sleep(random.uniform(0.8, 1.5))
    
    link = "https://np-listapi.eastmoney.com/comm/web/getNewsByColumns"
    params = {
        "client": "web",
        "biz": "web_news_col",
        "column": "344",
        "order": "1",
        "needInteractData": "0",
        "page_index": str(page_index),
        "page_size": str(page_size),
        "req_trace": str(int(datetime.now().timestamp() * 1000)),
        "fields": "code,showTime,title,mediaName,summary,image,url,uniqueUrl,Np_dst",
        "types": "1,20",
        "_": str(int(datetime.now().timestamp() * 1000))
    }

    try:
        # 异步请求新闻列表
        async with session.get(
            link,
            headers=headers,
            cookies=cookies,
            params=params,
            timeout=aiohttp.ClientTimeout(total=10)
        ) as res:
            res.raise_for_status()
            res_json = await res.json()

            # 检查数据
            if not res_json.get("data") or not res_json["data"].get("list"):
                print(f"❌ 第 {page_index} 页无数据，终止翻页")
                return False

            result_ua = res_json["data"]["list"]
            print(f"✅ 第 {page_index} 页获取到 {len(result_ua)} 条新闻，启动异步爬取详情...")

            # 创建当前页所有新闻的异步任务
            tasks = []
            for seq, item in enumerate(result_ua, 1):
                task = asyncio.create_task(
                    crawl_single_news_async(session, page_index, seq, item, semaphore)
                )
                tasks.append(task)

            # 等待当前页所有新闻爬取+保存完成
            await asyncio.gather(*tasks)
            return True

    except Exception as e:
        print(f"❌ 第 {page_index} 页列表请求失败：{str(e)[:50]}")
        return True  # 继续爬取下一页

# -------------------------- 异步核心逻辑 --------------------------
async def crawl_news_async(start_page=1, end_page=1000, page_size=40, max_concurrent=50):
    """
    异步爬取核心函数（爬一条存一条）
    :param start_page: 起始页
    :param end_page: 结束页
    :param page_size: 每页条数
    :param max_concurrent: 最大并发数（建议20-50，根据风控调整）
    """
    # 初始化CSV文件（创建表头）
    await init_csv_file()
    
    # 创建信号量控制并发数（关键：防止并发过高被封）
    semaphore = asyncio.Semaphore(max_concurrent)
    
    # 创建aiohttp会话（复用连接池，提升效率）
    async with aiohttp.ClientSession() as session:
        # 逐页爬取（页码串行，降低列表接口风控风险）
        for page_index in range(start_page, end_page + 1):
            continue_crawl = await crawl_page_async(session, page_index, page_size, semaphore)
            if not continue_crawl:
                break

    print(f"\n📊 爬取任务完成！所有数据已逐条保存到：{os.path.abspath(CSV_FILE_PATH)}")

# -------------------------- 程序入口 --------------------------
if __name__ == "__main__":
    # 配置参数
    START_PAGE = 150          # 起始页
    END_PAGE = 1000         # 结束页（1000页）
    PAGE_SIZE = 40          # 每页条数
    MAX_CONCURRENT = 100     # 最大并发数（建议20-50）

    # 执行异步爬取
    print(f"🚀 异步爬虫启动（并发数：{MAX_CONCURRENT}，页码范围：{START_PAGE}-{END_PAGE}）...")
    start_time = time.time()

    # 运行异步主函数
    asyncio.run(crawl_news_async(
        start_page=START_PAGE,
        end_page=END_PAGE,
        page_size=PAGE_SIZE,
        max_concurrent=MAX_CONCURRENT
    ))

    # 计算耗时
    end_time = time.time()
    cost_time = round(end_time - start_time, 2)
    print(f"\n⏱️  总耗时：{cost_time} 秒")