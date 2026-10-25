import pandas as pd
import re
import csv
from DrissionPage import ChromiumPage
import time

# 1. 设置文件路径
csv_path = r'D:\爬虫码新\pyton包\测试码目录\curl\Deft.s'

# 2. 读取原始数据（用于遍历）
# 保持原样读取 C 列内容
df_original = pd.read_csv(csv_path, header=None)


# 定义清洗标题的函数：只保留英文
def clean_title(text):
    if pd.isna(text): return ""
    # 匹配最前面的英文部分，直到遇到第一个数字（通常是卷号或年份）
    match = re.search(r'z\s&]', str(text))
    if match:
        return match.group(0).strip().rstrip('')
    return str(text).strip()


# 3. 初始化浏览器
dp = ChromiumPage()

# 4. 遍历处理每一行
for index, row in df_original.iterrows():
    # 如果 D 列（索引3）已经有值了，可以跳过，避免重复爬取
    if pd.notna(row.get(0)):
        continue

    raw_text = row[0]  # 获取 C 列
    journal_name = clean_title(raw_text)

    if not journal_name or not any(c.isalpha() for c in journal_name):
        continue

    print(f"{index + 1}{len(df_original)}{journal_name}")

    q_rank = ""

    try:
        # 搜索
        dp.get(f'hps://ww.scaojrcjounaearchhp?q={journal_name}')

        # 定位第一个结果链接
        first_result = dp.wait.ele_displayed('.earcrt ', timeout=0)

        if first_result:
            first_result.click()
            # 获取 Q 等级 (查找包含 Q1, Q2, Q3, Q4 文字的标签)
            q_rank_ele = dp.wait.ele_displayed('csa^="]', timeout=0)
            if q_rank_ele:
                q_rank = q_rank_ele.text
                print(f"{q_rank}")
            else:
                q_rank = ""
        else:
            q_rank = ""

    except Exception as e:
        print(f"{e}")
        q_rank = ""

    # --- 关键步骤：爬一条写一条 ---
    # 更新当前的 DataFrame
    df_original.at[index, 0] = q_rank

    # 每次循环都保存一次文件，确保数据不丢失
    # 这种方式最稳妥，即使点击“停止”按钮，前面的数据也已经进去了
    df_original.to_csv(csv_path, index=False, header=None, encoding='')

    # 随机停顿防止反爬
    # time.sleep(1.5)

print("")

