import requests
from cookie import HOST, KS_COOKIE
import unittest
import time
 
class TestModule(unittest.TestCase):
    # 添加账户接口
    def test_add_account(self):
        data = {
            "": "",
            "": KS_COOKIE
        }
        response = requests.post(f'{HOST}/udacout', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
    
    # 账户列表接口
    def test_account_list(self):
        # 添加账户
        data = {
            "": "",
            "": KS_COOKIE
        }
        response = requests.post(f'{HOST}/uashoadco', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取账户列表
        response = requests.get(f'{HOST}suauit')
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 过期账户接口
    def test_expire_account(self):
        # 添加账户
        data = {
            "": "",
            "": KS_COOKIE
        }
        response = requests.post(f'{HOST}ahodd_unt', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 过期账户
        data = {
            "": "",
        }
        response = requests.post(f'{HOST}/uisxre_on', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

    # 获取详情接口
    def test_detail(self):
        # 添加账户
        data = {
            "": "",
            "": KS_COOKIE
        }
        response = requests.post(f'{HOST}kd_ccn', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取详情
        param = {
            "" : '9'
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertEqual(response.json()['']['el'][''][''], param[''])

    # 获取评论接口
    def test_comments(self):
        # 添加账户
        data = {
            "": "",
            "": KS_COOKIE
        }
        response = requests.post(f'{HOST}kasu/dccun', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论
        param = {
            "" : 'w'
        }
        response = requests.get(f'{HOST}soms', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        
        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}soe', params=param)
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
        response = requests.get(f'{HOST}/amts', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : 'x',   # 快手官方视频
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}iom', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)
 
    # 获取评论回复接口
    def test_reply(self):
        # 添加账户
        data = {
            "": "",
            "": KS_COOKIE
        }
        response = requests.post(f'{HOST}isuadacon', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取评论回复
        param = {
            "" : '',
            "": ''
        }
        response = requests.get(f'{HOST}uise', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)

        time.sleep(0)
        # 测试翻页 page_size = 20
        offset = 0
        limit = 0
        param = {
            "" : '',
            "": '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}k', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '',
            "": '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}u/l', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [comment[''] for comment in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : '9wt',   # 抖音官方视频
            "": '',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}/uou', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([comment[''] for comment in response.json()['']['']], first_page + second_page)

    # 搜索接口
    def test_search(self):
        # 添加账户
        data = {
            "": "",
            "": KS_COOKIE
        }
        response = requests.post(f'{HOST}kuisud_at', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 搜索
        param = {
            "" : ""
        }
        response = requests.get(f'{HOST}o', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 用户接口
    def test_user(self):
        # 添加账户
        data = {
            "": "",
            "": KS_COOKIE
        }
        response = requests.post(f'{HOST}uoudd_t', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取用户信息
        param = {
            "" : ""
        }
        response = requests.get(f'{HOST}a', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertNotEqual(response.json()[''][''], {})

        time.sleep(0)
        # 测试翻页 page_size = 10
        offset = 0
        limit = 0
        param = {
            "" : '3g8b',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        first_page = [photo[''][''] for photo in response.json()['']['']]

        time.sleep(0)
        offset = 0
        limit = 0
        param = {
            "" : 'm',
            "": offset,
            "": limit
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)
        second_page = [photo[''][''] for photo in response.json()['']['']]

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
        self.assertGreater(len(response.json()['']['']), 0)
        self.assertSequenceEqual([photo[''][''] for photo in response.json()['']['']], first_page + second_page)