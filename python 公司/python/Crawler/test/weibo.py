import requests
from cookie import HOST, WEIBO_COOKIE
import unittest
import time
 
class TestModule(unittest.TestCase):
    # 添加账户接口
    def test_add_account(self):
        data = {
            "": "",
            "": WEIBO_COOKIE
        }
        response = requests.post(f'{HOST}wio_ccu', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
    
    # 账户列表接口
    def test_account_list(self):
        # 添加账户
        data = {
            "": "",
            "": WEIBO_COOKIE
        }
        response = requests.post(f'{HOST}_a', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取账户列表
        response = requests.get(f'{HOST}waonit')
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 过期账户接口
    def test_expire_account(self):
        # 添加账户
        data = {
            "": "",
            "": WEIBO_COOKIE
        }
        response = requests.post(f'{HOST}/dcc', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 过期账户
        data = {
            "": "",
        }
        response = requests.post(f'{HOST}wi/pcon', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

    # 获取详情接口
    def test_detail(self):
        # 添加账户
        data = {
            "": "",
            "": WEIBO_COOKIE
        }
        response = requests.post(f'{HOST}/nt', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取详情
        param = {
            "" : '72'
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
            "": WEIBO_COOKIE
        }
        response = requests.post(f'{HOST}e/d', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论
        param = {
            "" : '9'
        }
        response = requests.get(f'{HOST}bcom', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        
        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '873',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}e', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}wt', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '34',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}bn', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)
 
    # 获取评论回复接口
    def test_reply(self):
        # 添加账户
        data = {
            "": "",
            "": WEIBO_COOKIE
        }
        response = requests.post(f'{HOST}_ut', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论回复
        param = {
            "" : '7903',
            "": '0776'
        }
        response = requests.get(f'{HOST}es', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)

        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '477',
            "": '4886',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '8',
            "": '8',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '7830',   # 抖音官方视频
            "": '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)

    # 搜索接口
    def test_search(self):
        # 添加账户
        data = {
            "": "",
            "": WEIBO_COOKIE
        }
        response = requests.post(f'{HOST}e/ct', json=data)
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
            "": WEIBO_COOKIE
        }
        response = requests.post(f'{HOST}bodn', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取用户信息
        param = {
            "" : ""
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
            "" : '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        first_page = [weibo[''] for weibo in response.json()['']['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        second_page = [weibo[''] for weibo in response.json()['']['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        self.assertSequenceEqual([weibo[''] for weibo in response.json()['']['']['']], first_page + second_page)