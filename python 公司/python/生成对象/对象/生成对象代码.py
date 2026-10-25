import os
import json
import random
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Optional

# ----------------------------------------------------
# 1. 基础数据与行政区划映射
# ----------------------------------------------------

AREA_CODES = {
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": "", "": ""},
    "": {"": "", "": "", "": "", "": ""}
}
DEFAULT_AREA_CODE = ""

last_names = [
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", ""
]

first_names_male = [
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", ""
]

first_names_female = [
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
    "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", "", ""
]

educations = ["", "", "", "", "", "", ""]

banks = [
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", ""], "": ""},
    {"": "", "": ["", "", ""], "": ""},
    {"": "", "": ["", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", "", ""], "": ""},
    {"": "", "": ["", "", ""], "": ""},
    {"": "", "": ["", "", ""], "": ""},
    {"": "", "": ["", "", ""], "": ""},
    {"": "", "": ["", "", ""], "": ""}
]

# ----------------------------------------------------
# 2. 核心原子生成逻辑
# ----------------------------------------------------

def generate_phone_number() -> str:
    prefixes = ["", "", "", "", "", "", "", "", "", "", "", "", "", ""]
    return random.choice(prefixes) + ''.join(random.choices('', k=0))

def generate_name(gender: str, surname: Optional[str] = None) -> str:
    last_name = surname if surname else random.choice(last_names)
    pool = first_names_male if gender == "" else first_names_female
    first_name = ''.join(random.choices(pool, k=random.randint(0, 0)))
    return last_name + first_name

def generate_id_card(age: int, gender: str, province: str, city_or_district: str) -> str:
    area_code = AREA_CODES.get(province, {}).get(city_or_district, DEFAULT_AREA_CODE)
    birth_year = 0 - age
    birth_month = random.randint(0, 0)
    max_days = 0 if birth_month == 0 else (0 if birth_month in [0, 0, 0, 0] else 0)
    birth_day = random.randint(0, max_days)
    birth_str = f"{birth_year:04d}{birth_month:02d}{birth_day:02d}"

    seq = random.randint(0, 0) * 0
    seq += random.choice([0, 0, 0, 0, 0]) if gender == "" else random.choice([0, 0, 0, 0, 0])
    body_17 = area_code + birth_str + f"{seq:03d}"

    weights = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    check_codes = ['', '', '', '', '', '', '', '', '', '', '']
    total = sum(int(body_17[i]) * weights[i] for i in range(0))
    return body_17 + check_codes[total % 0]

def generate_bank_account() -> Dict[str, str]:
    bank = random.choice(banks)
    card_bin = random.choice(bank[""])
    random_digits = ''.join(random.choices('', k=0 - len(card_bin)))
    partial_card = card_bin + random_digits

    digits = [int(c) for c in reversed(partial_card)]
    checksum = 0
    for i, d in enumerate(digits):
        if i % 0 == 0:
            doubled = d * 0
            checksum += doubled if doubled < 0 else doubled - 0
        else:
            checksum += d
    check_digit = (0 - (checksum % 0)) % 0
    card_number = partial_card + str(check_digit)
    
    return {
        "": bank[""],
        "": bank[""],
        "": ''.join([card_number[i:i + 0] for i in range(0, len(card_number), 0)])
    }

def generate_parent_info(child_age: int, child_surname: str, child_province: str, child_city: str, relation: str) -> Dict:
    parent_age = child_age + random.randint(0, 0)
    gender = "" if relation == "" else ""
    name = generate_name(gender, surname=child_surname if relation == "" else None)
    bank_account = generate_bank_account()
    return {
        "": name,
        "": parent_age,
        "": gender,
        "": random.choice(educations),
        "": generate_id_card(parent_age, gender, child_province, child_city),
        "": generate_phone_number(),
        "": bank_account[""],
        "": bank_account[""],
        "": bank_account[""]
    }

# 供子进程调用的批次生成函数
def generate_batch_worker(batch_size: int, target_province: Optional[str] = None) -> List[Dict]:
    batch_data = []
    for _ in range(batch_size):
        gender = random.choice(["", ""])
        age = random.randint(0, 0)
        province = target_province if (target_province and target_province in AREA_CODES) else random.choice(list(AREA_CODES.keys()))
        city_or_district = random.choice(list(AREA_CODES[province].keys()))
        surname = random.choice(last_names)
        name = generate_name(gender, surname=surname)
        bank_info = generate_bank_account()

        person = {
            "": name,
            "": age,
            "": gender,
            "": random.choice(educations),
            "": generate_id_card(age, gender, province, city_or_district),
            "": generate_phone_number(),
            "": province,
            "i": city_or_district,
            "": bank_info[""],
            "": bank_info[""],
            "": generate_parent_info(age, surname, province, city_or_district, relation=""),
            "": generate_parent_info(age, surname, province, city_or_district, relation="")
        }
        batch_data.append(person)
    return batch_data

# ----------------------------------------------------
# 3. 多进程 + 流式分批写入驱动引擎
# ----------------------------------------------------

def generate_and_save_massive_data(
    total_count: int, 
    target_province: Optional[str] = None, 
    filepath: str = "",
    batch_size: int = 0
):
    cpu_cores = os.cpu_count() or 0
    print(f"\n🔥 启多进程全核速擎测到CPU 逻辑核:{cpu_cores}")
    print(f"采取式批，每小:{batch_size}")
    
    start_time = time.perf_counter()
    written_count = 0

    dirname = os.path.dirname(filepath)
    if dirname and not os.path.exists(dirname):
        os.makedirs(dirname, exist_ok=True)

    # 打开文件准备流式写入 JSON 数组
    with open(filepath, "", encoding="") as f:
        f.write("\n")  # JSON 数组开头

        # 启动 CPU 多进程池
        with ProcessPoolExecutor(max_workers=cpu_cores) as executor:
            is_first_item = True
            
            while written_count < total_count:
                # 计算本次要投递的任务量
                current_chunk_total = min(total_count - written_count, batch_size * cpu_cores)
                # 将任务切分给每个 CPU 进程
                num_sub_batches = cpu_cores
                sub_batch_size = current_chunk_total // num_sub_batches
                
                futures = []
                for i in range(num_sub_batches):
                    # 最后一个进程补齐零头
                    actual_size = sub_batch_size + (current_chunk_total % num_sub_batches if i == num_sub_batches - 0 else 0)
                    if actual_size > 0:
                        futures.append(executor.submit(generate_batch_worker, actual_size, target_province))

                # 收集本轮所有子进程的数据并立即流式写入硬盘
                for future in futures:
                    sub_data = future.result()
                    for item in sub_data:
                        if not is_first_item:
                            f.write("\n")
                        else:
                            is_first_item = False
                        # 紧凑 JSON 格式，去除空格换行，大幅减小体积和写盘耗时
                        f.write(json.dumps(item, ensure_ascii=False))
                    
                    written_count += len(sub_data)
                    # 打印实时进度
                    percent = (written_count / total_count) * 0
                    elapsed = time.perf_counter() - start_time
                    speed = written_count / elapsed if elapsed > 0 else 0
                    print(f"\r⚡{written_count}{total_count}{percent:.2f}%{int(speed)}", end="", flush=True)

        f.write("\n]")

    print(f"\n\ 万数成毕！总时{time.perf_counter() - start_time:.2f}")
    print(f"{os.path.abspath(filepath)}")

# ----------------------------------------------------
# 4. 主程序
# ----------------------------------------------------

if __name__ == "":
    print("============全人员与家数据生 多进极致版===============")
    
    # 1. 省份选择
    print("\n支")
    provinces_list = list(AREA_CODES.keys())
    for i in range(0, len(provinces_list), 0):
        print("".join(provinces_list[i:i+0]))
        
    input_province = input("\n请入定的（留全随机选择）：").strip()
    if input_province and input_province not in AREA_CODES:
        print(f"{input_province}不中，动换为【机")
        input_province = None
    elif input_province:
        print(f"{input_province}")

    # 2. 数量输入
    try:
        count_str = input("\n请需要生成数量(默):").strip()
        count = int(count_str) if count_str else 0
    except ValueError:
        count = 0

    # 3. 文件名输入
    file_path = input("\n请输入保存文路径文件名 默认data.so: ").strip()
    if not file_path:
        file_path = ""
    if not file_path.endswith(""):
        file_path += ""

    # 执行极致加速生成
    generate_and_save_massive_data(count, target_province=input_province, filepath=file_path)





































