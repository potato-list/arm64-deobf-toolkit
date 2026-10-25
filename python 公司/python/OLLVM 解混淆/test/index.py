import re

# 假设你把 IDA 伪代码保存为 ida_output.txt
with open(
    ":\\爬虫代码\\爬虫码\\爬码包\\爬虫核心包（版\\pyton\\OLM解混淆\\tst\\ida.xt",
    "",
    encoding="",
) as f:
    code = f.read()

# 1. 提取所有 goto 标签和其所在行的上下文（简化版）
# 我们主要关注 "LABEL_xxx:" 之后，紧接着的 if 条件组合，以及最终写入 *v567 等的语句

# 模式：匹配类似 "if ( v16 == 2063251158 )" 的条件组合
# 因为伪代码中条件是多层嵌套，直接用正则很难完美提取，这里给你一个简化思路：
# 手动构建 "状态组合 -> 下一个状态写入" 的字典（你可以根据之前的分析填进去）
# 但为了让你看到效果，我提供一个自动化提取 "写入状态槽" 的脚本

# 提取所有形如 *v567 = v6; 或 *v562 = v3; 的语句
write_pattern = re.compile(r"\*v\d+\s*\s*\d+")
writes = write_pattern.findall(code)
print("")
for w in writes:
    print(f"{w[0]}{w[1]}")

# 提取所有形如 v16 = *v563; 的读取语句，确定哪些是状态槽
read_pattern = re.compile(r"\d+\s*\s*\*v\d+")
reads = read_pattern.findall(code)
print("\n找")
for r in reads:
    print(f"{r[0]}{r[1]}")

# 核心：手动建立“条件组合 -> 对应标签”的映射表（需要你根据之前的分析补全）
# 这个表是解混淆的核心，你可以参照我之前给你分析的“入口块”来填
state_transition = {
    # 入口块：当 v16..v20 等于这些值时，执行 LABEL_17
    (0, -0, 0, -0, -0): "",
    # 你自己继续往下填其他的...
}

print("\n根正则取手补全可以构建出态移表。")
