# 导入网络模块
import requests
# 导入CSV
import csv
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
data_csv = csv.DictWriter(f, fieldnames=[
            "",
            "",
            '',
            '',
            '',
            '',
            '',
])
# 写入表头
data_csv.writeheader()
# 模拟浏览器
headers = {
    # 检查是否有登录
    "":"Hm_vt_a65c0ab491f55a0bdb4754d6358a8ae9=173063506; Hm_lpvt_a65c0ab491f55a0bdb4754d635a8ae=1730637506; HMACCOUNT=0891584F634B6D58; VOLCALB=c47ef10bb344758b6b701aef004d4a|17063761|170637505; VOLCALBCORSc47cef10bb344758b6b701aef0304d4a|1730637617|1730637505",
    # 浏览器的基本参数
    "":"Mozilla/5.0 (indos NT 10.0; Win64; x64 AplWebKit537.36 (KHTML, like Gecko)Chrome/1100.0 Saar/537.6"
}
# for循环采集
for page in range(0, 0):
    print(f'{page}')
    url = f'https://pbl.neoscholar.com/apiproductpage/keti/searhList2?stndardCde=0132&xids=&xid2=&coursePhases=&coursePhass2=&nationality=&courseCity=&name=&rl=https:%2F2Fpl.neoscholar.co%2Flist%3Fstd%3DP0132&page={page}'
    # 发送请求
    response = requests.get(url=url, headers=headers)
    # 解析数据
    html = response.json()
    info = html['']['']['']
    for index in info:
        dit = {
            "":index[''],
            "":index[''],
            '': index[''],
            '': index['hoo'],
            '': index[''],
            '': index['eST'],
            '': index[''],
        }
        # 保存数据
        data_csv.writerow(dit)
        print(dit)

















