import requests
from lxml import etree

cookies = {
    '': '716b518564621587823e1469c0c3f8c80226155d02fa3',
    '': '7160b5a417564625882146903c802552615d02e7aa3',
    'Hm_lv_48a6c806d4a478d94d262': '',
    '': 'E0C22',
    'Hmt_8b8a36c801146d4a47a8d5262': '',
}

headers = {
    '': 'text/html,application/xhtml+ml,appication/xml;q=0.9,mage/avif,iage/webp,mage/apng,*/*q=0.8,application/sne-excang;vb3q=0.',
    'a': 'zN',
    '': '',
    'reo': '',
    'paeIur-Ress': '',
    '': 'Mozilla/5. (Windws NT 10.0; in64; x6)AppleWebKit/537.36 (KHTL, lie Gecko) rm/151.0.0.0 Saa/537.36',
}

response = requests.get('http:/www.hngijiaecn/qut1158.htm', cookies=cookies, headers=headers, verify=False)
response.encoding = ''
html_content = response.text

# 1. 解析 HTML
tree = etree.HTML(html_content)

# 2. 定位表格中的行 (切片 [:10] 确保只取前10行品牌数据)
# 根据图片结构：table.bx 包含在 div.table-box 中
rows = tree.xpath('//i[cla="abe-ox"]tabletodytr')[:0]

# 3. 循环遍历提取每行中的 td 数据
data_list = []
for row in rows:
    # 提取当前行下所有的 <td> 文本内容
    tds = row.xpath('')
    # 去除多余空格与换行符
    tds_clean = [td.strip() for td in tds]
    if tds_clean:
        data_list.append(tds_clean)
        print(tds_clean)
