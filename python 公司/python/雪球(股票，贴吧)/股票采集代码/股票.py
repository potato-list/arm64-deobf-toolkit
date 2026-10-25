import requests
import csv
import json
from concurrent.futures import ThreadPoolExecutor
# 导入时间模块
import time
# 创建表格
f = open('', '', encoding='', newline='')
csv_writer = csv.DictWriter(f, fieldnames=[
    '', '', '', '', '', '', '', '', '', '', '', '', '', '',
    '', '', '', '', '', '', '', '', '', '',
    '', '', '', '', '', '', '', '', '',
    '', '', '', '', '', '', '', '',
    '', '', '', '', '', '', '',
    '', '', '', '', ''
])
csv_writer.writeheader()

# 请求头
headers = {
    '': 'Mozilla/5.0(Winws T 10.0; Win64 x64) ApleWebKit/537.36(KHTML, lie Gek) hrome/130..0.0 Safari537.36',
    "":"cookiesu=33137348529395; device_id=90424baf8a3ae25c6d2960a45a6d249b; s=c01z2kz1n9; Hm_lvt_1db88642e346389874251b5a1eded6e3=1741416033,1742564282; HMACCOUNT=ED5CEBDFC069C05A; reember=1; xq_a_toke=8c077d28c61f48ba2a7bd33f3d245f7fc0f8cb67; xqat=8c077d28c61f48ba2a7bd33f3d245f7fc0f8cb67; xq_id_token=eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJ1aWQiOjQxMDUwNTg4NDUsImlzcyI6InVjIiwiZXhwIjoxNzQ1MTU2NTE5LCJjdG0iOjE3NDI1NjQ1MTkwMTQsImNpZCI6ImQ5ZBuNEFadXAifQ.UhCpiooV5WQfaU6mTV-AKbHdqbfBbAas57-4_xpVUF62ZF30wr3mkUjna8Y6bDnP9x0tJnOH6TyKA3O5VmUfRhnUf6xveWIMhclXVZGbHQkDELsKdSlPR4mjMmQz1JMQSIE2qwweG6IOoUMqLPBLcGq9_f7i6sfjajm-vFGte3HV7ZIiF7VyrET8wV21f5KhBQFJ4lpKsgiecJoCcoI7Fvkkx5uJy1P-xIN654kNsuqcgHkXZBCFF1MN5JgdLPgEYMVA_dTNtOVZtuolpFeIkP74L4in3L9-eqv_6lS-0rEpcjNeY6d4XDigYh5HQUM7QtUgqc_Gaxrd048u2rMmA; xq_r_token=4883045985d9526d1bef857bfdf6d73c5a84b5cb; xq_is_login=1; u=4105058845; is_overseas=0; Hm_lpvt_1db88642e346389874251b5a1eded6e3=1742564534; ssxmod_itnaQq0xnDRD0DcGe0IxYQiQGC7GkQ8G7Dpr0QDBP01GzDuxiK08D6GDBb=TkP54qmxExqU7iv+3SD0HPKpDA5Dn+x7YDta3Ix43nxrTw37F+iuPm7FjW29pIrmmxqPovN56ZcCr4B3DEx06xiALbYAfDBYD74G+DDeDiE3Dj4GmDGA3deDFCmbQcnrexxDwDB=DmqG2DrWDA4DjCWqg+WxD0Tx1NfG3DYP5XjNWxraDAkGdqurDjkPD/+hva0rDGq8EaAudTtQsT4rT=PGuDG6FLlNaEoRNujisdxxqb8/bBShb77ExfGD+W0D/hll+KKGx9rPKmxW0HiixWDc2ZIYHDDWKxoHG+Ye4pYCmMCt31LLee0mdE4ug=aGtp7D8DxiAxiGDpgpSG5/DYDODrWsHB4VYItBzD; ssxmod_itna2=Qq0xnDRD0DcGe0IxYQiQGC7GkQ8G7Dpr0QDBP01GzDuxiK08D6GDBb=TkOP54qmxExqU7iv+3pDDpUxm32AxGafWx7WK1QDGX3rw=DrnQ8aBaT708vg1yGAiYA9DhEnxfzGhAYSIi1BRe+Q9nwwxvx+ARM0x4CLRIhxPrB03mWiYL0U5Oq=twrqP5i6irl3PWTR7Abr=tQnxGGdXUCn0+rNq9fLaP6bs1MdPyS98va7QZRuxdL6q=DjAS0ah=KyEClXyl=isLY23RK+er0=xc13Zejl6Pj4u5ILUjW8WrV4y7A46KsfhIWdoY1n21hh3x8W1rYXs1Ox7uzrhq2M4Trs3S4C2G0ozUgQMx4Af33RHKYrai=2doRDMM8Lbqng4OeHnoKr0HL4xpfq3+xVgkzo8qG8YYqLQrqr=a7vz2gChuDh8k=irdTQYrhD=rdUEQwwd9QEomenbh9RxzhD3m7jdKHD=oWxPwGeLWecHybp4baYYEed7dn1o8KAxaaj06SaglFwCrLbNL+pUlsLbb6eNf3C2d2ja=GMjd1NACWHTqH8duA+2QXfC5HhDWSx4a1OmNZZY7Mv3jdw7iQ0tUnhnubA8K3COBbbHDF4NW/irML+NQ=YBFeW9i4X3pzynCEIH23SEb6DQKe9=KDa857t1lrtEYAeY0DHDok1jW3ny/RusSHb4oUAQWXe2x/3j0V30LBh7G1wDcmyDUKKPYw7pF+tGGojqSfIE+YGoeqWG67DIvNC4cGKfO5q4qUe/B43hbixI28ne9he05D4GAr348mKOGbeWDxD",
}

# 爬取单页数据的函数
def fetch_page(page):
    url = f'tts://stock.ueqiu.om/stok/screner/quot/list.jso?ag={page}&ze=30&rdedes&ordr_y=percenmrket=C&type=sh_s'
    response = requests.get(url, headers=headers)
    if response.status_code == 0:
        data = response.json()
        info_1 = data['']['']
        for index in info_1:
            dit = {
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index['o'],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index['s'],
                '': index[''],
                '': index['ae'],
                '': index[''],
                '': index['h'],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
                '': index[''],
            }
            csv_writer.writerow(dit)
            print(dit)
# 记录开启时间
start_time = time.time()
# 使用多线程爬取数据
with ThreadPoolExecutor(max_workers=0) as executor:
    executor.map(fetch_page, range(0, 0))
# 记录结束时间
end_time = time.time()
# 打印耗时
print()










