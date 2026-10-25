import requests

headers = {
    'Host': 'api.trae.com.cn',
    'accept': '*/*',
    # 'accept-encoding': 'gzip, deflate, br, zstd',
    'accept-language': 'zh-CN',
    'app-version': '3.3.88',
    'content-type': 'application/json',
    'origin': 'vscode-file://vscode-app',
    'package-type': 'stable_cn',
    'sec-ch-ua': '"Not_A Brand";v="99", "Chromium";v="142"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'cross-site',
    'smbyttnet': '1',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) TraeCN/1.107.1 Chrome/142.0.7444.235 Electron/39.2.7 Safari/537.36',
    'x-icube-token': 'eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJkYXRhIjp7ImlkIjoiMzkxMTQxMDk4NjI2MjY4MSIsInNvdXJjZSI6InJlZnJlc2hfdG9rZW4iLCJzb3VyY2VfaWQiOiJuMVdlanl0WlVqck1aRWJsZ294OGY2eTVZZVlQRU0tUTZvOWdyWlVXbTV3PS4xOGNkMjZmMjE4Y2Y4NGFkIiwidGVuYW50X2lkIjoiN28yZDg5NHA3ZHIwbzQiLCJ0eXBlIjoidXNlciJ9LCJleHAiOjE3ODgzMzcwNDgsImlhdCI6MTc4NzEyNzQ0OH0.qCoEXgN9XEVVBkROS8G2T0IBlNwkUl35-GbCNdFapKX_hnUPLY1QvrfqxBRFQV54rhsMFemcdq80JLrqyTY5iy4U-ZTbgperEXrn0uTmi1ezbnc8fnvh1a2EU_MI8WXFsejQne8xNixqRo5GTsXLhH36pXfK7WRel1XVY7LQgFLeMZVDt2lnSw9s0ilxuKbt7TxN2IQ5yfyYDa7HLK9yh1KQrzS-16XvhLqnxGH5bvUq9EiZB2YOEvEOHTLdTop6-Y20ZbBHqkDSiam-C9EnAl3TPI8IVqdH3h9qYpooXYjYxrLERoHQxg1shkhHUtCIB2o7W1_EjW_TqmQBm9dfVf3ZUIfry4JjXJ44jS8G2mYPY5oj9WwI0F6Sqqqt8EJ2zaKdMMhWBbyUAX4o4aZ9UPklLlpsQWv0gwlx3Y6b4ALmI6EqGaovG_bkx8pvBYfErSCTWp_pP0tVmHSlERCTHpISsL__4MlgYZCRsZimHVZv9jejdnNN4E2GCQWt2dJCob4Z4NM4DCrznqiSUWhSOyGhUSc5azybh0_kNPg934cKHrJsAKb8zDm2lrtA9002hJcsMoOSNwkT9D1qy-QoQD8rAnGNZgAbRUXoxspeZ2x1X_0LWy-uvftLcWsHhO5jVcme_-ikXVI2YFeEuhcyDlw7aHwttrmLthT19xEqnhw',
    'x-lgw-req-sdk-type': '3',
    'x-lscbd-aid': '787976',
    'x-lscbd-platform': 'windows',
    'x-request-id': 'd16756a7-6e3f-4e10-b7a9-6cc17761cbf8',
    'x-tt-trace-id': '00-23d57acc0db856702401f8ae4a91ffff-23d57acc0db85670-01',
}

response = requests.post('https://api.trae.com.cn/icube/api/v2/asr/get/a', headers=headers)
print(response.json())
print(response)

