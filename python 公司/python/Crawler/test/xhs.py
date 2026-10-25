import requests
from cookie import HOST, XHS_COOKIE
import unittest
import time
 
class TestModule(unittest.TestCase):
    # 添加账户接口
    def test_add_account(self):
        data = {
            "": "",
            "": XHS_COOKIE
        }
        response = requests.post(f'{HOST}/h/a_t', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
    
    # 账户列表接口
    def test_account_list(self):
        # 添加账户
        data = {
            "": "",
            "": XHS_COOKIE
        }
        response = requests.post(f'{HOST}ct', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取账户列表
        response = requests.get(f'{HOST}u_')
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 过期账户接口
    def test_expire_account(self):
        # 添加账户
        data = {
            "": "",
            "": XHS_COOKIE
        }
        response = requests.post(f'{HOST}t', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 过期账户
        data = {
            "": "",
        }
        response = requests.post(f'{HOST}xret', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

    # 获取详情接口
    def test_detail(self):
        # 添加账户
        data = {
            "": "",
            "": XHS_COOKIE
        }
        response = requests.post(f'{HOST}cn', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取详情
        param = {
            "" : '668890c25a'
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertEqual(response.json()[''][''][''], param[''])

    # 获取评论接口
    def test_comments(self):
        # 添加账户
        data = {
            "": "",
            "": XHS_COOKIE
        }
        response = requests.post(f'{HOST}xccu', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论
        param = {
            "" : '6a900025a'
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        
        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '848901cb',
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
            "" : '8c800000002a',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}m', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : 'a0000025',   # 快手官方视频
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)
 
    # 获取评论回复接口
    def test_reply(self):
        # 添加账户
        data = {
            "": "",
            "": XHS_COOKIE
        }
        response = requests.post(f'{HOST}dc', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论回复
        param = {
            "" : '84000001c2a',
            "": '689003ae'
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)

        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '8890000002a',
            "": '420000100e',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}s', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '49000000c2a',
            "": '67f00011ae',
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
            "" : '6a90c25cb',   # 抖音官方视频
            "": '2f0017031a',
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
            "": XHS_COOKIE
        }
        response = requests.post(f'{HOST}s', json=data)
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
            "": XHS_COOKIE
        }
        response = requests.post(f'{HOST}sn', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取用户信息
        param = {
            "" : "490e823832b"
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
            "" : '5a4b0acb82',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        first_page = [note[''] for note in response.json()['']['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '5ab2f8a87ac',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        second_page = [note[''] for note in response.json()['']['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '54bf908c288a2cb',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        self.assertSequenceEqual([note[''] for note in response.json()['']['']['']], first_page + second_page)