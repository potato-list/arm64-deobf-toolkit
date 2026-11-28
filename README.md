# ARM64 Deobf Toolkit

面向 **ELF64 / AArch64 Android SO** 的逆向教学与静态反混淆工具集，目前包含两条相互独立但可以组合使用的流程：

1. **OLLVM 间接跳转处理**：通过符号执行求出部分 `BR` 目标，将已确定的虚假间接跳转改写为 `NOP` 或 `B`。
2. **函数切片分析与物理还原**：识别被 `B` 尾跳串联的碎片代码，输出逻辑函数报告，并将静态可达基本块复制为连续的新函数。

> 本仓库用于授权样本研究、逆向教学和工具原理学习。工具不能保证适用于所有混淆，也不应直接用于未经验证的生产 SO。

## 1. 工具导航

| 目录/文件 | 用途 | 是否生成新 SO |
| --- | --- | --- |
| [函数切片/slice_rebuild.py](<JavaScriptAPP逆向公司代码/APP 逆向混淆处理/函数切片/slice_rebuild.py>) | 全文件扫描、切片识别、逻辑内联展开、文本和 JSON 报告 | 否 |
| [函数切片/unsplit_patch.py](<JavaScriptAPP逆向公司代码/APP 逆向混淆处理/函数切片/unsplit_patch.py>) | 单入口、多入口或全文件物理合并，重建 PC 相对地址 | 是 |
| [函数切片/ida_slice_rebuild.py](<JavaScriptAPP逆向公司代码/APP 逆向混淆处理/函数切片/ida_slice_rebuild.py>) | 在 IDA 中建图、标注切片并导出合并清单 | 否 |
| [对抗OLLVM混淆/funcEngine.py](<JavaScriptAPP逆向公司代码/APP 逆向混淆处理/对抗OLLVM混淆/funcEngine.py>) | 基于 miasm 的符号执行核心 | 否 |
| [对抗OLLVM混淆/查找起始位置.py](<JavaScriptAPP逆向公司代码/APP 逆向混淆处理/对抗OLLVM混淆/查找起始位置.py>) | 跟踪指定函数并打印间接跳转求解过程 | 否 |
| [对抗OLLVM混淆/auto_patch_ollvm.py](<JavaScriptAPP逆向公司代码/APP 逆向混淆处理/对抗OLLVM混淆/auto_patch_ollvm.py>) | 按函数列表或现成目标列表执行 Patch | 是 |
| [对抗OLLVM混淆/batch_deobf_all.py](<JavaScriptAPP逆向公司代码/APP 逆向混淆处理/对抗OLLVM混淆/batch_deobf_all.py>) | 两轮、多进程扫描全文件 `BR` 并 Patch | 是 |

## 2. 教学文档

- [环境准备](docs/环境准备.md)
- [函数切片：识别、逻辑展开与物理还原](docs/函数切片.md)
- [OLLVM 对抗：间接 BR 求解与 Patch](docs/OLLVM对抗.md)

推荐阅读顺序：**环境准备 → 函数切片 → OLLVM 对抗**。如果样本主要问题是普通间接跳转，也可以先阅读 OLLVM 教程。

## 3. 快速开始

### 3.1 安装并检查离线依赖

```powershell
python -m pip install pyparsing miasm
python -c "import pyparsing, miasm; print('依赖导入成功')"
```

### 3.2 扫描函数切片

```powershell
cd "JavaScriptAPP逆向公司代码\APP 逆向混淆处理\函数切片"
python slice_rebuild.py --so "libsgmainso.so" --scan-top 20
```

将 `libsgmainso.so` 替换为自己的 AArch64 SO 路径。默认结果写入 SO 同目录下的 `切片分析/`。

### 3.3 先预检，再物理还原一个入口

```powershell
python unsplit_patch.py --so "libsgmainso.so" --entry 0x54510 --dry-run
python unsplit_patch.py --so "libsgmainso.so" --entry 0x54510 --out "out.so"
```

预检不会写出 SO。正式执行后应同时检查输出 SO、`.map.json` 和报告；不能只凭“文件已生成”判断还原完整。

## 4. 分支导航

`main` 只保留 ARM64 工具和教学文档。其他历史代码按模块放在独立分支，切换分支后文件树会随分支变化。

| 分支 | 内容 |
| --- | --- |
| `main` | ARM64 反混淆工具与完整教学文档 |
| `module/app-reverse-js` | APP 逆向与 JavaScript 项目，不含本仓库 ARM64 工具 |
| `module/douyin` | 抖音相关历史代码 |
| `module/iphone` | iPhone 相关历史代码 |
| `module/js` | 原 JS 代码包 |
| `module/python-company` | 原 Python 公司项目代码 |
| `module/python-packages` | 原 Python 代码包 |
| `module/misc` | 其他已提交的历史代码 |
| `archive/full-mix-9ed7657` | 拆分前完整快照，仅用于保险和追溯 |

克隆指定分支示例：

```powershell
git clone --branch main https://github.com/potato-list/arm64-deobf-toolkit.git
git clone --branch module/douyin https://github.com/potato-list/arm64-deobf-toolkit.git arm64-deobf-toolkit-douyin
```

## 5. 两条处理流程如何选择

```text
IDA 中存在大量小碎块、B 尾跳、共享尾块
        → 先做函数切片分析，再决定是否物理合并

正常函数中出现 BR Xn，真实目标可由寄存器/常量传播求出
        → 做 OLLVM 间接 BR 求解，再 Patch 为 NOP/B

代码围绕 VIP、opcode、handler 表持续进行解释执行
        → 可能属于 VMP；本仓库的切片合并不等于完整反虚拟化
```

同一个样本可能同时存在多种保护，建议先复制样本、小范围预检，再逐步扩大处理范围。

## 6. 结果判读原则

- `内联切片=N`：逻辑展开时进入的切片地址数量，不等于物理还原后的基本块数量。
- `指令=N`：当前展开上限内输出的指令条数；上限变化可能导致统计变化。
- `BR_exit`：仍有间接跳转可能离开新函数，属于**部分还原**。
- `problems=[]` 或“成功 20、失败 0”：说明工具完成静态处理，不等于已经通过运行验证。
- 原入口显示为 `B new_entry` 是正常设计，连续代码应从映射文件中的 `new_entry` 查看。

## 7. 重要限制

- 当前解析和 Patch 目标是 **ELF64 AArch64**，不是通用 ARM32 工具。
- 切片识别可能把函数内部 `goto`、普通尾调用或 PLT 桩计入候选，需要结合反汇编复核。
- 物理还原会新增 RX 段并复用 program header；被复用的描述项可能失效，默认 RELRO 场景会降低原有保护。
- 未解析的间接跳转、复杂重定位、运行时自修改和 VM 字节码都不能仅靠静态拼接完整恢复。
- 修改后的 SO 必须进行结构检查、IDA 复核和授权环境中的运行测试。
