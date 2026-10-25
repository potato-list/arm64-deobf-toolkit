from concurrent.futures import ThreadPoolExecutor
import requests
from lxml import etree
valid_cities = [
    "beijing",
    "shanghai",
    "guangzhou",
    "shenzhen",
    "tianjin",
    "chongqing",
    "chengdu",
    "hangzhou",
    "nanjing",
    "wuhan",
    "xi'an",
    "changsha",
    "hefei",
    "zhengzhou",
    "jinan",
    "taiyuan",
    "shenyang",
    "changchun",
    "harbin",
    "fuzhou",
    "nanchang",
    "nanning",
    "guiyang",
    "kunming",
    "lanzhou",
    "xining",
    "yinchuan",
    "urumqi",
    "hohhot",
    "haikou",
    "lhasa",
    "qingdao",
    "dalian",
    "ningbo",
    "xiamen",
    "suzhou",
    "wenzhou",
    "foshan",
    "dongguan"
]
headers = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "accept-language": "zh-CN,zh;q=0.9",
    "cache-control": "max-age=0",
    "priority": "u=0, i",
    "referer": "https://www.che168.com/beijing/a0_0msdgscncgpi1lto8cspexx0/",
    "sec-ch-ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Microsoft Edge\";v=\"140\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "same-origin",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36 Edg/140.0.0.0"
}
cookies = {
    "fvlid": "1758088627653QbEdWJ80eXnv",
    "sessionid": "37d91fb5-5685-48dd-9a88-c6f94f03feb3",
    "sessionip": "121.35.103.164",
    "area": "440305",
    "Hm_lvt_d381ec2f88158113b9b76f14c497ed48": "1758088628",
    "HMACCOUNT": "C48CB9D0B0A706B0",
    "che_sessionid": "AEB1535B-9A7D-4575-84C3-5F65D4C7261F%7C%7C2025-09-17+13%3A57%3A08.727%7C%7Cwww.autohome.com.cn",
    "listuserarea": "110100",
    "acw_tc": "0a1b054817580924181131803edb648162ceee01ddf573744aee64e78b69ac",
    "sessionvisit": "8696d94f-8ca8-4d5b-aef4-86a1a0f8dbb8",
    "sessionvisitInfo": "37d91fb5-5685-48dd-9a88-c6f94f03feb3||0",
    "che_sessionvid": "A8D71966-15BF-4AFC-9AEA-4154339B730F",
    "userarea": "110000",
    "ahpvno": "7",
    "Hm_lpvt_d381ec2f88158113b9b76f14c497ed48": "1758092427",
    "ahuuid": "BD757E1C-92D0-4CF6-91BD-E33C6FC98163",
    "showNum": "7",
    "v_no": "7",
    "visit_info_ad": "AEB1535B-9A7D-4575-84C3-5F65D4C7261F||A8D71966-15BF-4AFC-9AEA-4154339B730F||-1||-1||7",
    "che_ref": "www.autohome.com.cn%7C0%7C100533%7C0%7C2025-09-17+15%3A00%3A27.546%7C2025-09-17+13%3A57%3A08.727",
    "sessionuid": "37d91fb5-5685-48dd-9a88-c6f94f03feb3"
}
def data_page(page, impt):
    url = f"https://www.che168.com/{impt}/a0_0msdgscncgpi1lto8csp{page}exx0/"
    params = {
        "pvareaid": "102179"
    }
    response = requests.get(url, headers=headers, cookies=cookies, params=params)

    info = etree.HTML(response.text)
    data = info.xpath('.//li[@class="cards-li list-photo-li "]')
    for item in data:
        title = item.xpath('.//h4[@class="card-name"]/text()')
        title_data = title[0] if len(title) > 0 else None
        print(title_data)
def main():
    while True:
        impt = input('请输入需要爬取的城市')
        if impt in valid_cities:
            break
        print('您输入的城市不存在')
    pages = range(1,10)
    with ThreadPoolExecutor(max_workers=10) as executor:
        executor.map(lambda page: data_page(page, impt), pages)


if __name__ == '__main__':
    main()






