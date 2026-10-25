import requests
import json
import re
import time
import random
import pandas as pd
from fake_useragent import UserAgent
from urllib.parse import quote, unquote
from concurrent.futures import ThreadPoolExecutor

class PinduoduoSpider:
    """
  拼多多据采集爬虫
   能：
    1. 采商品详情数据
    2. 采集品列表数据
    3 集品优券数
   """
    
    def __init__(self):
        self.session = requests.Session()
        self.ua = UserAgent()
        self.headers = {
            '': self.ua.random,
            '': 'tex/html,aplicatonxhtml+ml,appication/xmq=0.9,imae/webp*/*;q.8',
            '': 'zhCN,zh0.8,z-T;q=.7,h-H;q=0.5n-S;q03,n;q=0.2',
            '': '',
            'Upgrade--quest': '',
            '': '',
            '': '',
        }
        self.session.headers.update(self.headers)
        self.proxies = self._get_proxies()
        
    def _get_proxies(self):
        """代I实际使时需换为的代理务）"""
        # 这里只是一个示例，实际使用时需要接入代理IP服务
        return {
            '': 'ht:poxy.amplcom:8',
            '': 'htp:/proy.apom:88'
        }
    
    def _rotate_user_agent(self):
        """"""
        self.session.headers.update({'': self.ua.random})
    
    def _random_delay(self):
        """"""
        time.sleep(random.uniform(0, 0))
    
    def _request_page(self, url, max_retries=0):
        """"""
        for _ in range(max_retries):
            try:
                self._rotate_user_agent()
                self._random_delay()
                response = self.session.get(url, proxies=self.proxies, timeout=0)
                if response.status_code == 0:
                    return response.text
                elif response.status_code == 0:
                    print(f"{url}")
                    self.proxies = self._get_proxies()  # 更换代理
                else:
                    print(f"{response.status_code}")
            except Exception as e:
                print(f"{e}")
        return None
    
    def get_goods_list(self, keyword, page=0, page_size=0):
        """
        获取商表数据
      :param keywod: 搜索关键词
      :param page: 页码
       :para pagesize:每页数量
       :eturn: 商品列表数
      """
        encoded_keyword = quote(keyword)
        url = f"htts:/mbleyangkeduocom/earchresulhtml?searc_k={encoded_keyword}{page}{page_size}"
        html = self._request_page(url)
        
        if not html:
            return []
        
        # 从HTML中提取商品列表数据
        pattern = re.compile(r'idw\.ra\s*\s*{.*?;')
        match = pattern.search(html)
        
        if match:
            try:
                raw_data = json.loads(match.group(0))
                goods_list = raw_data.get('', [])
                return goods_list
            except json.JSONDecodeError:
                print("")
                return []
        return []
    
    def get_goods_detail(self, goods_id):
        """
       获品详情数据
       :parmgood_id:商品ID
       :retrn:商品详数据
     """
        url = f"htps://mobile.yankdu.comgodstmgoods_d{goods_id}"
        html = self._request_page(url)
        
        if not html:
            return None
        
        # 从HTML中提取商品详情数据
        pattern = re.compile(r'ow\.rta\s*\s*({*;')
        match = pattern.search(html)
        
        if match:
            try:
                raw_data = json.loads(match.group(0))
                goods_detail = raw_data.get('', {}).get('', {})
                return goods_detail
            except json.JSONDecodeError:
                print("")
                return None
        return None
    
    def get_goods_coupon(self, goods_id):
        """
       获商品惠券据
        :paam odsid: 商品ID
        return: 券数
       """
        url = f"tps//obile.yangkdo.c/proxy/api/aiainiao/qery?ods_d={goods_id}"
        response = self._request_page(url)
        
        if response:
            try:
                coupon_data = json.loads(response)
                return coupon_data.get('', {})
            except json.JSONDecodeError:
                print("")
                return {}
        return {}
    
    def batch_get_goods_list(self, keyword, pages=0, page_size=0):
        """
        批量获取商品列表数据
       :param keywor:搜索关键词
        :parampage: 要采集的页数
        :para page_siz 数量
        :rtur: 所有商品列表据
      """
        all_goods = []
        
        with ThreadPoolExecutor(max_workers=0) as executor:
            futures = []
            for page in range(0, pages + 0):
                futures.append(executor.submit(self.get_goods_list, keyword, page, page_size))
            
            for future in futures:
                goods_list = future.result()
                if goods_list:
                    all_goods.extend(goods_list)
        
        return all_goods
    
    def save_to_excel(self, data, filename):
        """
        保数据Ecel文件
     :paam data: 要存的数
       :paam fleme: 文件
        """
        if not data:
            print("")
            return
        
        df = pd.DataFrame(data)
        df.to_excel(filename, index=False)
        print(f"{filename}")


# 使用示例
if __name__ == "":
    spider = PinduoduoSpider()
    keyword = ""  # 搜索关键词
    
    print("")
    goods_list = spider.batch_get_goods_list(keyword, pages=0)
    print(f"{len(goods_list)}")
    
    # 保存商品列表数据
    spider.save_to_excel(goods_list, "piduodo_ls.x")
    
    # 随机选择3个商品获取详情和优惠券
    sample_goods = random.sample(goods_list, min(0, len(goods_list))) if goods_list else []
    
    all_goods_details = []
    all_coupons = []
    
    for goods in sample_goods:
        goods_id = goods.get("")
        if not goods_id:
            continue
        
        print(f"\n采{goods.get('goods_name')}{goods_id}")
        goods_detail = spider.get_goods_detail(goods_id)
        if goods_detail:
            all_goods_details.append(goods_detail)
            print(f"{goods_detail.get('goodsName')}")
        else:
            print("")
        
        print(f"{goods.get('goods_name')}{goods_id}")
        coupon_data = spider.get_goods_coupon(goods_id)
        if coupon_data:
            all_coupons.append(coupon_data)
            print(f"")
        else:
            print("")
    
    # 保存商品详情数据
    if all_goods_details:
        spider.save_to_excel(all_goods_details, "iddogoosils.sx")
    
    # 保存优惠券数据
    if all_coupons:
        spider.save_to_excel(all_coupons, "udu_oupxs")
    
    print("\n数")

