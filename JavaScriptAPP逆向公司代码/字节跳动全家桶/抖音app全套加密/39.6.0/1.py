import requests
from DrissionPage import ChromiumPage
headers = {
    "accept": "application/json",
    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
    "cache-control": "no-cache",
    "content-type": "application/x-www-form-urlencoded",
    "origin": "https://www.goofish.com",
    "pragma": "no-cache",
    "priority": "u=1, i",
    "referer": "https://www.goofish.com/",
    "sec-ch-ua": "\"Not;A=Brand\";v=\"8\", \"Chromium\";v=\"150\", \"Microsoft Edge\";v=\"150\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36 Edg/150.0.0.0"
}
cookies = {
    "cna": "9+voID4wHXECAXFaMq4fqS1Y",
    "t": "e3628dec798f09feb544f4eb09f1b5f2",
    "tracknick": "%E5%B0%8F%E9%B2%81%E5%B0%8F%E9%B2%8110",
    "isg": "BAQE801LMT8Ag4WhHEcKt-Bq1YL2HSiH7Hj-UR6lrE-SSaQTRiw2Fy36j-GR0WDf",
    "havana_lgc2_77": "eyJoaWQiOjI3Mjk3NTYyMTIsInNnIjoiNTExMDIyZWQyODQ4NjY2MDUyMjNiODY2Yzk5YWQ1YjciLCJzaXRlIjo3NywidG9rZW4iOiIxa2lRX1p4ZDZvdGdEaS1kWEdPZXJrdyJ9",
    "_hvn_lgc_": "77",
    "havana_lgc_exp": "1786019196773",
    "xlly_s": "1",
    "unb": "2729756212",
    "cookie2": "2c74ed3a260455130d1c8985f7ae8aa1",
    "_samesite_flag_": "true",
    "_tb_token_": "e4e03b07beef1",
    "sgcookie": "E100UOU6FDr14VV9z4iEWG7VM85RL9bqnyTdZ6sLs5zAlZJDF%2F0FJLuYlKPKv%2FiQ6VqOVphjIVOJDRkGlBqeQrtqNiTZuvNinP2G7Je2BLKaDH6nQc2vfgmZ2HAOkJuCS1g7",
    "csg": "6311d03b",
    "sdkSilent": "1784456666547",
    "mtop_partitioned_detect": "1",
    "_m_h5_tk": "9d64114a0f3e5233d6acebce314cf0ff_1784396858999",
    "_m_h5_tk_enc": "29b7cb8c071a62ba275afea7ae23247d",
    "tfstk": "g_s-adgXtSVovDrb604ctDMSxYeD2rXrE_WsxBAoRsCACOlkRgxl92ClL6YQa3jdM3ScrDAuaHBCsHFgslqGUT8eA5VGGN6R0H9QxBaDPIgYwANgslq0PxtLw5Xna5CwlpRXFpiBO-HXpLKBF0i7HI9pQ2G5OHwYHd9SOpOSVnTXpIOBAH1BcjO2pH9COHwAhIJIZUNpGYOnvZvSx4JxiKoIAipJlrXWGgIzKLL-MTdxA5_Xe5R1FInIACQS1qBAE7nNn3SO6dfuc0COQi5vh1ZLMH5VR69dGllH4NfPbEB45m6D2I81REe7VtKJwFjvkAgv2w1PvU7-LRWXVs7w_Ua4gKIljedwkjN5ntdWWwCugDOlWt1vSicmjH5VR69dGbIrRGjOePcM6p07H-3E8U92jYB7CCF-BR9vs8EK82843KdgH-3E8U92HC28w2ueu-5.."
}
url = "https://h5api.m.goofish.com/h5/mtop.taobao.idlehome.home.webpc.feed/1.0/"
params = {
    "jsv": "2.7.2",
    "appKey": "34839810",
    "t": "1784390863660",
    "sign": "2ab005ea72095833503c503bd9fe9a43",
    "v": "1.0",
    "type": "originaljson",
    "accountSite": "xianyu",
    "dataType": "json",
    "timeout": "20000",
    "api": "mtop.taobao.idlehome.home.webpc.feed",
    "sessionOption": "AutoLoginOnly",
    "spm_cnt": "a21ybx.home.0.0"
}
for i in range(1,2):
    data = {
        "data": "{\"itemId\":\"\",\"pageSize\":30,\"pageNumber\":1,\"machId\":\"\"}"
    }
    response = requests.post(url, headers=headers, cookies=cookies, params=params, data=data)
    print(response.text)
    print(response)


