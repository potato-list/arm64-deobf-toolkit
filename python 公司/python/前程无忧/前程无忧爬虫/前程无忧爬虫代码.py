# 导入网络模块
import requests
# 导入表格
import csv
# 导入多线程
from concurrent.futures import ThreadPoolExecutor
# 创建表格
f = open('', mode='', encoding='', newline='')
# 写入数据
data_csv = csv.DictWriter(f, fieldnames=[
            '',
            '',
            '',
])
# 写入表头
data_csv.writeheader()
# 请求连接
url = 'https://we.51job.com/api/job/serch-pc?api_key=51job&timestamp=173406698keyword=pyth&searchType=&function=&industry=&jobArea=000000&jobArea2=&landmark=&metro=&salary=&workYear=&egree&companyType=&companySize=&jobTyp=&issueDate=&sortType=&pageNum=1&requestId=&keywrdType=&pageSize=20&source=1&accountId=25366794&pageCode=sou%7Cou%7Csoulb&scene=7'
# 模拟浏览器
headers = {
    # 请求头
    "":"partner=cn_bing_com; seo_refer_info_2023=%7B%22referUrl%22%3A%22https%3A%5C%2F%5C%2Fcn.bingcom%5C%2F%22%2C%22referHost%22%3A%22cn.bing.com%22%2C%22landUrl%22%3A%22%5C%2F%22%2C%22landHost%22%3A%22www.51job.com%22%2C%22partner%22%3Anull%7D; privacy=1734066642; guid=c5d92e228f313459758be2a72dcb62a3; sajssdk_2015_cross_new_user=1; Hm_lvt_1370a11171bd6f2d9b1fe98951541941=1734066644; HMACCOUNT=2220A79ADA1601D3; ps=needv%3D0; 51job=cuid%3D253666794%26%7C%26cusername%3DG5jqPHph4rMLbQS%252Boi8Yi4O0U7GFucOAu9h78lu7OW0%253D%26%7C%26cpassword%3D%26%7C%26cname%3D%26%7C%26cemail%3D%26%7C%26cemailstatus%3D0%26%7C%26cnickname%3D%26%7C%26ccry%3D.0qUeOaNgE7kk%26%7C%26cconfirmkey%3D%25241%2524DgFaI%252F6J%2524WQ3tVC9gloqH%252FgphO.nhh%252F%26%7C%26cautologin%3D1%26%7C%26cenglish%3D0%26%7C%26sex%3D%26%7C%26cnamekey%3D%25241%25244j%252F0Y1W4%2524FAMtcZfm8Ly8toxA3wRnK.%26%7C%26to%3D5cb56fa64744a4e46799fb531483b77c675bc1f3%26%7C%26; sensor=createDate%3D2024-10-24%26%7C%26identityType%3D1; Hm_lpvt_1370a11171bd6f2d9b1fe98951541941=1734066677; cw_tc=ac11000117340666847114770e008fac8d636a1863e51a8281c3e151ac8c91; sensorsdata2015jssdkcross=%7B%22distinct_id%22%3A%22253666794%222C%22frst_id%22%3A%22193be6d2491b46-050cfe3e81ee71-26011851-20600-193be6d2492c2b%22%2C%22props%22%3A%7B%22%24latest_traffic_source_type%22%3A%22%E7%9B%B4%E6%8E%A5%E6%B5%81%E9%87%8F%22%2C%22%24latest_search_keyword%22%3A%22%E6%9C%AA%E5%8F%96%E5%88%B0%E5%80%BC_%E7%9B%B4%E6%8E%A5%E6%89%93%E5%BC%80%22%2C%22%24latest_referrer%22%3A%22%22%7D%2C%22identities%22%3A%22eyIkaWRlbnRpdHlfY29va2llX2lkIjoiMTkzYmU2ZDI0OTFiNDYtMDUwY2ZlM2U4MWVlNzEtMjYwMTE4NTEtMjA3MzYwMC0xOTNiZTZkMjQ5MmMyYiIsIiRpZGVudGl0eV9sb2dpbl9pZCI6IjI1MzY2Njc5NCJ9%22%2C%22history_login_id%22%3A%7B%22name%22%3A%22%24identity_login_id%22%2C%22value%22%3A%22253666794%22%7D%2C%22%24device_id%22%3A%22193be6d2491b46-050cfe3e81ee71-26011851-207600-193be6d2492c2b%22%7D; slife=lowbrowser%3Dnot%26%7C%26lastlogindate%3D20241213%26%7C%26securetime%3DUm5WYlg9B2dQMlFpDDEMYVBrBDY%253D; acw_sc__v2=675bc1fed8180429d0e50cecd5d5c69d70169fb0; nsearch=jobarea%3D%26%7C%26ord_field%3D%26%7C%26recentSearch0%3D%26%7C%26recentSearch1%3D%26%7C%26recentSearch2%3D%26%7C%26recentSearch3%3D%26%7C%26rcentSearch4%3D%26%7C%26collapse_expansion%3D; search=jobarea%7E%60%7C%21recentSarch0%7E%60000000%A1%FB%A1%FA000000%A1%FB%A1%FA0000%A1%FB%A1%FA00%A1%FB%A1%FA99%A1%FB%A1%FA%A1%FB%A1%FA99%A1%FB%A1%FA99%A1%FB%A1%FA99%A1%FB%A1%FA99%A1%FB%A1%FA9%A1%FB%A1%FA99%1%FB%A1%FA%A1%FB%A1%FA0%A1%FB%A1%FApyth%A1%FB%A1%FA2%A1%FB%A1%FA1%7C%21; JSESSIONID=BE007B57C7EC4E74AE152D3E701001D2; ssxmod_itna=QqUhiKYKAK0I=xlSDCxDqeTmxGKLKrGCFKN8+l9DBwo4iNDnD8x7YDv+AZD028+pqdjj7xd+q9CR+ddVC2mcDdq7ceB3DHxY=DU=iT+WD445GwD0eG+DD4DW0x03DoxGYSmx0bMgyuy9ODWKDKx0kDY5Dwo7GDiPD7cKxexvPDGvP88r4qnT4Dmbk92P+4fYDn=G1omik75Dux0HdQLP6xDCn8LPlOyf643dvOAhDCKDjcY1zEYP0g5zmxSez0RxLDnxZe2r1IiNwDRD=j43Klx5oYKxGXiNOX+eDrNDiEWZ4D; ssxmod_itna2=QqUhiKYKAK0I=xlSDCxDqZeTmxGKLKrGCFKN8+lD8k=oxD5D/tjlDFg7OB/1FlKGFFCuqxOvUaBIwPLDQIPODFqG7FeD",
    # 安装防盗链
    '': 'hps://ns.cnknetsdeulreul/inex',
    # 浏览器的基本参数
    '':'oilla/5.0 (indws N 10.0; Win6; x64) AppleWebKt/537.3 (KHTL, like Gecko) Chrome/31.0.0.0 Safari/537.3 Eg/131.0.0.0',
}
# 构建循环翻页
for page in range(0,0):
    link = f'https://we.51job.cm/ai/job/search-pc?api_key=51job&mestamp=174066698&keyword=pyth&searchType=2&function=&industry=&joArea=000000&jobAra2=&landmark&metr=&salary=&worYear=&dgree=&companyType=&companySize=&jobTpe=&issueDate=&sortType=0&pageNum={page}&reqestId=&keywordTpe=pageSize=2&orc=1accoutId253666794&pageCde=sou%7Csu%7Csoulb&scene=7'
    # 发送请求
    responses = requests.get(url=link, headers=headers)
    # 获取响应体
    html = responses.json()
    # 键值对
    json_list = html['']['']['']
    # for循环遍历
    for index in json_list:
        # 提取标题
        title = index[''].replace('\n','').replace('\r1','').replace('\r2','').replace('\r3','').replace('\r4','').replace('\r5','').replace('\r6','').replace('\r','')
        # 提取地址
        ara = index['']
        # 月薪
        salary = index['oearyn']
        dit = {
            '': title,
            '': ara,
            '': salary

        }
        data_csv.writerow(dit)
        print(dit)
















































