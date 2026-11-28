# OLLVM 对抗：间接 BR 求解与 Patch

## 1. 适用问题

本目录主要处理一类经过控制流改造后出现的间接跳转：

```asm
...                    ; 计算或恢复真实目标
BR   X8                ; IDA 无法直接给出唯一目标
```

如果符号执行能够证明 `X8` 在此处只有一个可行目标，就可以把该位置改写为：

- 目标就是下一条指令：`NOP`，保留顺序执行。
- 目标是其他地址：`B target`。

核心思想是：**先求值，再 Patch；不能把多目标 BR 随意改成一个固定地址。**

这些代码不覆盖所有 OLLVM 变换，也不等于完整反 VMP。指令替换、虚假控制流、深度解释执行和运行时自修改仍需要其他方法。

## 2. 文件分工

| 文件 | 作用 |
| --- | --- |
| `funcEngine.py` | 符号执行、寄存器/内存状态传播、重定位与 BSS 信息加载 |
| `查找起始位置.py` | 对指定入口进行详细跟踪，打印每步状态和最终 BR 目标 |
| `auto_patch_ollvm.py` | 读取任务文本，对指定函数求解，并接受已知的直接跳转列表 |
| `batch_deobf_all.py` | 全文件扫描 BR，两轮多进程求解并生成 Patch 报告 |
| `br_funcs.txt` | 函数入口或已知 BR 目标的输入示例 |

这些脚本使用同目录导入，运行前应进入 `对抗OLLVM混淆` 目录。

## 3. 安装与最小检查

```powershell
cd "JavaScriptAPP逆向公司代码\APP 逆向混淆处理\对抗OLLVM混淆"
python -m pip install pyparsing miasm
python -c "from funcEngine import FuncExecutionEngine, load_elf_info; print('导入成功')"
```

所有示例都应先使用样本副本，并保留原始 SO。

## 4. 方法一：单函数详细跟踪

打开 `查找起始位置.py`，修改文件中的两个配置：

```python
soPath = r"libsgmainso.so"
start_addrs = [
    0x174F00
]
```

脚本当前在源码中配置路径，不是命令行参数。然后运行：

```powershell
python 查找起始位置.py
```

脚本调用：

```python
run_at_into_func(mdis, ira, addr, step=True, max_steps=1000)
```

`step=True` 用于教学观察指令和寄存器状态，输出较多；控制台内容同时写入当前目录的 `日志.txt`。

最终输出格式类似：

```text
0xcf2f4 (BR)  --->  0xcf2f8
```

这表示该次分析求出了 `0xcf2f4` 的目标集合。只有目标集合只有一个元素时，后续自动 Patch 才会采用它。

## 5. 方法二：按任务列表求解并 Patch

### 5.1 任务文件的两种格式

`br_funcs.txt` 支持纯函数入口：

```text
0x58770
0x174F00
```

也支持已经求出的 BR 目标：

```text
0xcf2f4 (BR)  --->  0xcf2f8
0xcf770 (BR)  --->  0xcf774
```

空行和以 `#` 开头的行会被忽略，两种格式可以混合。纯地址会进入符号执行列表；带箭头的行会直接进入待 Patch 字典。

### 5.2 修改脚本配置

`auto_patch_ollvm.py` 当前在 `main()` 中配置：

```python
so_path = r"libsgmainso.so"
funcs_txt = r"br_funcs.txt"
```

将这两个值改成实际文件路径后运行：

```powershell
python auto_patch_ollvm.py
```

不要给该脚本虚构 `--so`、`--entry` 等参数；当前版本没有 argparse CLI。

### 5.3 Patch 规则

```text
目标 == BR 地址 + 4  → NOP
目标 != BR 地址 + 4  → B target
目标数量 > 1         → 跳过并计数
地址不在 PT_LOAD     → 不写入
B 超出 ±128MB        → 跳过并报告
```

输出文件名由原文件名追加 `.patched` 生成。例如：

```text
libsgmainso.so → libsgmainso.patched.so
```

执行后必须核对“成功 Patch”和“多目标跳过”数量。

## 6. 方法三：全文件两轮批处理

`batch_deobf_all.py` 当前也在 `main()` 中直接配置路径：

```python
so_path = r"libsgmainso.so"
```

修改后运行：

```powershell
python batch_deobf_all.py
```

处理流程：

1. 根据 `PT_LOAD` 扫描可执行区域内的 `BR`。
2. 第一轮从相关基本块起点开始，多进程执行较短路径求解。
3. 对第一轮未命中的 BR，第二轮从对应函数序言补跑。
4. 汇总目标集合，仅 Patch 唯一目标。
5. 输出新 SO 和 `_patch_report.txt`。

进程数为 `min(8, os.cpu_count() or 4)`。首轮和补跑轮具有不同的步数限制，目的是在覆盖率与运行成本之间折中。

默认输出形式：

```text
libsgmainso.so → libsgmainso.all_patched.so
libsgmainso.all_patched.so → libsgmainso.all_patched_patch_report.txt
```

实际名称以控制台打印为准。

报告记录类型：

| 标记 | 含义 |
| --- | --- |
| `[PATCH]` | 已写入 NOP 或 B |
| `[MULTI]` | 目标不唯一，已跳过 |
| `[ERROR]` | 地址转换或指令编码出现错误 |

## 7. 推荐阅读结果的顺序

1. 总 BR 数量与已解出数量。
2. 未解出地址样本。
3. 多目标跳过数量。
4. Patch 错误数量。
5. 在 IDA 中逐一抽查修改前后的指令。
6. 最后再运行函数切片或其他后续分析。

不要只查看“成功 Patch 数”。如果大量 BR 未解出，生成的新 SO 仍可能保留绝大多数间接控制流。

## 8. 常见失败原因

### 8.1 寄存器初始状态未知

从基本块中途开始时，寄存器可能依赖函数前面的计算。可以尝试从真实函数序言开始，或结合第二轮补跑。

### 8.2 目标依赖外部输入、内存或调用结果

网络数据、全局状态、系统调用、未建模外部函数都可能阻止得到唯一目标。这种情况应保留 BR，而不是猜测 Patch。

### 8.3 多目标是正常跳表

`BR` 可能是正常编译器生成的 switch 跳表，也可能是动态分发器。多目标输出应结合跳表和调用上下文分析。

### 8.4 指令或地址超出 Patch 能力

AArch64 `B` 的范围是有限的。地址不在 `PT_LOAD`、偏移未对齐或超出范围时，工具会拒绝写入，这是保护行为。

### 8.5 样本实际包含 VMP

如果核心循环是读取 opcode、查 handler 表并更新 VM 上下文，单独把少量 BR 改成 B 并不能恢复原始高级逻辑，需要另做 VM 语义分析。

## 9. 与函数切片工具组合

一种常见流程是：

```text
原始 SO
  → 求解并 Patch 可确定的间接 BR
  → 使用 slice_rebuild.py 重新扫描
  → 对目标入口执行 unsplit_patch.py 预检和物理合并
  → 检查报告、地址映射和运行行为
```

每一步都应保留独立输入、输出和报告，便于定位是哪一步引入问题。不要覆盖唯一的原始样本。
