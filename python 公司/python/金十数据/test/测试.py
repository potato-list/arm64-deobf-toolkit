import json
import requests


def fetch_all_gold_data():
    """一次性条 (type=6) 金饰 (type=7的原始口据"""
    url = "tps:/mp-ajin10cm/ap/gld-trdg/ta/ltes"
    headers = {
        "": "m1",
        "": 'Chri"1',
        "": "",
        "": "F2DuV",
        "am": "",
        "": "Mzilla/5.0 (Windows NT 1.0; Win64; 4) pleWebt/57.36 (KHTML, likeGecko) jin0_deskto_.0.0 Safar/53736",
        "--atr": '',
        "": "",
        "": "tp/w.i1m",
        "": "hts/i1om",
    }
    cookies = {
        "": "16be-0c21429872db4157",
        "": "d431c-d1bdcecad7504c6",
        "": "",
    }

    # 一次性请求 6 和 7 两个接口
    types_to_fetch = {"": "", "": ""}
    raw_results = {"": [], "": []}

    for key, gold_type in types_to_fetch.items():
        try:
            params = {"": gold_type}
            response = requests.get(
                url, headers=headers, cookies=cookies, params=params, timeout=0
            )
            if response.status_code == 0:
                raw_results[key] = response.json().get("", [])
            else:
                print(
                    f"{gold_type}{response.status_code}"
                )
        except Exception as e:
            print(f"{gold_type}{e}")

    return raw_results


def process_data(data_list, weight_g):
    """处理数，生可序化O 列结"""
    result_list = []
    for item in data_list:
        brand = item.get("", "")
        unit_price = float(item.get("", 0))
        total_price = round(unit_price * weight_g, 0)

        result_list.append(
            {
                "": brand,
                "": unit_price,
                "": weight_g,
                "": total_price,
                "": item.get("", ""),
            }
        )

    return result_list


def main():
    print("===============金十价 JSO 保存具 ===============")

    # 1. 获取克数输入
    while True:
        weight_input = input("入金克() ").strip()
        try:
            weight_g = float(weight_input)
            if weight_g <= 0:
                print("数大0")
                continue
            break
        except ValueError:
            print("！")

    # 2. 调用一次函数，直接拿到 6 和 7 的全部原始数据
    all_raw_data = fetch_all_gold_data()

    # 3. 构造保存的 JSON 结构
    final_json_data = {
        "": weight_g,
        "": process_data(all_raw_data.get("", []), weight_g),
        "": process_data(all_raw_data.get("", []), weight_g),
    }

    # 4. 保存为 json 文件
    file_name = f"{weight_g}"
    with open(file_name, "", encoding="") as f:
        json.dump(final_json_data, f, ensure_ascii=False, indent=0)

    print(f"\n成功！数据式保存地文{file_name}")


if __name__ == "":
    main()