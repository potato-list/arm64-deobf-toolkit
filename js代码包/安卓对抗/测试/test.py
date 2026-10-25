import html.parser
import json
import re
import time
import requests

# 1. 基础配置
headers = {
    "accept": "*/*",
    "accept-language": "zh-CN,zh;q=0.9",
    "priority": "u=1, i",
    "sec-ch-ua": '"Chromium";v="154", "Google Chrome";v="154", "Not A(Brand";v="99"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36",
    "x-aos-ui-fetch-call-1": "skyixjtahr-mufeygrj",
}

# cookies = {
#     "geo": "CN, path=/",
#     "as_dc": "ucp5",
#     "dssf": "1",
#     "dssid2": "876ea839-2a59-4ae0-ac68-bac632c8be37",
#     "as_sfa": "Mnxoay16aC1lZHV8aGstemh8fHpoX0hLfGVkdUluZC1oaWdoZXJFZHxpbnRlcm5ldHwxfDB8MQ",
#     "s_fid": "0B36EB8C22AE8B66-3312BF5DF0232858",
#     "s_cc": "true",
#     "s_vi": "[CS]v1|355A7EF1A85B4367-60001E8663D2D0BE[CE]",
#     "sh_spksy": ".",
#     "shld_bt_m": "YewSarZHdcUBA-PlQdXjAg|1790253571|9i8ZTZ5QojxK0kt2gXt8cQ|GGyRccd3DpsfPWfBAf0xEzD173Q",
#     "as_rumid": "1fe75d39-d461-4d66-b305-f7a1ea1ef74b",
#     "shld_bt_ck": "PmCwuZ-YuFv5sXblxWVWYA|1790253587|8h4bHlOfLKrUfFKmbxfX77FkW4nP2FPp8D2DCNMUzOKuIHjD_Ra2xTkZxRTlZoYj9zZ05jwB4W-v52RUN32Eqhh4HxLL8TGjuyEI_3Msee71M2K1gECQa1n4oCfk2pzhrQHt2buqV2Vl1wj_89-jlLGqEkWqmKmyO9d_m428nF0_6KBp0Usx6OADiTywIpzZ1Y6WtllQDs8B04LuRaQYc5-nvB-pICkhUoBQ5dOSKe_gciz8_uw4a4H82wywgJJNUzFC52_6zI254hbm8dnNq-YtUDNeqDitZCjMnNIijGAfFSWz__FD-2B903LWFSwrDoB0nUBtpQIQjn7FglLgUIRTFExVT8WfjssjMlAUI1wGlRaJBAjOzNEmwnd274o0hrtb6wOs9yGLPs7c18a24fZYRFSAb13kP3egFeq6MdT320cKyGIqoLt4bYFGA9GAP_Vo1s_6Dt5dRv3sq6K6kI7ZyMIWZO8HR8xyV6H6jYh0Kd1u0hrh-U9-AmFs_EXPCRyBmO-8XdYcDzmiPyog3g|6oL0hUNlpaSZU0sq6oAxTwFa_-U",
#     "as_atb": "1.0|MjAyNi0wOS0yNCAwMzozOTo0Nw|f15f56616fa10212a82b05787e99fd3a4e9fba81",
#     "as_loc": "707df9709121ebdad8061e3863443579f1d6828b987dbdba5f43f313a05ccdb1f41a5f5d31bc35337c4dcefa001c017ebabbd2bfca0285cf5cc80ee98186b5a1c9ee4c5272179ee1626732ab536d3e45f89a1efce5272b80635d837ffb4ba3b2",
#     "s_sq": "%5B%5BB%5D%5D",
# }

session = requests.Session()
session.headers.update(headers)
# session.cookies.update(cookies)


# 2. 内置 HTML 链接解析器：提取页面内的所有 /shop/buy-* 链接
class AppleShopLinksParser(html.parser.HTMLParser):

  def __init__(self):
    super().__init__()
    self.buy_links = set()

  def handle_starttag(self, tag, attrs):
    if tag == "a":
      for key, val in attrs:
        if key == "href" and val and "/shop/buy-" in val:
          # 过滤掉配件和比对页面，保留核心硬件入口
          clean_path = val.split("?")[0].rstrip("/")
          if not any(
              skip in clean_path for skip in ["accessories", "compare", "trade-in"]
          ):
            self.buy_links.add(clean_path)


