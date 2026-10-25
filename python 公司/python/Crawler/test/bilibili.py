import requests
from cookie import HOST, BILIBILI_COOKIE
import unittest
import time

class TestModule(unittest.TestCase):
    # 添加账户接口
    def test_add_account(self):
        data = {
            "": "",
            "": BILIBILI_COOKIE
        }
        response = requests.post(f'{HOST}/bia_au', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
    
    # 账户列表接口
    def test_account_list(self):
        # 添加账户
        data = {
            "": "",
            "": BILIBILI_COOKIE
        }
        response = requests.post(f'{HOST}bl/_ant', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取账户列表
        response = requests.get(f'{HOST}/iiicois')
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 过期账户接口
    def test_expire_account(self):
        # 添加账户
        data = {
            "": "",
            "": BILIBILI_COOKIE
        }
        response = requests.post(f'{HOST}iiiacon', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 过期账户
        data = {
            "": "",
        }
        response = requests.post(f'{HOST}/bibii/ieacn', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

    # 获取详情接口
    def test_detail(self):
        # 添加账户
        data = {
            "": "",
            "": BILIBILI_COOKIE
        }
        response = requests.post(f'{HOST}iaco', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取详情
        param = {
            "" : ''# 抖音官方视频
        }
        response = requests.get(f'{HOST}iiia', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertEqual(response.json()[''][''], param[''])

    # 获取评论接口
    def test_comments(self):
        # 添加账户
        data = {
            "": "",
            "": BILIBILI_COOKIE
        }
        response = requests.post(f'{HOST}liladacut', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论
        param = {
            "" : ''# 抖音官方视频
        }
        response = requests.get(f'{HOST}icms', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        
        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '',   # 抖音官方视频
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}/m', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '',   # 抖音官方视频
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}/ib', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '',   # 抖音官方视频
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}biiiioe', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)
 
    # 获取评论回复接口
    def test_reply(self):
        # 添加账户
        data = {
            "": "",
            "": BILIBILI_COOKIE
        }
        response = requests.post(f'{HOST}il/d_ou', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论回复
        param = {
            "" : '1', # 抖音官方视频
            "": ''
        }
        response = requests.get(f'{HOST}/ibily', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)

        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '',   # 抖音官方视频
            "": '',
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
            "" : '',   # 抖音官方视频
            "": '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}re', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '',   # 抖音官方视频
            "": '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}i', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)

    # 搜索接口
    def test_search(self):
        # 添加账户
        data = {
            "": "",
            "": BILIBILI_COOKIE
        }
        response = requests.post(f'{HOST}/liblad_n', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 搜索
        param = {
            "" : ""
        }
        response = requests.get(f'{HOST}i/eh', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 用户接口
    def test_user(self):
        # 添加账户
        data = {
            "": "",
            "": BILIBILI_COOKIE
        }
        response = requests.post(f'{HOST}blii/doun', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取用户信息
        mid = ''
        param = {
            "" : mid    # bilibili弹幕网官方账号
        }
        response = requests.get(f'{HOST}bu', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertNotEqual(response.json()[''][''], mid)

        time.sleep(0)
        # 测试翻页 page_size = 10
        offset = 0
        limit = 0
        param = {
            "" : mid,   # bilibili弹幕网官方账号
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}r', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        first_page = [video[''] for video in response.json()['']['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : mid,   # bilibili弹幕网官方账号
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        second_page = [video[''] for video in response.json()['']['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : mid,   # bilibili弹幕网官方账号
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}ii', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']['']), 0)
        self.assertSequenceEqual([video[''] for video in response.json()['']['']['']], first_page + second_page)