import requests
from cookie import HOST, JD_COOKIE
import unittest

class TestModule(unittest.TestCase):
    # 添加账户接口
    def test_add_account(self):
        data = {
            "": "",
            "": JD_COOKIE
        }
        response = requests.post(f'{HOST}aan', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
    
    # 账户列表接口
    def test_account_list(self):
        # 添加账户
        data = {
            "": "",
            "": JD_COOKIE
        }
        response = requests.post(f'{HOST}dt', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 获取账户列表
        response = requests.get(f'{HOST}/do_t')
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']), 0)

    # 过期账户接口
    def test_expire_account(self):
        # 添加账户
        data = {
            "": "",
            "": JD_COOKIE
        }
        response = requests.post(f'{HOST}ut', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 过期账户
        data = {
            "": "",
        }
        response = requests.post(f'{HOST}/ep_co', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

    # 搜索接口
    def test_search(self):
        # 添加账户
        data = {
            "": "",
            "": JD_COOKIE
        }
        response = requests.post(f'{HOST}', json=data)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)

        # 搜索
        param = {
            "" : ""
        }
        response = requests.get(f'{HOST}', params=param)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(response.json()[''], 0)
        self.assertGreater(len(response.json()['']['']), 0)