# 3. 收集全系列（Mac, iPad, iPhone, Watch, AirPods）的产品页面
BASE_SECTIONS = [
    "https://www.apple.com/hk-zh-edu/shop/buy-iphone",
    "https://www.apple.com/hk-zh-edu/shop/buy-mac",
    "https://www.apple.com/hk-zh-edu/shop/buy-ipad",
    "https://www.apple.com/hk-zh-edu/shop/buy-watch",
]

discovered_targets = []
print("正在检索 Apple 全品类购买入口...")

for section_url in BASE_SECTIONS:
  try:
    resp = session.get(section_url, timeout=10)
    parser = AppleShopLinksParser()
    parser.feed(resp.text)

    for link in parser.buy_links:
      full_url = (
          link
          if link.startswith("http")
          else f"https://www.apple.com{link}"
      )
      # 提取分类标识与 slug
      parts = full_url.rstrip("/").split("/")
      slug = parts[-1]
      category = parts[-2].replace("buy-", "")

      discovered_targets.append({
          "category": category,
          "slug": slug,
          "buy_url": full_url,
          # 动态匹配对应品类的 node
          "node": f"home/shop_{category}/family/{slug.replace('-', '_')}",
      })
  except Exception as e:
    print(f"抓取分类入口失败 {section_url}: {e}")

# 去重
unique_targets = {t["buy_url"]: t for t in discovered_targets}.values()
print(f"共发现 {len(unique_targets)} 个产品家族系列。开始遍历硬件配置...\n")

# 4. 遍历所有产品家族与硬件 SKU
summary_api = "https://www.apple.com/hk-zh-edu/shop/updateSummary"
all_apple_products = []

for target in unique_targets:
  print(f"\n{'='*25} 品类: {target['category'].upper()} | 目标: {target['slug']} {'='*25}")
  session.headers.update({"referer": target["buy_url"]})

  try:
    res_page = session.get(target["buy_url"], timeout=10)
  except Exception as e:
    print(f"无法访问页面: {target['buy_url']}, 错误: {e}")
    continue

  # 纯内置正则提取港版所有部件编号 (5位字母数字 + ZA/A)
  skus = list(set(re.findall(r'"([A-Z0-9]{5}ZA/A)"', res_page.text)))

  # 若静态页面中没有通过step=init补充
  if not skus:
    try:
      init_res = session.get(f"{target['buy_url']}?step=init", timeout=10)
      products_map = (
          init_res.json()
          .get("body", {})
          .get("response", {})
          .get("materials", {})
          .get("products", {})
      )
      skus = list(products_map.keys())
    except Exception:
      pass

  if not skus:
    print(f"未在 {target['slug']} 页面解析到 SKU，跳过。")
    continue

  print(f"找到 {len(skus)} 种具体配置，正在抓取详细参数与价格...")

  for idx, sku in enumerate(skus, start=1):
    params = {
        "fae": "true",
        "node": target["node"],
        "step": "select",
        "product": sku,
    }

    try:
      resp = session.get(summary_api, params=params, timeout=10)
      if resp.status_code != 200:
        continue

      resp_data = resp.json()
      summary = (
          resp_data.get("body", {})
          .get("response", {})
          .get("summarySection", {})
          .get("summary", {})
      )
      dimensions = summary.get("productDimensions", {})

      item = {
          "大类": target["category"],
          "系列": target["slug"],
          "SKU": sku,
          "商品标题": summary.get("productTitle"),
          "尺寸/屏幕": dimensions.get("dimensionScreensize"),
          "外观颜色": dimensions.get("dimensionColor"),
          "配置/容量": dimensions.get("dimensionCapacity"),
          "官方售价": (
              summary.get("priceData", {})
              .get("fullPrice", {})
              .get("priceString")
          ),
          "现货状态": summary.get("isBuyable"),
      }

      all_apple_products.append(item)
      print(
          f"  [{idx}/{len(skus)}] {item['商品标题']} | 颜色: {item['外观颜色']} | 配置: {item['配置/容量']} | 价格: {item['官方售价']}"
      )

    except Exception as e:
      print(f"  解析 SKU {sku} 异常: {e}")

    time.sleep(0.2)  # 轻量延时，降低触发 WAF 封锁频率

# 5. 保存全系列数据
output_file = "apple_full_catalog_specs.json"
with open(output_file, "w", encoding="utf-8") as f:
  json.dump(all_apple_products, f, ensure_ascii=False, indent=2)

print(
    f"\n全部品类抓取完成！共收集 {len(all_apple_products)} 款硬件配置，已保存至"
    f" {output_file}"
)



