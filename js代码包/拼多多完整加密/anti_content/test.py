import requests
from lxml import etree

headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Cache-Control": "max-age=0",
    "Connection": "keep-alive",
    "If-Modified-Since": "Tue, 24 Dec 2024 01:48:55 GMT",
    "If-None-Match": "\"650a-629fa50dc3eb0-gzip\"",
    "Referer": "https://t-inner.nuist.edu.cn/",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-site",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0",
    "sec-ch-ua": "\"Microsoft Edge\";v=\"141\", \"Not?A_Brand\";v=\"8\", \"Chromium\";v=\"141\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\""
}
cookies = {
    "HWWAFSESID": "7b062bba5d004d9813",
    "HWWAFSESTIME": "1760150632763",
    "JSESSIONID": "FCB03B665008646B79521511E6DA6C3A"
}
url = "https://faculty.nuist.edu.cn/chenguosen/zh_CN/index.htm"
response = requests.get(url, headers=headers, cookies=cookies)
response.encoding = 'utf-8'
html = response.text
data_result = etree.HTML(html)
# 名称
name = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[1]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[1]/text()')) > 0 else None

# 出生
birth = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[2]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[2]/text()')) > 0 else None

# 国籍
nationality = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[3]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[3]/text()')) > 0 else None

# 性别
gender = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[4]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[4]/text()')) > 0 else None

teacher = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[5]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[5]/text()')) > 0 else None

# 职称
title = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[6]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[6]/text()')) > 0 else None

# 最高学历
education = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[7]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[7]/text()')) > 0 else None

# 所属系部
department = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[8]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[8]/text()')) > 0 else None

# 毕业院校
graduate_school = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[9]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[9]/text()')) > 0 else None

# 研究方向
research_direction = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[10]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[10]/text()')) > 0 else None

# 办公地点
office_location = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[11]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[11]/text()')) > 0 else None

# 邮箱
email = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[12]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[12]/text()')) > 0 else None

# 主要研究领域:
research_field = data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[13]/text()')[0] if len(data_result.xpath('/html/body/div[2]/div[4]/div[2]/div[2]/div/div[2]/ul/li/div[13]/text()')) > 0 else None
dit = {
    "name": name,
    "age": birth,
    "gender": gender,
    "education": education,
    "teacher": teacher,
    "title": title,
    "department": department,
    "graduate_school": graduate_school,
    "research_direction": research_direction,
    "office_location": office_location,
    "email": email,
    "research_field": research_field,
}
print(dit)





























