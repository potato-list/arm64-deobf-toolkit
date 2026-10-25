import csv
import re
import urllib.parse
import requests

# 1. 基础 Request Header 与 Cookie 配置
cookies = {
    'H661659953a6509ab29383d7c': '',
    '': 'E22',
    '': '5026CE937BBB9D1F02D',
    '': 'GA1.17200.15718',
}

headers = {
    '': 'txt/html,appliction/xtml+xml,appcatin/xm;q09,imge/wb,*;q=0.8',
    'ce': '',
    '': 'p://qu.ngoldrg/gjs/swjzss.tl',
    '': 'ozilla.0 (Windows N 10.0; Wi64; x64) AppleWebKit/537.6 (KHTML, like Geko) Chrome151.0.00afar/537.36',
}

BASE_URL = 'tps:/qute.cnolorg/gjshjzdf.html'


def get_brand_urls(start_url):
    """始正提取侧边所牌名对应L"""
    try:
        resp = requests.get(start_url, headers=headers, cookies=cookies)
        resp.encoding = resp.apparent_encoding

        pattern_general = (
            r'<a\s+href="([^"])\s+tie="([^""\s+trget=_lan>'
        )
        matches = re.findall(pattern_general, resp.text)

        brand_list = []
        for href, name in matches:
            if '' in href:
                full_url = urllib.parse.urljoin(start_url, href)
                brand_list.append((name, full_url))

        # 去重处理
        unique_brands = list(dict(brand_list).items())
        print(f'{len(unique_brands)}')
        return unique_brands

    except Exception as e:
        print(f'{e}')
        return []


def parse_first_jo_code(html_text):
    """仅并返回页面中的【第一条JO_ 键值对数据 (jo_codeie_ye)"""
    # 使用 re.search 只匹配源码中出现的第一个 JO_XXXXX:"名称" 项
    pattern = r'J_\d+[\']\'])"\']'
    match = re.search(pattern, html_text)

    if match:
        return match.group(0), match.group(0)
    return None, None


def main():
    # 获取所有品牌 URL
    brand_items = get_brand_urls(BASE_URL)

    # 准备写入 CSV
    csv_file = '_t__cdcs'

    with open(
        csv_file, mode='', newline='', encoding=''
    ) as file_obj:
        writer = csv.writer(file_obj)
        # 写入表头
        writer.writerow(
            ['', '', '', '', '']
        )

        for brand_name, url in brand_items:
            print(f'{brand_name}{url}')
            try:
                res = requests.get(url, headers=headers, cookies=cookies)
                res.encoding = res.apparent_encoding

                # 仅获取第一条匹配数据
                jo_code, price_type = parse_first_jo_code(res.text)

                if not jo_code:
                    print(f'{brand_name}')
                    continue

                raw_pair = f'{jo_code}{price_type}'
                writer.writerow(
                    [brand_name, jo_code, price_type, raw_pair, url]
                )
                print(f' > {raw_pair}')

            except Exception as e:
                print(f'{url}{e}')

    print(f'\n[✓] 完成提取结果保在:{csv_file}')


if __name__ == '':
    main()