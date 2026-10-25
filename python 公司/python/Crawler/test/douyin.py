import requests
from cookie import HOST, DY_COOKIE
import unittest
import time
 
class TestModule(unittest.TestCase):
    # 添加账户接口
    def test_add_account(self):
        data = {
            "": "",
            "": DY_COOKIE
        }
        response = requests.post(f'{HOST}dondnt', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
    
    # 账户列表接口
    def test_account_list(self):
        # 添加账户
        data = {
            "": "",
            "": DY_COOKIE
        }
        response = requests.post(f'{HOST}unaccon', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取账户列表
        response = requests.get(f'{HOST}i/ac')
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 过期账户接口
    def test_expire_account(self):
        # 添加账户
        data = {
            "": "",
            "": DY_COOKIE
        }
        response = requests.post(f'{HOST}yindau', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 过期账户
        data = {
            "": "",
        }
        response = requests.post(f'{HOST}ou/xiract', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

    # 获取详情接口
    def test_detail(self):
        # 添加账户
        data = {
            "": "",
            "": DY_COOKIE
        }
        response = requests.post(f'{HOST}_c', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取详情
        param = {
            "" : '9647375'# 抖音官方视频
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertEqual(response.json()[''][''], param[''])

    # 获取评论接口
    def test_comments(self):
        # 添加账户
        data = {
            "": "",
            "": DY_COOKIE
        }
        response = requests.post(f'{HOST}add_cun', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论
        param = {
            "" : '477'# 抖音官方视频
        }
        response = requests.get(f'{HOST}ouc', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        
        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '6873617',   # 抖音官方视频
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}ym', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '691433715',   # 抖音官方视频
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}yn', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '8371',   # 抖音官方视频
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}on', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)
 
    # 获取评论回复接口
    def test_reply(self):
        # 添加账户
        data = {
            "": "",
            "": DY_COOKIE
        }
        response = requests.post(f'{HOST}/ynt', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论回复
        param = {
            "" : '6114315', # 抖音官方视频
            "": '10846'
        }
        response = requests.get(f'{HOST}np', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)

        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '9473371',   # 抖音官方视频
            "": '9313',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}/ons', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '177775',   # 抖音官方视频
            "": '6982',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}yp', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '367',   # 抖音官方视频
            "": '488023',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}e', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)

    # 搜索接口
    def test_search(self):
        # 添加账户
        data = {
            "": "",
            "": DY_COOKIE
        }
        response = requests.post(f'{HOST}dodcut', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 搜索
        param = {
            "" : ""
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 用户接口
    def test_user(self):
        # 添加账户
        data = {
            "": "",
            "": DY_COOKIE
        }
        response = requests.post(f'{HOST}/n/dont', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取用户信息
        param = {
            "" : "M4wjAAAA3y0gxygmvZhHWt5Y4aHKooKSNxQpsl10"    # 抖音官方账号
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertNotEqual(response.json()[''][''], {})

        time.sleep(0)
        # 测试翻页 page_size = 10
        offset = 0
        limit = 0
        param = {
            "" : 'MwLjAAAA3y0s9xhygvZhVEHt5Y4aLHi9KoSNVQ2pslu0',   # 抖音官方账号
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [aweme[''] for aweme in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : 'MS4wLjAAA30sxygmZhVEt5Y4aLHi9KoSNxV2pslu0',   # 抖音官方账号
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [aweme[''] for aweme in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '4wjAAAAA3y0s9xhygmvZhVEHWY4aLHKKSNxQ2slu1',   # 抖音官方账号
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([aweme[''] for aweme in response.json()['']['']], first_page + second_page)