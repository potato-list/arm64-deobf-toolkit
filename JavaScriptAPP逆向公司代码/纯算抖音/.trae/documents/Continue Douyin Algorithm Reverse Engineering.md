# Continue Douyin Algorithm Reverse Engineering

> **Workspace:** e:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音

---

**User**

`e:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音/E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\.trae\documents\继续还原抖音算法逆向.md`resume

**Assistant**

上下文已恢复。当前进度：方法表填充已修复（op22 + ptr_native 派发都能走通），hybrid 模式（live 实算 + replay 纠偏）让 PC 从 328 推进到 705，剩余问题是 CF live 执行结果有固定 0x2700 偏移的 mismatch，下一步是给 `_native_dispatch_live` 的 hybrid 流程加 snapshot/restore 槽位状态。让我检查当前代码状态。

现在看 `_m0_call` 是否会修改 frame.pc（这影响 replay key 查找），以及 run_live.py 的当前配置。

看 `_check_before` 与 op22 处理器，确认 pc 修改点和 before 检查逻辑。

结构清楚了。现在实施 hybrid 流程的 snapshot/restore 改造。先确认 VMFrame 的槽位区偏移常量。

常量确认。现在实施三处修改。

**修改 1**：`_try_full_replay` 支持 hybrid 快照还原（before 校验和重放应用都基于 BL 时刻状态）。

**修改 2**：`_native_dispatch` hybrid 路径 —— live dispatch 后先还原 pc 再查 replay key（M1 子 VM 会改 pc）；replay 命中时还原快照后应用重放；未命中时保留 live 实算槽位（真算路径）。

**修改 3**：`_prim_native_call` hybrid 路径加同样的 snapshot/restore。

语法检查后按工程教训用 CIM 后台启动 run_live。

语法 OK。清理检查文件，按工程教训用 CIM + EncodedCommand 后台启动。

嵌套引号转义问题。写一个启动脚本文件来规避。

后台已启动（PID 23072）。等待期间更新任务状态。

等待期间分析 0x2700 偏移问题。先看 cf_live.py 的 JNI 分发与 java_strategies。

emu 捕获时 `java_strategies` 也是空的（从未注入）——live JNI 返 0 与 emu 行为一致，**排除 JNI 假设**。0x2700 偏移另有根源。查看后台运行进度。

运行中，PC 在推进（670→312→...，natives 已 155K）。注意到关键现象：mismatch 里 s1/s4/s8 的指针槽相差恒定 0x550 —— 这是 **live 堆分配器与 emu 分配序列漂移**（预期行为），但 s5/s6/s7 是真实计算差异（want=0x536 got=0x0）。先看 cf_live 的 malloc 分配到哪，确认 live 指针是否与镜像堆自洽。

live malloc 走独立 `_ALLOC_BASE` 区（与镜像堆不冲突）——指针漂移是预期且自洽的，before-check 对指针槽的 mismatch 是假警报。真正要修的是 s5/s6/s7 这类**值计算差异**。查看运行进度。

运行缓慢（ARM64 解释 CF），预计 ~16 分钟。等待期间深入定位一个值差异样本：s6 want=0x46A560（.so 静态地址）got=0x0。先查这个值在 emu trace 里的来源。

注意到 natives=155K/524K insns —— VM 可能仍在 pc 281-674 区域循环（每次迭代 ~10 natives）。等待运行结束再定论。轮询进度。

4 分钟无新输出。检查进程状态和日志时间戳。

PID 23072 已消失，且 run_live_stdout.log 时间戳是上个会话的（18:58）——我一直在看的可能是旧输出。检查 python 进程和 run_live.log 实际内容。

我的运行其实已完成（~90 秒，run_live.log 有完整结果）：**pc=705 处 2M 指令上限，0 头输出**。关键数据：MISMATCH=296297 == op22+ptr_native 总数 —— **每次 native 调用的 before 校验都失败**，槽位状态从未与 emu 对齐。且 296K natives >> emu 全程 620 dispatch，确认 VM 卡在 pc 281-674 循环（emu 里该循环只跑几十次）。

下一步：定位循环退出条件。先看 VM 主循环结构找 hook 点。

看现有的 probe 写法，然后写循环探针。

看 `_h146`（条件分支）的比较语义，确定探针要记录什么。

写循环探针：复刻 VM 主循环 + pc 直方图 + 条件分支比较值记录 + 循环区字节码解码。

循环体清晰：~81 insns/迭代，6172 次迭代/500K。循环内无 op 0x92 —— 回边必是 pointer-mode 条件分支（0x2CD/0x2AA/0x2AF 之一）。看完整解码和 POINTER_MODE_RECIPES。

关键发现：pc=707 op=0x19 f8=0xFFFFFE46（s16=-442）→ 707-442+1=266 = 循环起点 —— **这是回边**。且所有循环指令计数一致（6172），退出分支从未生效。另外重要推论：**replay 表是 (frame,pc)→dict，循环会覆盖同名 key，只保留最后一次迭代的变更**。

看 op 0x19 的语义和 POINTER_MODE_RECIPES 里的 cond_br_eq。

**重大进展**：op 0x2AF@312 的 recipe 是 `[load64, cond_br_eq]`，且 cond_br **恒为相等** → 每次迭代都跳到 568（跳过主循环体 315-567），tail 走到 707 无条件回边 → 死循环。emu 里该比较应为**不等**（继续处理主循环体），处理完后相等才退出。

下一步：dump pc=312 的操作数结构和被比较的槽位值，与 emu before 表对比。

前 6 次命中是循环开始前（equal=False，走主循环体）——**循环启动后比较才变成 equal**。我的 hiword 解析偏移错了（应为 @2：0x00FD=253 → 315+253=568 ✓）。修正探针抓循环内的比较值，并对照 emu before 表 `:311`。

emu before 表确认 s3 是递增计数器（0x119→0x12E→...→0x294）且**每个 pc 只保留最后一次迭代的状态** —— 循环内的 replay 纠偏会把计数器反复拉回终值。先确认 operand 结构布局（hiword@2?），看 `_read_operand` 和 `_prim_cond_br_eq`。

**两个根因确认：**

1. **s3 mismatch 是探针顺序伪影**：emu before 表的 slot3=0x12E=302（上次调用的 pc 存档）——存档槽就是 slot3（frame_mem[0]=3）。我们的 before-check 在自己的存档写入**之后**运行，got=0x137=311（自己的存档）。结构性假警报。
2. **真实分歧是 0x550 指针漂移**：emu slot4=frame+0x5B90，我们=frame+0x5640（init 阶段 insn<137 就已漂移）→ 我们的缓冲区是空的 → `*(slot4+816)==0` → pc=312 的退出条件恒成立 → 跳过主循环体 315-567 → 死循环。

修复方案：before-check 改用**存档前快照**。实施：

before 表已转 int。现在实施 before-check 快照修复（4 处）：

现在更新 `_native_dispatch` 以接收并转发 `check_snap`：

现在更新这三个调用点以获取 pre-archive 快照。首先是 `_h22`：

接下来 `_h1`：

现在在 `_prim_native_call` 中 —— 将 snapshot 移动到 archive write 之前：

语法检查 + 写首个分歧探针（stop_on_mismatch=True 定位 0x550 漂移源头）：

**首个真实分歧定位成功**：第一次 native 调用（pc=64，insn=42）就出现 s10/s11 的 **0x2700 指针偏差**（want=0x30043B00 got=0x30046200）——这就是文档里 0x2700 偏移的源头！看 `_alloc` 的种子值：

我们的分配器在 0x80000000+，但分歧指针 0x3004xxxx 在镜像堆区 —— 是 CF 从镜像数据算出来的。解码 pc=64 指令和 ：64 的 replay 条目，确定 CF 与输入：

CF=0x2D1D5C（之前调试过的那个）。关键：**分歧在第一次 native 调用之前就存在** —— emu before 状态 s10=0x30043B00，我们的 s10 已经是 0x30046200（差 0x2700）。追踪前 42 条指令找出 s10/s11 的写入者：

**根因浮出水面**：op 0x8D 从固定地址 0x3006A528 读基址指针（我们=0x30046120，emu trace=0x30043A20，差 0x2700）——这是**运行时分配的指针**，镜像 dump 与 trace 抓取的堆布局不一致。所有派生指针（s5/s10/s11）全部偏移，读到的堆内容也是空的。

关键问题：镜像到底是什么时刻 dump 的（VM 启动前还是运行后）。查 dump 工具和 manifest：

继续定位 0x2700 指针偏移问题。先查看探针结果和相关代码现状。

先运行初始化追踪探针确认当前分歧点，同时查看 load_mem_image 的堆初始化逻辑。

关键分歧点确认：insn=17 (pc=23, op=0x8D) 从 `[s4+224*8]` 读出 0x30046200（emu 是 0x30043B00，差 0x2700）。需要弄清 op=0x8D 的寻址方式和 s4 的来源。

op141 语义明确：`s10 = *(u64*)0x3006A528 + 224`。镜像里存的是 0x30046120，emu 运行时是 0x30043A20（差 0x2700）。需要查证镜像 dump 时机与 trace 运行是否为同一次。先找生成 main_entry 镜像的脚本和 manifest 元数据。

镜像目录里有 `trace_main_entry.log` —— dump 运行时的 trace。直接查证 emu 在 pc=1/pc=23 时的槽值，确认镜像与 trace 是否同一次运行。

镜像初始槽值与 trace pc=0 完全一致 —— 镜像和 trace 是同一次运行。那么分歧必然在 replay 表记录的值。查 full_replay_table.json 中 pc=1/pc=23 的记录。

replay 表主 VM 从 pc=62 才开始（此前都是 live 执行），pc=62 时 emu 的 s9=0x30043A5A —— 与 0x30043A20 基址一致。而镜像里是 0x30046120 基址。需要确认镜像堆 dump 的确切时机。查看 dump 脚本和 dump_stdout.log。

dump 时机确认：`dump_memory` 在首次 2E7FE8（主 VM 入口 pc=0）执行 —— 镜像堆=入口时刻状态。但 emu 在 pc=62 的 s9=0x30043A5A 与镜像指针不符。查 trace 中主 VM (0x107D91D0) 的派发序列。

主 VM 的首个派发在 pc=64 (a3=17)，emu trace pc=107 时 s10=0x30043B00，而 live 在 pc=23 就把 s10 设为 0x30046200（读镜像指针 0x3006A528→0x30046120）。关键问题：镜像堆里 0x30046120 处的内容 vs emu 运行时。直接读镜像两处地址的内容对比。

**根因找到了！** 镜像里 `*(0x3006A528) = 0x30043A20`（配置数据区，含 device_id/config 字符串），但 `populate_method_tables` 把 `(tb=0x3006A4E0, a3=9)` 的方法对象 0x30046120 写到了 `tb+8*9 = 0x3006A528`，**覆盖了配置指针** → s5/s10 全部偏移 0x2700 → 读空缓冲 → 恒真死循环。

且 trace 显示 emu 自己在 pc=64 派发时 `v3=0x0`（表槽是空的，真实 mo=0x300467A0 走的别的解析路径）。先看 live 派发当前如何解析 mo。

看到问题了：live 派发依赖 populate 写入的表（clobber 了配置数据）。而 emu 里 `*(0x3006A4E0+8*17)=0`（表槽为空），真实 mo=0x300467A0 是 sub_358E14 的 fallback 路径解析的。需要看 sub_358E14 的真实解析逻辑。

反汇编揭示真实语义：`mo = *(*( *(x0) ) + 8*a3)` **三重解引用**！trace 钩子的 v3 读的是中间层（`*(T1+8*a3)`），不是 mo —— 所以 0x3006A528 根本不是表槽，populate 的单解引用写入是误判。需要看 op22 handler 和 2E6694 的真实解析链。

反汇编确认真实链：op22 handler 传 `x0 = &insn.field16`（字节码操作数），sub_358E14 做 `mo = *(*(field16) + 8*a3)` 双重解引用。trace 钩子的 v3 读的是中间层 `*(field16+8*a3)`（表基址数组），不是 mo —— populate 的“单解引用表”是对钩子的误读，0x3006A528 是数据区不是表槽。

验证其他派发站点 (op22E/2FBCA0) 是否也走 358E14 双解引用。

所有站点都 `bl 0x358e14`。但 op22E 的 x0 准备不同（`ldp x0, x9, [x8, #8]`），看它的后续指令确认 x0/w2 语义。

确认：所有派发形式（op22/op22E/op1b/...）最终都是 `mo = *(*(field16) + 8*a3)` 双重解引用 —— **单解引用 “ptr_native 表” 不存在于真实代码**，是当年误读 trace 钩子的产物。查镜像里 `*(0x3006A4E0)` 的原始值和 `_dispatch_table` 的键格式，设计修复。

镜像证据确凿：0x3006A4E0 区域是混合配置结构（指针/整数/浮点/config 指针），`*field16 = 0x300454F0` 是真实方法表基址。populate 的单解引用写入把 0x41/0x4F/0x3F800000/0x30043A20/0x30043B7C 全部 clobber 成了方法对象指针 —— 这就是所有分歧的根源。

查看 `_dispatch_table` 结构和 `_prim_native_call` 的派发路径，设计修复。

`_prim_native_call` 的 docstring 写着双重解引用但代码只做单解引用（`mo = *(tb + 8*a3)`），与反汇编矛盾。看 _h22 和静态派发路径的完整逻辑。

完整逻辑链已清楚。制定修复方案前，验证 dispatch_full.json 中 tb=0x3006A4E0 的条目覆盖情况，以及双解引用表 0x300454F0 在镜像中的原始内容。

dispatch_full 覆盖完整（主 VM a3=0..65 全有）。查双解引用表 0x300454F0 的镜像原始内容。

**方法表在镜像里本来就是满的！** [17]=0x300467A0 与 trace 完全吻合，[9]=0x30046120 正是被 populate 误写进 0x3006A528 的值。populate 对这张表是纯破坏。再确认方法对象的 kind 字段 (mo+0x58) 在镜像里是否有效 —— 若有效，populate 可大幅精简。

镜像里方法对象的 kind/CF/cnt/ibc 全部有效（M0 kind=0、M1 kind=1 与代码常量一致），CF=0x2D1D5C 与 trace 吻合。子 VM 表 *field16=0（运行时建表，需走 dict 兜底）。populate 完全多余且纯破坏。

最后验证 ptr_native (op22E) 的解析深度：查 trace 中 a3=9 派发后真实 mo。

**全部确认**：lr=0x2FBCA0 (ptr_native 族) 也是双解引用，真实 mo=0x30046120（=表 0x300454F0[9]）。钩子 v3 读的中间层 0x30043A20 被误当成 mo 写回了 0x3006A528 —— 这就是 0x2700 偏移的完整因果链。

开始实施修复。先看 dispatch_full 加载代码和 `_PTR_NATIVE_TABLE_BASE`。

因果链 100% 闭环。实施修复：

Fix 1: 重写 `populate_method_tables` —— 移除所有表写入（镜像已完整），只保留安全的 M1 字段补零。

Fix 2: `_native_dispatch_live` —— 移除单解引用兜底，改为 dispatch_full dict 兜底（含 F16 翻译）。

Fix 3: `_prim_native_call` —— mo 解析改为双解引用（与自身 docstring 一致）+ dict 兜底。

验证：重跑初始化追踪探针，s5/s10 应对齐 emu 值（0x30043A20 / 0x30043B00）。

**完美对齐**：s5=0x30043A20 ✓、s10=0x30043B00 ✓、s11=0x30043AF0 ✓、s12=0x30043AE0 ✓，甚至 pc=58 的 s5=0xFFFFFFFFC91333C6 都与 emu trace pc=64 完全一致（之前以为是 hash，实际是配置区字节）。0x2700 偏移彻底消除。

启动端到端 run_live 验证（CIM 后台方式，防 Trae 杀长命令）。

日志因块缓冲暂为空（进程存活，镜像加载+VM 运行中）。继续等待。

有进展：修复后不再卡 pc=281-674 循环（之前 0 头，现在跑满 2M 指令、71.6 万次 CF 实算，产出 1 个 x-neptune 残头）。但 MISMATCH 仍 29.6 万次 ≈ 全部 native 派发，仍有前置槽位分歧。写探针定位首个 MISMATCH 的具体槽位差异。

首个 MISMATCH：`pc=80 ptr_native: s8 want=0x3006A590 got=0x0`。emu trace pc=80 确实 s8=0x3006a590，且 pc=77 的 replay 表含 s8=0x3006A590（3 项变更已应用）。但 insn=52 开始时 s8=0 —— 中间有东西清了它。写微型探针逐指令看 s8。

insn=52 的 op22E handler 期间 s8 被清零。需要看是 live CF 副作用还是 replay 流程问题。用 monkey-patch 探针插桩关键函数。

pc=77 replay 后 s8=0x3006A590，但 pc=80 派发前已归零 —— 零化发生在 op 0x159 (345) 的后奏或 op 0x22E 的前奏。查 op 345 的 handler 实现和 POINTER_MODE_RECIPES。

op 0x22E 的前半是 `f16 load64`：`s8 = *(指针)` —— 读的是 pc=77 CF 在 emu 堆里新分配的对象 (0x3006A590)，而 live CF 分配在 0x80000000 bump 区，镜像里 0x3006A590 是陈旧数据 → 读出 0。

这是 hybrid 的结构性缺陷：replay 槽位指向 emu 堆地址，但 live 堆没有对应对象内容。正确方向是让 live CF 的 malloc 落在与 emu 相同的地址（镜像堆 top 续分配）。查 cf_live 的 malloc shim 现状。

所有 CF 分配都走 `vm._alloc`（0x80000000 bump 区）—— 与 emu 的堆地址 (0x3006Axxx) 完全脱节。需要让 cf_live 的 malloc 与 emu 的分配器状态对齐。先看 emu 的 malloc shim 实现。

emu malloc 是简单 bump：`heap_ptr += align16(size)+32`，从 0x30001000 起。所以只要知道 VM 入口时刻的 heap_ptr，就能用同款分配器实现**地址级对齐**。先验证镜像中 0x3006A560 处是否为 0（确认它是 VM 运行后首个分配），并查看 cf_live 各 `vm._alloc` 调用点的上下文以决定哪些需要换到对齐分配器。

镜像堆 top 确认：最后非零字节 0x3006A53B，0x3006A560/0x3006A590 均为 0，且 trace 证实 pc=77 CF 首个 malloc 恰好返回 0x3006A560 → **heap_ptr@入口 = 0x3006A560**。方案：cf_live 增加同款 emu bump 分配器实现堆地址逐次对齐。先看各 `_alloc` 调用点上下文。

查看 emu 的 posix_memalign/realloc shim 精确语义以保证公式对齐。

emu 语义确认（realloc/posix_memalign/memalign 的 bump 尺寸各有差异）。查 emu 的 aligned_alloc 注册情况和 xperseus_pure._alloc 公式，然后统一实施。

继续推进。先读取恢复文档确认任务状态。

文档确认了进度：populate/dispatch 修复已落码，probe_trace_init 已验证 s5/s10/s11 对齐。当前剩余核心问题是 **slot8 (s8) MISMATCH：live CF 分配用 0x80000000 bump allocator，而 emu 用镜像堆 0x3006Axxx**。先检查当前代码状态再实施 emu 兼容分配器。

emu 公式确认：`size = (max(size,1)+15)&~15; heap_ptr += size+32`，初始 `heap_ptr = 0x30001000`。先验证镜像堆顶 0x3006A560 的来源，再改分配器。

trace 确认：pc=77 CF 输出 s6=0x3006A560（emu 分配），pc=80 后 s8=0x3006A590（差 0x30 = size(1→0x10)+32，吻合 emu 公式）。关键是确定 **VM 起跑时 emu heap_ptr 的精确值**。查 replay 表中第一条 native 调用的分配地址。

第一次 VM 内堆分配在 pc=77: s6=0x3006A560。但需确认 pc=64 调用（mo=0）在 emu 里是否内部分配过——那会移动 heap_ptr。查 trace 里 shim 的 malloc 记录。

pc=64 的 replay 输出无堆分配（s3=0x40/s5=0x135 小整数），trace 也确认 pc=77 前无 0x3006Axxx 分配。结论成立：**emu heap_ptr 在 pc=77 时恰为 0x3006A560**，live 从该值起步 + emu 公式即可对齐。现在读 xperseus_pure.py 相关段落实施修改。

cf_live 全部走 `vm._alloc` 单一分配器——但 L527 `errno_cell` 在 install 时分配，会占用 0x3006A560 首槽导致错位。查这两处上下文。

`_sh_errno_loc` 与 mmap(nr=222) 都会消耗 bump 序列，但 emu 中 errno/mmap 不走 malloc bump——必须隔离到 infra 区。查 emu 的 mmap 实现以对齐地址。

关键发现：emu 的 mmap **同样走 `emu.malloc` bump**（`max(size,PAGE)` + 同公式），cf_live 行为一致，保留。只剩 errno 需确认 emu 语义。

emu 的 `__errno` 同样懒分配走 `emu.malloc(8)`——cf_live 行为完全镜像，无需隔离。最后确认 `_alloc` 在 VM 侧的其它调用点（L1170/1189/1220）是否会先于 pc=77 消耗序列。

`_exec_m0` 语义回放路径的 `_alloc` 也镜像 emu native 行为，全部路径单一分配器，设计自洽。查 run_live.py 确认无 pre-run 分配后实施修改。

run_live 无 pre-run 分配，路径干净。实施修改：锚定 `_ALLOC_BASE=0x3006A560` + emu 公式 + 扩展 heap region。

修改完成。按项目经验用后台方式跑 probe_s8_trace 验证 pc=77/80 的 s6/s8 对齐。

后台已启动 (PID=4592)。等待期间检查进程与输出。

进程已结束，读取输出。

重大进展：pc=77/80 **完全对齐**（s8=0x3006A590，replay hit），VM 在 73 条指令内跑到 pc=421 并 halted=True——之前是 2M 指令卡死 29 万 MISMATCH。现在只剩最后一条 native call (pc=421) 的 before 校验不符。查 pc=421 的上下文。

pc=421 是 ptr_native (a3=23, mo=0 未解析)，replay after 含堆分配 (0x3006BB70/0x3006BBA0)。emu 侧 s6=0x8/s7=0x3CDC28(SO指针)/s8=0x468D38(SO指针)，live 侧却是 s6=SO指针/s7=0x2000/s8=栈指针——槽位语义类别都不同，说明 209→421 之间 VM 层 op 已漂移。对比 emu trace 在该区间的槽值流。

emu trace 里混着子 VM 帧行（pc=62/70/77…是嵌套帧），我的过滤把帧混了。先看原始行格式确认帧标识。

真相浮出：**所有 trace 行 frame 都是 0x107D91D0**——M1 子 VM 与主 VM 共用同一 frame！且发现 **s3 = 当前 pc**（每 op 执行时写入）。emu 在 406→421 之间没有经过任何 hooked op（s3 停在 0x196=406），而 live 的 s3=0x1A0=416——**live 多执行了 pc=416 的 native call，即 406 之后的分支走错**。查 406/416 的 replay 条目与字节码。

replay 键 "frame:pc" 主/子 VM 混用同一 frame 有歧义，但 421 的 want 与 emu 主帧状态吻合，数据正确。核心问题明确：**emu 主流程 406→421（跳过 416），live 却经过了 416**。解码主字节码 397-425 看分支结构。

op22 = opcode 0x16（pc=415/416/421 连续三个，f8=a3 索引），ptr_native 疑似 op 0x99（pc=410）。emu 在 406→421 之间走了 414 的条件分支（op 0x3E）跳过 415/416，live 却跌入。先验证 op↔tag 对应，再看 407-414 的条件来源。

a3=f8 规律对 64/77/80/107/209/220/262/311 全部吻合，但 421 处 lr=2F13B0 ≠ op22 句柄——"ptr_native" 是另一派发路径。查 xperseus_pure 中 ptr_native tag 的来源 op。

关键厘清：主 VM 的 native call 走两条路——op22(0x16) 和 pointer-mode ops。而 421 处 a3=23 的调用 BL 时 frame.pc=421（`pc=orig+pc_delta-1` 规则），可能来自更早的 ptr-mode op。先读 _h22 实现。

理清 frame.pc 语义：native call 的 BL 时刻 `frame.pc = orig+pc_delta-1`，且 s3 槽保存 BL pc（emu s3=406 ✓，live s3=416 → live 多了一次 BL pc=416 的调用，即 op22@416 在 emu 中未执行）。查 emu trace 中 415/416 附近的原始行验证分支行为。

ema 主帧 410-419 无任何派发行（那些行都是其他 frame 的）——emu 在 414 的条件分支直接跳到 418（0x270 → BL pc=421 ✓），live 未跳而跌入 415/416。分歧点 = **op 0x3E@414 的分支判断**。查 0x3E 的 handler 实现。

op 0x3E 是槽复制不是分支；op 0x99 是移位。而 415/416 的 op22 在**整个 trace 中从未执行过**（死代码）——跳转藏在 compound op 0x1CD@412 的 recipe 里。查 0x01CD/0x0270/0x0215 recipe。

0x1CD@412 的 native_call BL pc=415——需确认 emu 主帧是否真有 415 行。精确 grep 主帧 415/416/417。

机制真相：compound op 占据 pc_delta 个槽（BL pc = 末槽），post pc = BL pc + 1，中间的“指令”是 operand 组——op22@415/416 可能只是 compound 的组成部分。406 行的 lr=2FF480 需定位派发点。查 recipe 中 2FF4 附近的 ASM 注释。

手动考古效率太低。直接插桩 live：记录 392-422 窗口内每条 op 执行与每次 native 派发 (BL pc, a3, mo)，与 emu 的派发 BL-pc 序列 (…397, 406, 421…) 对比，找出 live 多出的 416 调用由哪条 op 发出。

决定性发现！live 的派发序列只有 64/77/80/107/209/415/416/421——**emu 在 209 之后派发了 220,225,233…397,406 共 30+ 次调用，live 全部没走**，反而直落到 400-421 一条完全不同的路径。分歧就在 209 派发返回后的 210-219 之间。解码这段字节码找分支。

锁定分歧点：**op 0x2AF@210 条件分支**（ASM: cmp 两个槽，相等则跳转 pc=orig+offset+pc_delta）。emu 跳到 220，live 未跳而跌入 211。查该分支的操作数（比较哪两个槽）与两侧槽值。

反转！live 在 210 **跳转到了 400**（offset=0xBB=187, 210+187+3=400 ✓）——emu 没跳。但按操作数 (byte0=5, byte1=0)：slot5=0x3001DAE0 ≠ slot0=0，不应跳。live 的分支实现有 bug。查 0x02AF 的 recipe 与分支实现。

0x2AF@210 有两个 part：f16→load64（先执行，可能改写比较槽）+ f8→cond_br_eq。live 跳了（a==b 成立）而 emu 没跳——差异应在 load64 读的堆内容。读 f16 操作数并追 load64 实际读写的地址与值。

**根因找到了**：
- `0x2AF@210` 的 f16 part：`s5 = *(s4+0x88)`，s4=0x107DED60 → 读 0x107DEDE8
- **emu 该地址 = 0x3001DAE0**（209 的 CF 写入的指针），**live = 0**（CF 没写成）
- 于是 live cmp s5=0 vs s0=0 相等 → 跳 400；emu s5≠0 → 不跳 → 正常流程

即 **live 的 209-CF 执行不完整**——异常被 `except: live_ok=False` 静默吞掉。查 209-CF 执行时的真实异常。

The exception swallowing is at two spots: `_prim_native_call` L2252-2256 and `_native_dispatch` L966-969. Adding error logging to both.

Now the picture is clearer — after pc=209 replay, s5 is correctly 0x3001DAE0, but the compound at pc=210 **re-loads s5 from heap** (s4+0x88 = 0x107DEDE8), which is 0 in live. Also found a real exception at pc=421: `udf #0 @0x48000DF0`. Let me check the stack layout in cf_live.

The live CF interpreter uses its own stack at 0x48001000, but the VM slots reference emu's native stack region (0x107Dxxxx). Let me check what stack the emu used.

The emu stack is 0x10000000-0x10800000 (SP starts 0x107E0000), and the frame itself (0x107D91D0) lives inside that stack region. Our live CF uses 0x48001000 instead — stack-relative writes land in the wrong region. Let me check which call wrote 0x3001DAE0 to 0x107DEDE8 in the emu trace.

The trace shows the protocol: at pc=209, the pre-sequence sets s8=0x107DEDE8 (= s4+0x88), the CF (0x2D23E0) writes its result there, and pc=210's load64 reads it back. The live CF completed without exception but didn't write. Let me check how the CF addresses that write — sp-relative or via s8.

Let me write a focused probe tracing stores during the pc=209 CF (0x2D23E0).

My wrapper misused `_resolve_addr` (side effects + wrong args). Simpler and safe: wrap the low-level `_wr` which every store passes through.

The CF DOES write to 0x107DEDE8 — but writes **zero** (insns 29, 82) and never fills 0x3001DAE0. It zeroes a 16-byte buffer at s8, then skips the fill. The fill likely comes from a sub-call that diverged. Let me trace calls inside this CF.

The CF calls `0x2D1280(buf=0x107DEDE8, engine=0x46AC78)` — that sub should fill the buffer. Let me decompile it with IDA to see what it does.

IDA is loaded with the right binary. Decompiling the key sub.

Key discovery: `sub_2D1280` does `*a1 = *a2` where a2=0x46AC78 — the live write of zero means **\*(0x46AC78) = 0 in our image**, but emu had 0x3001DAE0. Note the dump region `0x3F2000-0x46DFFF kept=0x3F2000..0x462000` — 0x46AC78 falls in the uncaptured tail. Let me verify.

mem_gap3 covers 0x462000-0x46e000, so 0x46AC78 is in the image. Let me check its content in the loaded image.

*(0x46AC78)=0 in image, but emu had 0x3001DAE0 by pc=210 — written between dump and pc=209. Let me find when.

0x3001DAE0 first appears at pc=220 (already loaded in s5). The write to *(0x46AC78) happened before the CF ran. But wait — maybe our image loader mishandles mem_gap3. Let me verify the raw zlib content directly.

The image is genuinely zero at 0x46AC78 — the singleton shared_ptr gets populated during VM insns 0-208 in emu. The getter CFs (0x2D1D5C/0x2D1DB0/0x2D1DD4/0x2D1E18) are the suspects. Decompiling them.

sub_2E0120 is the lazy singleton init: guard byte at 0x46AC70, construction via sub_2E2C78(&0x46AC78). Let me check the guard byte and what's at 0x3001DAE0 in the image.

Guard byte = 0, and 0x3001DAE0 is a pre-existing object (vtable 0x3DA2E8) already in the image. So pc=107's CF (sub_2E0120) should populate the singleton in live too — it didn't. Tracing that CF now.

The init path DID run (sub_3AA7B8 → sub_2E2C78 at insn=72). Need the stores and final value — output was truncated.

Key finding: at pc=107's CF, the singleton init started (zeroed 0x46AC78 at insn=93), ran a deep constructor chain (~4900 insns), then **terminated early at insn=4946 with TAIL_DONE** — a `ret` escaped all function boundaries before the final shared_ptr store and guard set. Let me capture the instruction trace tail to find the escape point.

Found the escape: a virtual call `blr x8` at 0x1840D4 jumps to 0x281C24 — which is just a 6-insn epilogue tail that immediately `ret`s, unwinding everything (TAIL_DONE) before the singleton store. The callback pointer `*([sp+0x28])` = 0x281C24 is wrong. Let me identify this code in IDA.

0x281C24 is mid-function inside sub_281BBC (its skip-work epilogue). The closure that should hold the real worker (sub_281D38) instead holds 0x281C24 in our heap state. Let me trace where that pointer comes from.

The closure at 0x48000CC8 holds fnptr 0x281C24 instead of 0x281D38. Let me find who stored that value.

The code itself deliberately stores 0x281C24 as the fnptr — this may be a legit function entry that IDA merged into sub_281BBC. Let me check the raw bytes.

Let me re-examine the interpreter's call/unwind mechanics closely.

The stub is a deliberate tail-continuation (obfuscated early-return). Need to see what x30 it restored and how the unwind cascaded. Adding depth logging.

The stub restored x30=0x4662E8, x29=0x98E50 from stack slots [S+0x390]/[S+0x398] — garbage. Let me find who (if anyone) wrote those fake-frame slots.

The constructor deliberately "returns" to 0x4662E8 — an obfuscated continuation. The interp's unwind treats it as end-of-CF instead of dispatching there. Let me check how `ret` is handled and RET_MAGIC.

Root cause confirmed. The `ret`-based obfuscated continuation restores x30=0x4662E8 and the interpreter's resume loop can't execute out-of-range pcs — it cascades TAIL_DONE to the top, killing the CF before the singleton store. Normal `ret` unwind is untouched (returns None); this hits the **resume-point out-of-range** path. Fix: dispatch the out-of-range pc as a tail continuation.

0x4662E8 decodes to `udf #0` — it's data, not code. Let me see what IDA thinks of that address.

The exception skips the print block. Adding try/finally.

This is an inner obfuscated VM with encrypted handler dispatch — deep rabbit hole. Let me check what heap side effects the init CF produced (stores to 0x30000000+ globals), to decide between full emulation vs pre-seeding.

The init CF's only persistent effects: singleton wiring at 0x46AC78, guard byte, small ctrl allocations. The engine object itself (0x3001DAE0) is already fully constructed in the image. Pre-seeding the singleton state is viable. Confirming what sub_2E3AC8 returns with guard=1.

sub_2E3AC8 returns &0x46AC78 — so with guard=1 pre-seeded, pc=107's CF completes correctly. Implementing the pre-seed in load_mem_image.

pc=210 branch now goes to 213 (correct path) — divergence fixed. New blocker: CF 0x2D20E0 at pc=506 jumps into scratch (0x48000DF0) — another garbage callback pointer. Checking the emu context around pc=421-506.

18 处字节码分歧确认。检查 trace 里这些 PC 是否在同一 VM 运行内出现多次（自修改），还是跨 VM 调用内容不同。

关键线索：trace 里有多个 VM 运行（19.5s frame=0x107D91D0、26.1s frame=0x107CC550 用不同 bc=0x300AB590）。需要确认镜像 dump 的 bc 到底对应哪次运行，以及 DIFF 是否为跨运行污染。

重要发现：`[2E7FE8]` 第二次进入 (19.5s, bc=0x3004BF10, pc=311) 是**嵌套 VM**，19.5s 之后的 `[CF op22]` 行都属于嵌套 VM 的 bc，而不是镜像主 bc —— probe_bc_diff 的 18 处 DIFF 是跨 VM 污染，不是真实分歧。先验证这一点，再查 pc=506 的 `udf #0`（0x48000DF0 可能是 cf_live shim 区域的空槽）。

0x48000DF0 位于 cf_live 的 scratch 区（栈顶 0x48001000 向下增长）—— 解释器 PC 跳进了自己的模拟栈，说明某个间接跳转用了栈数据或垃圾指针。查看 cf_live 的分配与调用逻辑。

先看 cf_live 的 run_cf 与栈初始化，弄清 PC 如何落到 0x48000DF0，然后重跑 run_live 复现当前状态。

复现当前状态 —— 后台跑 run_live，同时检查 arm_interp 的 ret/branch 处理。

arm_interp 的 `_branch_or_tail` 会把任何非 shim 目标当函数入口解释执行 —— 0x48000DF0（栈区）被当函数解码，全零 → udf。根因是某间接跳转拿到了栈地址（疑似 SP 不平衡导致 ret 弹错槽位 / vtable 垃圾指针）。

用 IDA 看 CF 0x2D20E0 的结构。先读工具 schema。

CF 0x2D20E0 = `sub_281BBC(get_slot(9), get_slot(8))`。继续下钻两个子函数。

`sub_281BBC` 调 `sub_1816FC` —— 正是项目记忆里的**内层混淆 VM**（加密 handler dispatch）。先看 probe_cf107.out 当年进内层 VM 的失败形态，判断是否同类问题。

probe_cf107.out 显示内层 VM (0x1816FC) 的 dispatch 本身跑通了（handler 全部正确落到 0x188D4C/0x181848 等），崩在**出口续体 0x4662E8**（镜像里是零页）。而那是 pre-seed 修复之前的运行 —— pre-seed 之后还没重跑过。先看后台 run_live 的当前进展。

运行中（PID 40480，日志已 43MB）。当前两类错误：`ucvtf s0, x8` 未实现（易修）和 `udf #0`（内层 VM 出口）。先统计日志整体状况。

两个高频错误（各 13223 次）：`ucvtf s0, x8` 缺指令、`udf #0` 内层 VM 出口。另外 hybrid 模式下 MISMATCH 仍在（栈地址 0x107DED60 vs 0x107DE810 结构性错位）。

先修 `ucvtf` —— 查 arm_interp 浮点转换区。

`ucvtf` 在 _do_float 里有实现，但报错走了别的路径。搜其它 `unimplemented '` 抛错点。

找到根因：`s0`/`d0` 不以 v/h 开头，不进 SIMD 路径；`ucvtf`/`scvtf` 不以 f 开头，也不进 `_do_float` —— 完全没被路由。修复分发处。

现在攻 `udf #0 @0x48000DF0`。读 probe_cf107.py 复用其探针框架，做一个只盯 CF 0x2D20E0 的定向 trace。

等探针期间，验证镜像里 0x4662E8 的内容（上一次 CF 0x2D1E18 出口崩点）—— 用纯加载器快速检查。

镜像中 0x4662E8 与 0x48000DF0 都是零 —— 内层 VM 的出口续体指向了从未被填充的内存，即 live 与 emu 的内层 VM 状态有前置分歧。同时注意 run_live 主循环仍在 281-674 打转。查 run_live 进展 + 探针结果。

run_live 已越过 674 到 706（有进展），但计数器差 1（want=0x2BF got=0x2C0）后 2M 上限停止。probe_cf506 已抓到崩溃现场，读输出。

崩溃机理清楚了：内层 VM handler 0x183F44 走到 `blr` 调 0x281D3C 三指令跳板（`mov x0,x1; x8=0x68E20; br x2`），而 x2=0x48000DF0 是栈垃圾 —— 内层 VM 寄存器里该有的函数指针没被正确写入。这是内层 VM 内部的前置分歧，不是出口问题。

先看主 VM 侧：emu 在 pc=706 附近怎么走的（对照 off-by-one）。

重大发现：trace 钩子只过滤 `x19==MAIN_FRAME`，但**嵌套 VM 也用同一个 frame=0x107D91D0**！所以 trace 里的 `[CF op22]` 行混杂了主 bc 和嵌套 bc 的执行 —— replay 表如果按 pc 键控就会撞车。

验证：主 bc 在 674/706 处的指令类型 + emu trace 里 f8 属于主 bc 操作数区(0x3006xxxx)的 op22 序列。

main bc 实际只到 pc≈718（719+ 全零）。trace 中 pc=734/760/764 的 op22 行都是嵌套 VM 的。主 VM 在 pc=311 做了 M1 调用 → 嵌套 VM (bc=0x3004BF10) 跑了 6.5 秒干完了主要工作。理清主 VM 与嵌套 VM 的关系。

主 VM 的 s3 槽就是 pc 计数器（emu 在 pc=674 时 s3=0x2a2=674）。emu 主 VM 27.3s 还在推进（660→662→667→674）。提取 emu 主 VM 的完整 pc 序列，看它是否也在循环、循环多少次。

emu 主 VM 无循环：0→262→693→706→272→281→302→311→M1(嵌套6.5s)→654-674。而 live 在 281-674 死循环。看完整序列确认 emu 的 706→272 回跳语义与循环次数。

主/嵌套 VM 共用 frame=0x107D91D0，trace 行混杂。关键问题变成：**replay 表如何键控？如果主 VM 和嵌套 VM 的 native 调用混在一起，replay 会污染槽位状态 → 分支错乱 → 死循环**。查 xperseus_pure 的 replay 表构建与查找。

**根因确认**：replay 表按 `frame:pc` 键控，但主 VM 与嵌套 VM 共用 frame=0x107D91D0，且在 pc=77/302/305/311/272-306 等处**都有 native 调用 —— 键冲突**！live 主 VM 在 pc=77 查到嵌套 VM 的槽位修正 → 状态污染 → 分支错乱 → 死循环。

查 replay 表构建脚本，确认构建时是否区分了 bc。

构建器按 frame 分组差分 —— 嵌套 VM 复用同一 frame 时全部混流。修复前先弄清 19.5s 嵌套进入的确切机制（M1in? chain10?）。

实锤：M1 嵌套 VM **复用同一 frame**（frame=0x107D91D0，bc 切到 0x3004BF10，chain10=0x107D9148），replay 键 `frame:pc` 在 pc=77/302/305/311 等处主/嵌套撞车，replay 污染主 VM 槽位 → 死循环。

修复方案：replay 键加 bc 限定。先看 xperseus_pure 的 M1 派发和 replay 查找细节。

需要看嵌套 VM 结束→主 VM 恢复的 trace 原始行（26.1s 附近），确定上下文切换的判别特征。

继续恢复任务。当前焦点是**修复 replay 表键控冲突**（主/嵌套 VM 共用 frame=0x107D91D0 导致槽位污染）。先读进度文档和 build_full_replay.py 剩余部分。

文档太大，读尾部最新进度，同时查 xperseus_pure.py 的 replay 查找逻辑。

trace_native_truth.log 已不存在，现在是 main_entry/trace_main_entry.log（0.5MB）。检查其格式是否含 VM 层级与字节码基址。

trace 有 620 个 dispatch 行、无 [VM#] 标记（此格式用 [2E7FE8] bc= / [2E66D0-M1in] ibc= 标记 VM 层级）。build_full_replay.py 按 frame 分组 → 主/嵌套 VM 共用 0x107D91D0 时键冲突。先看 xperseus_pure.py 的查找端与 VM 上下文可用字段。

查找端清楚了。现在确认 trace 中 VM 层级标记与 frame 分布。

关键确认：**frame 不唯一** —— 0x107CC550 被 4+ 个不同 bc 的 VM 复用，0x107D91D0 上主 VM（bc=0x30061EE0）和嵌套 VM（bc=0x3004BF10）都在跑。**bc 才是 VM 身份**。查纯算 VM 侧 Frame/bc 跟踪情况。

纯算 VM 侧无 per-VM bc 跟踪（sub 共享 frame_base 与 replay 表）。先看 trace 的全部标记类型和嵌套 VM 退出处（行 270-300）的形态。

nested VM 的 dispatch 行带 `mi=/CF=/ibc=` 额外字段，且 frame 会被回收复用（0x107CC550 被 5 个 VM run 复用），**bc 是唯一 VM 身份**。读纯算 VM 的 `_m1_call` 与 live 派发实现，确定子 VM 侧可用的上下文字段。

读 trace 全部 dispatch 的 (行号, frame, pc) 与 VM 入口位置，还原 VM 运行的分段结构与 pc 重叠情况。

PowerShell 语法问题，改用 Python 脚本做分段分析。

冲突确认（frame=0x107CC550 有 100+ 对重叠，连同 bc 的多次调用也撞）。主 VM（64..706）与链式 bc=0x3004BF10（62..654）在同 frame 上重叠 —— 这就是 281-674 死循环的根因。现在需要精确分段：查 bc=0x3004BF10 区间（行 109-283）内 dispatch 的 pc 序列，找主 VM 恢复点。

链式子 VM（bc=0x3004BF10）在同 frame 上的 pc 62..311 与主 VM 的 64..311 重叠（pc=77 两边都有！）—— 纯算 VM 主流程被污染的机制确认。还需确定：主 VM 的完整 dispatch pc 列表、bc=0x3004BF10 的 cnt（区分 L109-281 块里哪些属于子 VM / 主 VM 恢复）。查 method_objs.json 与主 VM dispatch 列表。

主 VM 真实控制流清楚了：64..262 → **693..706** → 272..311（链式进入 bc=0x3004BF10）。pc=77/302/311 在主 VM 与链式子 VM 间精确撞键。平铺分段对本 trace 正确（主 VM 链后无 dispatch）。现在确认纯算 VM 主 bc 基址是否 = 0x30061EE0。

主 bc 确认 = 0x30061EE0（且 operand_table_base == bc_base）。开始实施修复：先查 run_live.py 的 base_dir 与加载方式，然后改 build_full_replay.py（键加 bc）与 xperseus_pure.py（vm_bc 跟踪）。

full_replay_table.json 在 40.1.0/（51.7KB，旧 trace 构建）。开始实施。先更新 todo，然后查 `_m1_objs` 加载来源，再动手改代码。

开始实施。先重写 build_full_replay.py（bc 键控 + 平铺归属）。

重建成功，冲突从大量污染降到 14，且 **pc=77/302 主/链键变更确实不同**（污染实锤+已分离）。现在改 xperseus_pure.py。

现在我来更新 `_try_full_replay`，使用 bc 键控查找：

检查 `_m0_call` 在 live 模式下是否会误用旧 m0_replay。

live 模式下 `_m0_call` 只走 CFRunner，无污染。但有个关键问题：M0 CF（如 0x2D1D08）内部会调用 2E66D0/2E7FE8 启动嵌套 VM —— ARM 解释器是否拦截这些入口回接到 Python VM？查 cf_live.py。

cf_live.py 无 VM 入口拦截。查 arm_interp.py 是否拦截 2E66D0/2E7FE8（嵌套 VM 从 CF 内部启动的场景）。

无拦截 —— 嵌套 VM 从 CF 内部启动时 ARM 解释器会裸跑 VM 循环。这是 pc=654 之后的问题，先跑起来看实际行为。先做静态 sanity check（表加载 + vm_bc）。

Sanity 全过：主/链键内容确实不同（pc=77 主写堆指针、链写栈地址），vm_bc 传递正确。启动 run_live 端到端（后台，按工程教训用 CIM 启动防杀）。

异常：仅 122 条指令就 halted（pc=0），0 头。需要先弄清 halt 原因 —— 查 run() 主循环与 0xBD handler 的停机条件。

需要 pc 级 trace 定位 halt 点。写一个探针包装 handlers 记录指令序列。

包装器绑定向题，修正探针（直接用闭包，不用 `__get__`）。

信息量很大：主 VM 走到 pc=690 撞 0xBD 早退。两个 live CF 失败（0x2D20E0 udf#0、0x2D25AC fcvtpu 未实现）且无 replay 覆盖（ptr_native 直调不经 358E14，emu trace 无记录）。先查这两个 CF 在 emu trace 中的调用位置，确认它们属于主 VM 哪段流程。

重大发现：这两个 CF 在 t=27.3s 于 frame=0x107D91D0 上被调（pc=338/386）—— 主 VM 在链式子 VM 之后**还有后期 dispatch**！查 L2079-2120 上下文确认归属。

主 VM 在链式返回后**确有后期 dispatch**（pc=333-392+，含 CF 0x2D20E0/0x2D25AC）—— 平铺归属把这段误归给了后面的 bc！而且 insns=122 不可能线性走完 0→690，VM 是跳跃执行的。需要看 `_prim_native_call` 弄清 ptr_native 的 pc 与语义。

ptr_native 的 BL 时刻 pc = `pre`，失败打印含 pc。重跑探针打印完整 122 条 pc 序列，并从 stderr 抓 [EXC] 的 pc 值，弄清纯算 VM 实际路径与 emu 的对齐点。

需要精确切分 frame=0x107D91D0 上的 dispatch 归属。列出全部该 frame 的 dispatch（行号+pc）与全部 VM 入口行号，人工确定主 VM 后期块的边界。

I've reloaded the resume document. Current state: r1-r3 (replay table bc:pc isolation) are done, r4 is in progress — run_live end-to-end with live dispatch. The immediate blockers from `probe_halt.out` are:

1. `CF 0x2D20E0: unimplemented 'udf #0' @0x48000DF0` — branch landing on scratch-stack data (not a missing opcode per se)
2. `CF 0x2D25AC: unimplemented float 'fcvtpu' @0x2D14C4` — genuinely missing instruction

Let me check the latest state of the run and relevant code.

Confirmed — VM halts at 122 insns with two live-dispatch failures. Let me look at the float conversion handler first (easy fix), then investigate the `udf #0` @0x48000DF0 branch-wander.

Let me fix `fcvtpu`/`fcvtps` first (ties-to-plus-infinity rounding + saturation), then probe the `udf #0`.

Let me clean up the saturation logic — the width check was wrong:

Now verify the dispatch routes `fcvtpu` to `_do_float`:

Dispatch is covered. Now for the `udf #0` @0x48000DF0 — a branch landing in the scratch/stack region. Let me check the existing probe framework and build a targeted trace for CF 0x2D20E0.

A probe for this exact issue exists (`probe_cf506.py`). Let me run it to see the branch context.

The trace reveals the path: `blr x8` → `0x281D3C` (likely mid-function entry), which does `br x2` with x2=0x48000DF0 (a stack address). Let me disassemble around 0x281D3C in IDA to understand this pattern.

`0x281D3C` is mid-function — the real function is `sub_281D38`. Let me get the actual disassembly:

The picture is clear now. `sub_281D38` is a trampoline:

```asm
0x281D38: mov x2, x0      ; x2 = func
0x281D3C: mov x0, x1      ; x0 = arg
0x281D40: adrl x8, "bd_guard_25-..."
0x281D48: br x2           ; tail-call
```

The `blr x8` entered at **0x281D3C** (mid-function, skipping `mov x2, x0`), so `br x2` used the caller's stale x2=0x48000DF0 (a stack address). Either the callback descriptor `[0x48000EB8]=0x281D3C` expects the caller to pre-set x2, or the descriptor value is corrupt. Let me trace x2's origin and who wrote the descriptor.

---

**User**

Continue

**Assistant**

 the key issue before crashing. Let me analyze:

**0x48000EB8 (descriptor) writes:**
1. `0x1817B8: str x1, [x15, #-0xf8]!` → 0x48000C30 (placeholder)
2. `0x183C20: str x14, [x4, w12, uxtw #3]` → **0x281D3C** (the trampoline mid-function)

The descriptor contains 0x281D3C but the real function `sub_281D38` starts at **0x281D38**. Entering at 0x281D3C skips `mov x2, x0` (which saves the function pointer), so `br x2` uses stale x2=0x48000DF0 → crash.

Let me trace where x14=0x281D3C comes from at 0x183C20.

Now I see the dispatch table computation. At 0x183C14-0x183C20:
```
LDR X14, [X4, W13, UXTW#3]   ; table[W13]
LDR X16, [X4, W11, UXTW#3]   ; table[W11]  
ORR X14, X16, X14             ; combine → 0x281D3C
STR X14, [X4, W12, UXTW#3]   ; table[W12] = result
```

The function address 0x281D3C is computed by ORing two table entries. But the real function starts at 0x281D38 (4 bytes earlier). Let me trace the actual operand values.

Key finding: `table[7]=0x281D38` (correct) but `table[17]=0x281D3C` (+4 offset). The OR at hit #1 reads table[17]=0x281D3C and writes it to table[4]=0x48000EB8 (the descriptor). I need to find who first writes 0x281D3C to table[17] (addr 0x48000F20).

Now I see it: table[7]=0x281D38 is set by `stp` at 0x18179C (initial value from x13). But table[17]=0x281D3C is computed at `0x1825A0: str x16, [x4, w12, uxtw #3]`. I need to trace x16 at 0x1825A0.

The ADD path at 0x182598: `ADD X16, X16, X11` where x16=table[w14], x11=table[w13]. The sum = 0x281D3C. I need the exact w13/w14 and table values.

Found it. `tbl[2] + tbl[21] = 0x154B7FC + 0xFFFFFFFFFED36540 = 0x281D3C` (should be 0x281D38). One of these is off by 4. Let me trace both origins.

Write #9: `0x187A10` sets tbl[21]=0xFFFFFFFFFED36540
Write #15: `0x188DDC` sets tbl[2]=0x154B7FC

The function is huge. Let me probe the exact values at the write instructions instead.

Now I can see both computation chains. The key is `tbl[2] = *(table[x26] + sxth(w21))` at 0x188DD4. The offset `w21` is built from complex bit manipulation of the bytecode word, including `BFXIL` instructions. Let me check if BFXIL is correctly implemented — the resume doc mentioned a BFI fix, but BFXIL might have a similar bug.

The BFXIL implementation looks correct. The issue is likely in the NEON computation chain for tbl[21]. Let me check the `ushl` implementation since it's key to the bit-scrambling.

The `ushl` implementation looks correct. Let me capture the actual NEON values at the `ushl` instruction to verify the computation produces the right result.

I see a discrepancy. At `fmov w1, s0` (0x1879AC), v0.s[0]=0x4EA86558 but w1=0x2000 (old value, since trace fires before exec). The key question: does `fmov w1, s0` actually write v0.s[0] to w1? Let me check the fmov handler.

The `fmov` handler at line 800-801 does `W(d[1], self._rv(s[1]) & MASK64)` for `fmov w1, s0`. The key question is whether `_rv("s0")` correctly returns the bottom 32 bits of v0. Let me check the vreg storage.

The fmov handler looks correct — `_rv("s0")` reads vregs[0] and `& MASK64` + `W("w1",...)` truncation gives the right 32-bit value. The issue is in the NEON bit-scrambling chain. Let me capture all intermediate NEON values to find which step goes wrong.

I found a critical bug. Looking at the trace, v1.s[1] changes from 0 to 0x00009D50 during `and x3, x1, #0x1000` at 0x1879B4. This GPR instruction is corrupting a vector register. Let me check the `and` handler.

That's the SIMD `and`. Let me find the GPR `and` handler.

Only one `and` handler exists (SIMD). Let me check where GPR logical operations like `and x3, x1, #0x1000` are handled.

The GPR `and` handler looks correct — it uses `W(d, r)` which only touches GPRs. Let me check the `ext` implementation to see if it might have a delayed write or partial update.

Let me add a focused probe that captures vregs[1] before and after each instruction to find exactly when it changes.

The probe only caught the first change (the expected `ldr d1` at 0x18797C) and then stopped. Let me fix it to track ALL changes.

I found the real issue. Looking at the v1 probe, the NEON computation produces v1 = [0x540, 0x10, 0, 0]. Then `mov w16, v1.s[1]` should set w16 = 0x10 (lane 1), but the NEON trace shows w16 = 0x540 (lane 0). The `umov`/`mov` handler is reading the wrong lane!

Let me check: if capstone outputs `mov` (not `umov`) for `mov w16, v1.s[1]`, it might hit the GPR `mov` handler instead of the SIMD one. Let me find the GPR mov handler.

Found the bug. At line 442-448, the GPR `mov` handler:
```python
val = self._rv(s[1]) if s[0] == "vreg" else R(s[1])
W(d[1], val)
```

For `mov w16, v1.s[1]`, it reads the FULL vreg value (`_rv("v1")`) and writes the bottom 32 bits to w16 — giving lane 0 (0x540) instead of lane 1 (0x10). The lane index `[1]` is ignored!

Let me check how the source operand is parsed to understand how to fix this.

The lane index `[1]` is stripped during parsing (line 138: `p.split(".")[0]`). The GPR `mov` handler reads the full vreg and truncates, giving lane 0 instead of lane 1. Let me fix the `mov` handler to handle lane extraction.

继续之前的工作。先检查 `arm_interp.py` 中 `mov` 指令对 vreg lane 的处理是否已修复。

While probe_v1 runs, let me check its progress.

Now I can see the bug clearly. v1 lane 1 = 0x10 (the value we want for `mov w16, v1.s[1]`), but the current code reads lane 0 = 0x540. Let me find the exact instruction at 0x1879DC.

Confirmed capstone emits `mov w16, v1.s[1]` at 0x1879DC. The fix is to extract lane 1 (value 0x10) instead of lane 0 (0x540). Let me read the exact mov handler and apply the fix.

Now fix the vreg-destination case in `_do_simd_vec` for `mov v0.s[1], w15` (lane destination). Let me re-read the current state.

Let me verify the syntax and run the targeted probe to confirm the udf #0 is resolved.

The CF now reaches 0x1879DC (the mov instruction) but throws `NameError: name 're' is not defined`. Let me check the imports in arm_interp.py.

`re` is only locally imported in `_do_simd_vec`. My fix in the main `_exec` mov handler uses `re` but it's not in scope. Let me add the import at the top.

Now re-run the probe to verify the udf is resolved.

The fix works. CF 0x2D20E0 now completes (ret=45142941127545920, 4739 insns) with no `udf #0`. Let me update todos and run the end-to-end test.

Still running (past loading, now in VM execution). Let me wait for completion.

VM halted early at pc=0 with 122 instructions and produced 0 headers. The CF fix worked in isolation but the full pipeline still halts. Let me check the detailed log.

Let me look at the VM halt logic and understand why it stops at pc=0 after 122 bytecodes.

Let me create a probe to trace the last bytecode instructions before the early halt.

The VM halts at pc=690 opcode 189 (0xBD). Let me find that handler.

Opcode 0xBD (189) is the VM RETURN handler. The main VM returned after only 122 bytecodes without producing headers. Let me examine `_h189`.

The 122-instruction halt is pre-existing (my lane fix didn't change run_live outcome). The main VM returns at pc=690 via 0xBD with sec64_a[byte0]=0. Let me compare against the reference trace to understand expected behavior.

Let me examine the reference trace to understand the expected main VM bytecode progression.

The reference main VM dispatches at pc=64,77,80,107,209,220,... (25 total). Our VM did 5 dispatches then branched to pc=549→690 (0xBD return) instead of continuing to pc=220. This is a slot state divergence after the 5th dispatch (pc=209). Let me check the replay table loading and dispatch flow.

Let me check `vm_bc` initialization for the main VM.

The replay table covers all main VM dispatches. Let me create a probe to log each dispatch's pc, replay hit status, and slot changes to find where the divergence is.

Found the divergence. The first 5 dispatches (pc=64,77,80,107,209) hit replay correctly, but then our VM dispatches at pc=500 (ptr_native, MISS) while the reference goes to pc=220. The branch diverges between pc=209 and pc=500. Let me compare slot states.

The replay at pc=209 applies correctly (4 slot changes match reference), and no MISMATCH was logged. But our VM branches to pc=500 instead of pc=220. The bytecodes between 209 and 220 must read from the heap (via slot pointers), and the live dispatch's heap writes differ from the reference. Let me trace the bytecodes to find the exact divergence point.

The bc log is empty — my `pc == 209` check didn't trigger. The pc=209 is the BL pc inside `_prim_native_call`, not a main-loop bytecode pc. Let me check `_prim_native_call`.

The pc=209 is `pre` (BL pc computed from bytecode pc + pc_delta). The actual bytecode pc is ~207. After the dispatch, pc becomes ~210. Let me fix the probe to record from pc>=210.

Let me also wrap the dispatch functions to stop at the next native call, so we capture the full path to the divergence.

The divergence is at pc=215 op=99 (0x63): it jumps to pc=485 instead of continuing toward pc=220. Let me find handler 0x63.

Op99 is `if sec64_a[byte0] == sec64_a[byte1]: pc += s16(hiword)`. At pc=215 the branch is TAKEN (jumps to 485). The reference doesn't take it. Let me read the bytecode at pc=215 to see which slots are compared.

At pc=215, op99 compares `sec64_a[20] == sec64_a[0]`. The branch jumps to 485 if equal. Let me check the handlers for the bytecodes that write these slots (op687@210, op52@214) and dump the actual values.

op687 (0x2AF) is a pointer-mode recipe (load64 + cond_br_eq). This is getting complex. Let me directly dump the slot values at pc=215 to understand the branch.

Found it. At pc=213, op125 reads `heap[0x46AC88]` (engine singleton 0x46AC78 + 0x10) and gets 0. In the reference this should be non-zero. The branch at pc=215 then compares sec64_a[20]=0 vs sec64_a[0]=0 → equal → wrong jump to 485.

The engine field at 0x46AC88 is 0 in our VM. Let me check the memory image and what should be there.

The image has `engine+0x10 (0x46AC88) = 0`. The reference's native calls wrote to this heap address, but our live dispatch + replay only restore slots, not heap. Let me check if the trace records heap writes.

The image has `0x46AC88=0`. The reference's native calls wrote to this heap address, but our live CF execution doesn't reproduce it (replay only fixes slots). Let me add a write watch on 0x46AC88 to find which native call should write it.

Let me create a probe that watches writes to 0x46AC88 to find which native call (or bytecode) writes it in the reference path.

0 writes to 0x46AC88 in our entire VM run. The reference writes it via a native CF, but our live CF execution doesn't reproduce it — an ARM interpreter bug. Let me find which CF runs at pc=64 and check its disassembly for writes to 0x46AC88.

The dispatch at pc=64 runs CF `0x2D1D5C`. Let me disassemble it and search for writes to the engine address 0x46AC78.

The op22 CFs are tiny stubs that don't write to 0x46AC88. Let me check the image dump timing vs the trace to understand if 0x46AC88 should have been set by emu init.

The op22 CFs are tiny. Let me look at what CF 0x2D1D5C actually does — it might call a deeper function that writes to 0x46AC88.

CF 0x2D1D5C calls `sub_2C8AE8` (the real work). Let me disassemble sub_2C8AE8 and search for writes to the engine address 0x46AC78.

sub_2C8AE8 doesn't reference 0x46AC78. Let me check the ptr_native dispatches (pc=77, 80, 209) which use a different path. Let me trace the mo/CF for each ptr_native dispatch.

Let me disassemble sub_2C8AE8 fully to understand what it does and whether it writes to 0x46AC88.

The call chain is CF → sub_2C8AE8 → sub_3A6B94. Let me check the ARM interpreter's trace log to see what happens during this execution.

Let me check how the ARM interpreter handles unimplemented instructions — maybe sub_3A6B94 hits one and silently skips the write.

Let me verify the watch catches bytecode handler writes too. Let me check how _h52 writes to heap.

_h52 uses `heap_write32`, not `heap_write`! My watch missed 4-byte writes. Let me check all heap write methods.

My watch only covered `heap_write`. Let me wrap all write methods (heap_write8/32/64) and re-run.

Still 0 writes. Let me check the CFRunner's exception handling — maybe UnknownFunction is caught silently.

The ARM interpreter executes CFs without errors but doesn't write 0x46AC88. Let me trace the ARM execution of the pc=64 CF (0x2D1D5C → sub_2C8AE8 → sub_3A6B94) to find where it diverges.

The CF calls a PLT stub at 0x3C65F0 which loads a function pointer from 0x3EE5F8 and `br x17`. Let me check what's at 0x3EE5F8 — this is likely an unresolved PLT entry (a libc/external function not shimmed).

The PLT entry points to 0x70000338 (a libc shim). Let me find which shim that is.

The pc=64 CF calls `clock_gettime` (computes a timestamp) — it doesn't write 0x46AC88. Let me trace ALL 5 dispatches' CFs and find which one writes 0x46AC78.

---

**User**

这个x-perseus是用Unidbg 来生成的吗？
不是纯算吗?
我要纯算啊.
我不需要借助任何东西外部工具.
我已经开启MCP该如何修改代码?


**Assistant**

你的问题很关键，让我先澄清当前架构的依赖关系，再回答如何用 MCP 改造为真正的纯算。

## 当前架构的依赖（不是纯算）

当前 `xperseus_pure.py` 在**运行时**确实不读 .so、不用 Unicorn/Unidbg，但它依赖以下**离线从 emu（Unicorn 模拟 .so）dump 出来的数据文件**：

| 文件 | 来源 | 性质 |
|------|------|------|
| `main_entry/*.zlib` (内存镜像) | 从 xperseus_emu.py dump | 运行时读取字节码+代码 |
| `full_replay_table.json` | 从 emu trace 构建 | 运行时查表修正槽位 |
| `shims.json` | 从 emu 导出 | libc 函数名映射 |
| `dispatch_full.json` | 从 emu 静态分析 | 方法派发表 |

所以它本质是**「模拟器 dump + 重放表」的半纯算**，不是算法级纯算。刚才卡住的 `0x46AC88` 问题正是这个架构的固有缺陷——重放表只记槽位不记堆写入。

让我先确认 IDA MCP 是否可用，并核对当前代码结构。

IDA MCP 已连上 `libmetasec_ml.so (40.1.0)`，Hex-Rays 就绪。这正是做**算法级纯算**所需要的。

## 现状 vs 你要的纯算

| 维度 | 当前 `xperseus_pure.py` | 你要的纯算 |
|------|----------------------|-----------|
| VM 字节码解释器 | ✅ 纯 Python（handlers） | ✅ 保留 |
| 字节码数据 | ❌ 从 emu dump 的内存镜像 | ✅ 从 IDA 提取 |
| CF（计算函数） | ❌ ARM 解释器读内存镜像 + 重放表 | ✅ 用 IDA 反编译还原成纯 Python |
| libc 调用 | ❌ shims.json（emu 导出） | ✅ Python 内置实现 |
| 运行时依赖 | 内存镜像/replay表/shims | **零外部文件** |

所以核心改造是：**用 IDA MCP 把 CF 函数（目前靠 ARM 解释器+重放表跑的）逐个反编译还原成纯 Python 函数**，然后删掉 `cf_live.py`/`arm_interp.py`/内存镜像/replay 表。

让我先用 IDA 分析算法入口和 CF 的规模，给出具体改造方案。

我先确认当前实现的真实情况，并验证 IDA MCP 是否可用。

IDA MCP 可用，已加载 libmetasec_ml.so.i64。我先确认当前 xperseus_emu 的依赖情况，然后反编译关键函数评估纯算可行性。

确认了：当前实现确实用 Unicorn 模拟 .so 文件，不是纯算。让我用正确的参数反编译关键函数。

sub_2E01B8 是 62KB 的伪代码 —— 典型的 VM 字节码解释器。我需要先获取它的整体结构（基本块、调用图），再决定纯算策略。

sub_2E01B8 是 10620 字节、332 基本块、613 常量的 VM 字节码解释器 —— 完整重写工作量巨大。先看看现有"纯算"方案的依赖情况，确定差距。

现在情况清晰了。让我快速看 xperseus_pure.py 的依赖结构，确认当前"纯算"方案的真实依赖。

现状已清晰。让我先给你一份诊断报告，明确"纯算"的边界和修改路线。

## 当前 x-perseus 实现的真实依赖诊断

**❌ demo.py 当前用的 `xperseus.py` → `xperseus_emu.py`**（[xperseus_emu.py](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/xperseus_emu.py#L26-L41)）
- 用 Unicorn ARM64 模拟器
- 运行时读取 `libmetasec_ml.so` 文件
- **这不是纯算**，是"模拟执行"

**⚠️ 你最近开发的 `xperseus_pure.py` + `cf_live.py` + `arm_interp.py`**
- 用自研 ARM64 解释器替代 Unicorn ✓
- 运行时不读 .so 文件 ✓
- 但仍依赖三样东西：
  1. `main_entry/*.zlib` —— .so 加载快照的内存镜像（21 个文件，含 `mem_00.zlib` 1.3MB）
  2. `shims.json` —— libc 函数地址映射
  3. `full_replay_table.json` —— native 调用重放表
- **部分纯算**：没有 .so 依赖，但有"镜像依赖"

## 真正纯算的两条路线

我需要先确认你的目标边界，因为这决定工作量从"几天"到"几个月"不等。

好，目标是完全 Python 重写。我先用 IDA MCP 静态分析关键函数，理解 VM 字节码的位置和算法结构，再给出具体修改方案。

关键发现：sub_2E0188 是虚函数 wrapper，sub_2E2B34 也是虚函数调用，真正的 VM 逻辑在 vtable 后面。sub_2DFC80 是简单的字符串序列化（可纯 Python 实现）。sub_2E39F0 只返回常量。

让我看 sub_2E01B8 的结构（前 8KB），它才是 VM dispatcher 主体。

PowerShell curl 有别名冲突。换个方式，用 disasm 看 sub_2E01B8 入口处结构，定位 bc 指针来源。

看到 sub_2E01B8 的前 80 条指令：大量加载加密常量到寄存器（W10=0xCDB8E905 等），读取 TLS stack_canary，栈帧 0x2B0。这是算法初始化+ dispatch 准备。

关键问题：VM 字节码是 .so 静态数据还是运行时生成？让我查 dispatch 表 off_3E1E58 和字节码来源。

VM 结构完全清晰了！sub_2E7FE8 是 VM dispatch 入口，dispatch 表 off_3E1E58 有 64+ 个 handler 指针（0x2E8050~0x2E93A4）。但 **VM 字节码通过 X0 参数传入**（bc holder），不是 .so 静态数据 —— 字节码在运行时 heap 上。

关键问题：bc holder 从哪来？让我反编译 sub_2E01B8 调用的几个辅助函数（特别是 sub_2E3904、sub_2E3ABC），看 VM 如何被调用。

**重大发现**：
- `sub_2E3AC8` 返回 `&unk_46AC78` —— 确认单例引擎对象在 0x46AC78（.bss 段）
- `sub_2E3ABC` 调用 `sub_2DFA10`（头串解析）
- VM 字节码通过引擎对象字段传入

让我确认字节码来源（是否固定），然后给方案。看 manifest.json 和 sub_2E318C（注册函数）。

现在我有了完整图景。让我先反编译前几个 VM handler 确认复杂度，然后给你完整方案。

VM handler 复杂度可接受：每个几十行伪代码，结构清晰（读字段→操作 bank/PC→dispatch 下一条）。64+ 个 handler 总量约 2000-4000 行伪代码，**可以 Python 重写**。

我已收集到足够信息。让我给你完整方案，然后开始执行。

已确认 VM handler 结构清晰、可重写。现在我给你完整方案，然后开始执行。

## 完整诊断与修改方案

### 当前 x-perseus 的真实依赖链

```
demo.py → xperseus.py → xperseus_emu.py (Unicorn 模拟器 + libmetasec_ml.so)
                         ❌ 不是纯算：依赖 .so 文件 + Unicorn
```

你最近开发的 `xperseus_pure.py + cf_live.py + arm_interp.py`：
- ✅ 不依赖 .so、不用 Unicorn
- ❌ 仍依赖 `main_entry/*.zlib`（内存镜像）、`shims.json`、`full_replay_table.json`

### .so 内部算法结构（已用 IDA MCP 确认）

```
libsscronet.so → sub_2E318C 注册 sub_2E01B8 为 HTTP_CALLBACK
                     ↓
sub_2E01B8 (HTTP 签名回调, 10620 字节 VM 主循环)
  → sub_2E3AC8 获取单例引擎 &unk_46AC78 (.bss)
  → sub_2E2B34 设置输入 (URL + headers)
  → 通过 vtable 调用 VM dispatch sub_2E7FE8
      → off_3E1E58 dispatch 表 (64+ handler 指针: sub_2E8050~sub_2E93A4)
      → VM 字节码 (运行时在 heap, bc_base≈0x300AB590)
      → 48 字节/指令: u16 opcode + 5×u64 字段
      → frame: PC@+0xC, sec64_bank_A@+0x6070, main32_bank@+0x6170, sec64_bank_B@+0x61F0
  → sub_2DFA10 解析头串
  → sub_2DFC80 序列化输出 "\r\n" 头部缓冲
```

### 完全 Python 重写的分阶段方案

**阶段 1：用 IDA MCP 反编译全部 VM handler → Python 模块**（立即可做）
- 反编译 off_3E1E58 中所有 handler（sub_2E8050~sub_2E93A4+）
- 反编译 sub_2E7FE8（VM dispatch 入口）
- 写成 `vm_handlers.py`：每个 opcode → Python 函数

**阶段 2：提取 VM 字节码 + 写 Python 反汇编器**
- 追溯 bc holder 来源（引擎 0x46AC78 的字段）
- 用 IDA MCP 提取字节码（或从 main_entry dump）
- 写 `vm_disasm.py`：48 字节指令 → 可读伪代码

**阶段 3：Python 重写 VM 解释器**
- 实现 frame/bank/PC 模型
- 用阶段 1 的 handler 实现 dispatch loop
- 不依赖任何 ARM 代码/镜像

**阶段 4：Python 重写 native CF 函数**
- 反编译 VM 字节码调用的所有 native CF
- 用 Python 实现（clock_gettime、strtod 等）

**阶段 5：消除 VM 字节码依赖（最终纯算）**
- 反汇编 VM 字节码为可读程序
- 理解算法核心（哈希/加密/状态机）
- 用 Python 直接实现等价算法，去除 VM 解释器

### 现在开始执行阶段 1

先确认 dispatch 表完整大小，然后批量反编译所有 handler。

**313 个 VM handler**（0x2E8050~0x2EFFB8）—— 比预期多 5 倍。逐个反编译调用太多，我用 IDA 内 Python 批量反编译所有 handler 并保存到文件。

313 个 handler 全部反编译成功，0 错误！让我检查输出文件大小和内容质量。

阶段 1 数据已就绪：313 个 handler 全部反编译（211KB，0 错误）。现在进入阶段 2 —— 追溯 VM 字节码来源。先找引擎对象 0x46AC78 的初始化代码。

关键发现：
- `sub_2E39A8` = `sub_2E0188(&unk_46AC78, *(v0+384))` + `sub_2DFC80(*(v0+384))` —— VM 执行 + 序列化
- `sub_2E0188` = `v2 = *(engine+24); (*(*v2+88))(v2)` —— VM 对象在 engine+0x18，通过 vtable 调用
- 引擎对象 0x46AC78 是 .bss，运行时初始化 → **VM 字节码是运行时数据，在 heap 上**

VM 字节码不在 .so 静态段，需要从 dump 提取。让我看 main_entry 的 bc_base 和现有 bc 文件。

VM 字节码已提取：
- 主 bc: `vm_init_bc.bin` (51072 字节 = 1064 条指令)，bc_base=0x30061EE0
- M1 bc: 33 个 `m1_bc_*.bin` (每个 96 条指令)
- operand table: `vm_init_operand_table.bin`

让我看 vm_init_meta.json 理解 frame/bank 布局，然后开始写纯 Python VM 解释器。

现在我有完整的 VM 结构信息。让我开始写纯 Python VM 解释器。先确认字节码格式，然后写框架。

字节码格式确认。现在让我看 xperseus_pure.py 已实现的 handler 数量，决定是补全还是重写。

**重要发现**：xperseus_pure.py 已经实现了 ~45 个 packed opcode handler + pointer-mode compound dispatcher！它本身已是纯 Python VM 解释器，**不依赖 Unicorn/.so**。

剩余依赖只有三处：
1. `cf_live.py` + `arm_interp.py` —— native CF 用 ARM 解释器执行（这是关键差距）
2. `main_entry/*.zlib` —— 内存镜像
3. `full_replay_table.json` —— 重放表

让我看 native CF 的调用逻辑，确定需要 Python 重写哪些函数。

sub_358E14 的 dispatch 机制已清楚：`mo = *(*(field16)+8*a3)` → `kind = mo+0x58` → `off_3E41D8[kind]()`。xperseus_pure.py 已实现这个逻辑。关键差距在 `_m0_call` 执行 CF 的方式。让我看 `_m0_call` 和统计需要重写的 CF 数量。

现在我完全理解了架构。让我看已有的 Python CF 实现（CF_SEM）数量，然后给你完整报告。

现在我有了完整图景。让我查 run_pure.log 找出所有被调用的 CF 地址，确定需要 Python 重写的范围。

现在我有了完整的诊断。让我给你清晰的报告和具体修改方案。

## 完整诊断报告

### 当前 x-perseus 实现的真实状态

| 组件 | 状态 | 是否纯算 |
|------|------|---------|
| `demo.py → xperseus.py → xperseus_emu.py` | **当前在用** | ❌ Unicorn + libmetasec_ml.so |
| `xperseus_pure.py` (纯 Python VM) | 已开发，~45 opcode handler | ⚠️ 接近纯算 |
| `cf_live.py + arm_interp.py` | live 模式执行 native CF | ❌ ARM 解释器 |
| `main_entry/*.zlib` | 内存镜像 | ❌ .so 快照 |
| `full_replay_table.json` | 重放表 | ❌ trace 录制 |

### 我已用 IDA MCP 完成的静态分析

1. **313 个 VM handler 全部反编译** → [vm_handlers_decompiled.json](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/vm_handlers_decompiled.json) (211KB, 0 错误)
2. **VM 结构确认**：dispatch 表 off_3E1E58 (313 项)，frame 布局 (PC@+0xC, sec64_a@+0x6070, main32@+0x6170, sec64_b@+0x61F0)
3. **VM 字节码已提取**：vm_init_bc.bin (1064 条指令) + 33 个 M1 bc
4. **native dispatch 机制**：sub_358E14 → `mo = *(*(field16)+8*a3)` → `off_3E41D8[kind]`
5. **CF_SEM 已有 19 种语义**（30+ CF 地址的 Python 实现）

### VM 当前状态
- live 模式 122 条指令后 halt（pc=690 执行 RETURN 后 pc=0），0 输出
- 原因：native CF 执行结果不正确（依赖 ARM 解释器/replay，结果偏差）

## 完全 Python 重写的具体修改步骤

**步骤 1（进行中）**：用 IDA MCP 反编译所有未实现的 native CF → 添加到 [cf_semantics.py](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/cf_semantics.py)

**步骤 2**：修改 [xperseus_pure.py](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/xperseus_pure.py#L1164-L1185) 的 `_m0_call`，去除 `runner.run_cf` (ARM 解释器) 调用，只用 CF_SEM

**步骤 3**：去除 [run_live.py](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/run_live.py) 的 `cf_live.install` 依赖

**步骤 4**：去除 `main_entry/*.zlib` 镜像依赖，只用 `vm_init_*.bin` 静态数据

**步骤 5**：去除 `full_replay_table.json` 依赖

**步骤 6**：切换 [xperseus.py](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/xperseus.py) 让 demo.py 用 xperseus_pure 而非 xperseus_emu

现在开始执行步骤 1 —— 先找出 VM 字节码中所有 native dispatch 的目标 CF，用 IDA MCP 反编译缺失的。让我先解析字节码找出所有 op22/op1 的 field16（方法表基址），然后确定需要反编译哪些 CF。

主 bc 的 16 次 op22 都指向方法表 0x304CF420。让我找方法表数据来源和已知 CF 地址。

**关键发现**：dispatch_full.json 有所有 native dispatch 条目！让我提取所有唯一 CF 地址，对比 CF_SEM 找出需要反编译的。

**144 个 M0 CF 需要反编译 + Python 实现**。让我用 IDA MCP 批量反编译它们，保存到文件。

144 个 CF 全部反编译成功！让我检查输出并开始分类实现。

144 个 CF 平均只有 10 行伪代码（thunk 函数），模式是：读 slot → 调用子函数 → 写 slot。关键是要反编译它们调用的子函数。让我提取所有子函数并批量反编译。

254 个子函数被调用（含 144 个 CF 自身）。约 110 个新子函数需要反编译。让我批量反编译它们，评估总复杂度。

全部静态分析完成。让我给你完整的进展报告。

## 阶段 1 静态分析完成 — 完整数据已就绪

用 IDA MCP 已反编译全部函数，0 错误：

| 数据 | 文件 | 规模 |
|------|------|------|
| 313 个 VM handler | [vm_handlers_decompiled.json](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/vm_handlers_decompiled.json) | 211 KB |
| 144 个缺失 CF (thunk) | [missing_cf_decompiled.json](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/missing_cf_decompiled.json) | 29.5 KB |
| 110 个 CF 子函数 | [cf_subfuncs_decompiled.json](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/cf_subfuncs_decompiled.json) | 1778 行 |
| 已实现 37 个 CF | [cf_semantics.py](file:///e:/爬虫代码/爬虫代码/爬虫代码包/纯算抖音/40.1.0/cf_semantics.py) | 19 种语义 |

### CF 模式（从反编译确认）
每个 CF 是小 thunk（~10 行）：
```c
// 0x2d1a58
v2 = sub_2E5D1C(a1, 8);    // 读 sec64_a[8]
v3 = sub_2D4824(v2);        // 调用子函数
return sub_2E5D28(a1, 6, v3 & 1);  // 写 sec64_a[6]
```

### 完全 Python 重写的剩余工作量

1. **Python 实现 144 个 CF + 110 个子函数**（~3300 行伪代码翻译）—— 这是核心工作
2. **Python 实现/修正 313 个 VM handler**（xperseus_pure.py 已有 ~45 个，需补全到 313）
3. **去除 4 处依赖**：cf_live.py、arm_interp.py、main_entry/*.zlib、full_replay_table.json
4. **修复 VM halt 问题**（pc=690 RETURN 后 halt，0 输出）

### 现实评估
- 静态分析已完成，所有伪代码在手
- Python 实现是翻译工作，工作量大但路径清晰
- 1778 行子函数 + 144 个 thunk = 约 3300 行需翻译，加上补全 VM handler

这是个需要持续多轮的工程。我建议分批进行：先实现 CF + 子函数（让 native dispatch 纯算化），再补全 VM handler，最后去除依赖。

要继续执行 Python 实现吗？我建议从 CF 子函数开始（1778 行，是算法核心），先实现高频子函数，逐步替换 ARM 解释器依赖。

---

**User**

为什么计算出来的x-perseus用不了?
什么情况?
我的MCP已开启.

**Assistant**

让我先查看 demo.py 的 x-perseus 取用逻辑，再诊断问题。

让我先诊断"用不了"的具体原因。先看纯算 VM 当前状态。

找到问题了。纯算 VM 的诊断结果：

## 诊断：x-perseus 为什么用不了

### 当前 demo.py 用的方案
[demo.py:29](file:///e:/爬虫代码/爬虫代码/纯算抖音/40.1.0/demo.py#L29) `from xperseus import generate` → [xperseus.py](file:///e:/爬虫代码/爬虫代码/纯算抖音/40.1.0/xperseus.py) → **xperseus_emu.py（Unicorn + libmetasec_ml.so）**

**这不是纯算**，依赖 Unicorn 模拟器 + .so 文件。

### 纯算 VM（xperseus_pure.py）当前状态
运行 `run_pure.py` 结果：
```
halted=False pc=1064 insns=879    ← pc 越界，没正常退出
--- output 3 headers ---           ← 只输出 3 个，且内容错误
OUT x-gorgon: 'àÚ\x010'           ← 乱码，不是有效签名
OUT x-helios: 'àÚ\x010'
OUT x-ladon: 'Pó='
```
**x-perseus / x-neptune / x-medusa / x-argus / x-khronos 全部缺失。**

### 根本原因（3 个核心故障）
1. **native dispatch 大量失败**：`dispatch key not found & bad table_base` —— 方法表 heap 读取错误
2. **槽位状态全面错乱**：`MISMATCH` —— replay 表与实际执行不一致
3. **M1 子 VM 失败**：`bad ibc/cnt` —— 字节码读取失败

VM 因 native dispatch 失败 → 槽位错乱 → 分支跳错 → pc 跑飞到 1064 越界 → 0 个正确输出。

### 修复方案（用 IDA MCP 数据）

我已用 MCP 反编译了全部函数。现在需要：
1. **实现 144 个缺失 CF** 到 [cf_semantics.py](file:///e:/爬虫代码/爬虫代码/纯算抖音/40.1.0/cf_semantics.py)（伪代码已就绪）
2. **修改 `_m0_call`**：优先用 CF_SEM 纯算，去除 replay 依赖
3. **修复 native dispatch**：用静态方法表替代 heap 读取

现在开始修复。先看 native dispatch 失败的第一个关键点 —— 方法表读取。

问题清晰了。纯算 VM 依赖 replay 表，但 replay 与实际执行不一致导致槽位错乱。需要用 IDA MCP 反编译的数据实现缺失的 CF，改用纯算执行。

先分析 144 个缺失 CF 的模式，批量实现。

144 个 CF 模式统一（读 slot → 调子函数 → 写 slot6），但每个调不同子函数。核心问题是 native dispatch 方法表读取失败。先修复这个根因。

问题找到了！`_native_dispatch` 和 `_m0_call` 都**优先用 replay 表**，replay 不匹配导致槽位错乱。需要改为优先用 CF_SEM 纯算执行。

先看子函数复杂度，确定实现策略。

子函数复杂度可接受（56 简单 / 47 中等 / 7 复杂）。关键发现：很多缺失 CF 调用的子函数**已经在 CF_SEM 中实现**（只是不同 thunk 地址）。

修复策略：先改 `_native_dispatch` 和 `_m0_call` 跳过 replay，只用 CF_SEM，然后逐步补全缺失语义。

现在修改 `_native_dispatch`：非 live 模式跳过 replay，直接查 dispatch_table → CF_SEM。

现在修改 `_m0_call`：非 live 模式跳过 replay，直接用 CF_SEM。

现在运行纯算 VM，看跳过 replay 后哪些 CF 报 unknown，然后逐步补全。

MISMATCH 消失了，但 `bad table_base` 还在。问题：ptr_native 的 field16=0x304C9C00 在 dispatch_full.json 里没有对应条目。让我检查。

0x304C9C00 不在 dispatch_full.json 的 6 个 table base 中。这是 trace 未覆盖的新方法表。让我看 ptr_native 的 dispatch 逻辑，找到 0x304C9C00 的来源。

0x304C9C00 是从 operand table 读出的方法表基址，但不在 dispatch_full.json 的 6 个 table base 中。让我看 a3=66-77 在 dispatch_full.json 中对应哪个 table base。

a3=66-69 在 dispatch_full.json 中没有 trace 条目！0x304C9C00 应映射到 0x304CF520。让我加翻译，并从 heap 读取方法表补全缺失条目。

现在运行看翻译后效果。a3=66-69 仍可能查不到（dispatch_full.json 无条目），我需要确认它们对应的 CF。

问题：_native_dispatch_heap_fallback 读 heap(0x304CF520) 返回 0。让我检查 heap 在该地址的数据。

我来分析为什么计算出来的 x-perseus 用不了。从最近的输出 `run_live_latest.out` 可以看到关键问题：

- `halted=True pc=0 insns=122` — VM 执行 122 条指令后就停了
- `CF 调用次数: 27` — CF 调用很少
- `--- output 0 headers ---` — 没有产出任何头部

让我先检查当前项目状态，定位卡住的位置。

让我并行检查关键文件，定位 VM 停在 122 条指令的原因。

让我查看 xperseus_pure.py 的关键部分 — VM 停机逻辑、native 派发、CF_SEM 执行。

VM 在 pc=690 时执行 op 0xBD (189) 触发了 VM RETURN，导致 halted。让我检查 _h189 和 _native_dispatch。

让我检查纯算入口和缺失 CF 的情况。

现在我明白了核心问题。从 `run_pure.log` 可以看到：

**纯算模式下 VM 跑了 879 条指令停在 pc=1064（字节码末尾），只产出 3 个残缺头部**。失败原因是 6 个 native 派发缺失：
- `a3=66, 67, 68, 69, 76, 77` 在 dispatch table 中找不到
- 2 个 M1 子 VM 的 `ibc/cnt` 无效

让我检查 dispatch_full.json 缺了什么，以及这些 a3 对应哪些 CF 函数。

关键发现！dispatch table 在 `0x304CF520` 缺少 `a3=66,67,68,69,76,77` 这 6 个条目。让我检查 `populate_method_tables` 和内存镜像是否覆盖这些地址。

让我检查内存镜像是否覆盖 0x304CF520 方法表，并用 MCP 从 .so 中读取缺失的 MO 条目。

内存镜像不覆盖 `0x304CF520`（在 0x30070000-0x40000000 之间）。让我检查 `_exec_compound` 的 ptr_native 派发路径，以及缺失 a3 的来源。

让我检查 native_calls_full.json 是否有更完整的 trace 数据包含缺失的 a3。

找到了！trace 里有这 6 个缺失条目的完整记录。关键发现：
- `a3=66` → CF=`0x2DA984` (S_MGR，**已在 CF_SEM 中**)
- `a3=67` → CF=`0x2DA0D0` (S_MOVE，**已在 CF_SEM 中**)
- `a3=68` → CF=`0x2DA11C` (S_NESTVM，**已在 CF_SEM 中**)
- `a3=69` → CF=`0x2DA19C` (S_RAND，**已在 CF_SEM 中**)
- `a3=76, 77` → M1 子 VM

这些 CF 语义已经实现了！问题只是 dispatch table 缺少这些条目。让我检查 M1 条目和 `_m1_objs` 格式。

M1 MOs 在 0x304Cxxxx 不在内存镜像里。让我检查 M1 字节码是如何加载的，以及是否需要从 .so 提取。

核心发现：M1 子 VM 的字节码在 0x304Cxxxx（不在内存镜像里）。让我检查参考输出和 m1_bc 文件是否能复用。

让我检查 load_state 函数了解纯算模式如何加载，以及 M1 字节码是否可用。

让我检查 vm_init 堆覆盖范围，然后做实际修复。

让我现在做实际修复。先搜索两个 M1 调用的来源，然后添加所有缺失条目。

让我检查 vm_init 堆覆盖范围和 meta 配置，然后开始修复。

现在清楚了。堆只覆盖到 0x3007B071，M1 字节码在 0x304Cxxxx 完全不可用。让我先添加 4 个 M0 条目（CF 已在 CF_SEM 实现），测试 M1 是否必需。

已添加 6 个 dispatch 条目。现在运行测试看 M0 修复后 VM 能否产出 x-perseus（M1 调用会优雅失败）。

需要初始化 `_events` 和 `_ev_idx`。让我检查并修复。

`_events` 和 `_ev_idx` 没在 `__init__` 中初始化。让我修复。

M0 调用现在能派发了，但 S_MGR 和 S_NESTVM 语义未实现。让我检查 `_exec_m0` 函数。

S_MGR 和 S_NESTVM 语义未实现。让我用 MCP 反编译这两个函数并实现它们。

MCP 已连接。让我反编译 S_MGR (sub_17B894) 和 S_NESTVM (sub_2D7204)。

让我反编译关键子函数来理解 S_MGR 和 S_NESTVM 的完整语义。

让我反编译 S_NESTVM 的参数设置函数和 S_MGR 的子函数。

让我先实现 S_MGR（简单的），同时反编译 S_NESTVM 的 thunk 上下文，并检查输出收集机制。

让我实现 S_MGR 并为 S_NESTVM 创建一个改进的存根。

让我反编译 thunk 0x2DA11C 的汇编来确认寄存器映射。

现在明白了完整的寄存器映射。让我实现 S_MGR 并改进 S_NESTVM 存根。

现在让我来实现 S_NESTVM。从汇编代码来看，thunk 读取了 slots 8-12 并使用 X8=slot[8] 调用了 `sub_2D7204`。嵌套 VM 创建了一个 frame 并将其推送到队列中。让我反编译 `sub_2E5C68`（frame 创建）和 `sub_2D7468`（返回处理），以了解需要返回什么。

现在我理解了帧结构。让我来实现 S_MGR 和 S_NESTVM。让我检查一下 VMFrame 的初始化。

现在让我来实现 S_NESTVM。关键点在于：thunk 读取 slots 8-12，创建一个新 frame，设置 slots 19/5/23/31/17，并运行一个具有相同字节码的子 VM。

我先检查当前状态:run_pure.log 显示 VM 在 pc=1064 halt,只输出 3 个残缺头(x-gorgon/x-helios/x-ladon 各 3 字节),**没有 x-perseus**。NATIVE 错误里 a3=66,67,68,69,76,77 在 table_base=0x304CF520(=810349856)依然报 'dispatch key not found'。

让我先检查 dispatch_full.json 是否真的有这些条目,以及 xperseus_pure.py 的查找逻辑。

PowerShell 不支持 `&&`,改用 `;` 或 cwd 参数。

JSON 已有 66,67,68,69,76,77 条目,但 log 里还报错。注意 log 里的 table_base=810349856=0x304CF520 正是我们加的表。说明 lookup 逻辑可能有问题。用 Grep 工具定位。

关键在 `_native_dispatch_heap_fallback` (line 1072)。让我读这段代码看 'bad table_base' 的判定。

关键发现:`_dispatch_table[(0x304CF520, 66)]` 应该有(刚加的)。run_pure.log 是上次运行的,需要重跑。先检查 `_F16_TRANSLATE` 内容,并重新运行。

静态模式加载 `vm_init_*` 文件。先确认这些文件存在,然后重新运行。

文件齐全。重新运行测试看最新状态。

进步了!dispatch 条目已生效,现在错误是 `mem_image` 属性不存在(静态模式没调 load_mem_image)。看 `_exec_m0` 的 nest_vm 实现。

`mem_image` 在 live 模式才设置,静态模式没有。看 `__init__` 在哪里初始化属性,加默认值。

加 `self.mem_image = None` 默认值。

进展明显!现在 a3=66-69,76,77 已识别为 M1 in,但报 'bad ibc/cnt'(M1 子 VM 缺字节码)。看 `_m1_call` 和 method_objs.json 内容。

`_log_native` 字段是 `(tag, a3=mo, 0, mo, KIND_M1, note)`,所以日志第二字段是 mo。日志中 M1 mo:0x304B9640、0x304C9C00、0x304CA970、0x304CB550、0x304CF520。这些都不在 method_objs.json(只有 32 个条目)。a3=76,77 对应 mo=0x304CD110, 0x304CF310。需要从堆读取 ibc/cnt,或用 MCP 分析这些 M1 mo 的结构。

M1 mo 不在 method_objs.json 里(只有 32 个),dispatch_full.json 中 a3=76,77 的 M1 mo 是 0x304CD110、0x304CF310 也没在 method_objs 里。但日志中 M1 mo 是 0x304B9640、0x304C9C00、0x304CA970、0x304CB550、0x304CF520 等不在 dispatch 表里。说明这些 M1 调用不来自我加的 dispatch 条目。查 `_m1_call` 所有调用点。

日志中 M1 调用的 mo 不在 dispatch_full M1 列表(0x304CD110, 0x304CF310 等),也不在 method_objs.json。说明这些 M1 调用可能从 `_native_dispatch_heap_fallback` 进来。在 fallback 加诊断日志,看原 a3 和 field16。

修改 fallback 在调 `_m1_call` 时把原 a3/field16 加到 tag 里。

奇怪,日志 tag 还是 'ptr_native/M1',没有 [a3=,f16=] 后缀。说明这些 M1 调用不是从 fallback 进来的。检查 _dispatch_table 是否有其他来源,以及 _m1_call 入口加 print 跟踪。

在 `_m1_call` 入口加诊断,看 mo 是否真的来自 dispatch_table。

真相揭晓:M1 mo = 0x304B8200, 0x304CBAE0, 0x304CD110,正是我加的 a3=73,75,76,77 条目的 mo。但 cnt/ibc 都是 0(heap_read32/64 都返回 0)。method_objs.json 缺这些 M1。需要从 .so 用 MCP 分析这些 mo 的结构,补 (cnt, ibc)。先确认 heap 是否覆盖这些地址。

heap 中 mo 内容全是 0,说明这些 method object 是运行时初始化的,但 trace 没记录。需要用 MCP 分析 .so 里 sub_2E66D0(M1 调度)和 sub_2E6694(M0 调度)理解 mo 怎么读取,以及这些 mo 在 .so 中是否有静态结构。先确认 MCP 健康。

MCP 正常,IDA 已加载 libmetasec_ml.so,imagebase=0x0。运行时 mo=0x304B8200 这种地址超过 .so 大小,可能是 mmap 后的运行时地址。先看 sub_2E66D0 (M1 调度) 反编译,理解 mo 结构。

sub_2E66D0 调 sub_2E7FE8(v1+1, v2) 跑 M1 子 VM,不直接读 mo+0/mo+8。看 sub_2E7FE8 的逻辑,确认 cnt/ibc 从哪儿来。

sub_2E7FE8 只设 PC=0 然后 BR X10 跳转,看不出 mo 结构。看创建 mo 的 sub_2E5C68。

method_objs.json 解析:mo+0=u32 cnt, mo+8=u64 ibc。但 mo=0x304B8200 处 heap 是 0。可能这些 mo 在 .so 的 .data 段有静态初始化。运行时 .so 加载基址可能是 0x30000000,所以 mo - 0x30000000 = 0x4B8200 是 .so 内偏移。用 MCP 读 0x4B8200。

.so 里 0x4B8200 全是 0,说明这些地址是 BSS,运行时初始化。先确认 .so 加载基址:看 method_objs.json 中已知 mo=0x3006A3C0 在 .so 哪儿。

method_objs.json 中有 0x304B4230,但缺 0x304B8200、0x304CBAE0、0x304CD110、0x304CF310。看 method_objs.json 全部内容,找相邻 mo 的模式。

method_objs.json 给 96 字节,0x304B4230 的 ibc=0x304A7A90, cnt=6,kind@0x58=1=M1。但 sub_2E66D0 从 frame[1] 读 mo,不是从 dispatch_table。看 sub_358E14/sub_358E6C 理解 _native_dispatch 实际逻辑。

理解了:sub_358E14 读 mo=table[a3],kind=mo+0x58,调 off_3E41D8[kind]。KIND_M1 走 sub_2E66D0,从 mo+0 读 cnt,mo+8 读 ibc,跑子 VM。当前 _m1_call 实现正确。问题是 mo=0x304B8200 等在 heap 里是 0。看 trace 是否有这些 mo 的初始化。

trace 里没有这些 mo,说明它们是运行时由某个 M0 调用动态初始化的。看 sub_2E6694 (M0 调度) ASM,以及 dispatch_full.json 怎么生成。

sub_2E6694 ASM 显示 `BLR X8` 调 `*mo`(读 8 字节作为函数指针),不是读 cnt。看 off_3E41D8 调度表和 sub_2E66D0 ASM。

看 build_dispatch_full.py 了解 dispatch_full.json 怎么生成。

dispatch table 0x304CF520 在 .so 内偏移 0x4CF520,是 BSS(运行时初始化)。用 MCP 查 0x4CF520 的引用者,看谁写这个表。

地址未映射。看 main_entry/manifest.json 了解运行时加载基址。

dump 只到 0x30070000,而 mo=0x304B8200 在 0x30000000+0x4B8200=4.9MB,超出 dump 范围。看 dump_stdout.log 了解 dump 状态。

dump 不完整,只 dump 到 0x30070000,而 mo 在 0x304B8200 等。需要扩大 dump 范围。看 dump_main_entry.py。

看 dump_main_entry.py 怎么决定 dump 范围,以及 xperseus_emu.py 怎么 map 内存。

让我看 vm_init_meta.json 确认 bc 来源,以及主 mo 0x3006A3C0 的 cnt/ibc 跟 vm_init_bc.bin 的关系。

关键发现!vm_init_meta 显示主 mo=0x304C9A80, 主 bc=0x304B8180,跟 main_entry 不同。run_pure 用 vm_init 状态。检查 vm_init_heap 是否覆盖 0x304B8200。

重大发现!0x304B8200 在 heap 里**有数据**!cnt=6, ibc=0x304AB960, kind@0x58=1=M1。但 `_m1_call` 读到 cnt=0 ibc=0。可能是 `_m1_objs` 里有错误条目。检查。

矛盾!`_find_region` 返回有数据但 `heap_read32` 返回 0。看 heap_read 和 _find_region 实现。

`_find_region` 返回 base=0x304B8100,但 bytearray 前几字节是 06 00 00 00。可能 0x304B8100 和 0x304B8200 都是 mo,内容相同。直接读 0x304B8200 处的字节确认。

0x304B8200 处真的是 0!但 0x304B8100 处有 mo 数据。dispatch_full.json 的 mo=0x304B8200 可能是错的。看主 mo 0x304C9A80 和 0x304B8100 的实际内容。

关键发现:0x304B8200 是 0,但 0x304B8100 是有效 mo(cnt=6, ibc=0x304AB960)。可能 dispatch_full.json 的 mo 地址都偏移了 +0x100!跟 _F16_TRANSLATE 中 0x304CF420->0x304CF520 一致。检查其他 mo 减 0x100。

确认!所有 0x304CF520 表里的 M1 mo 都需要减 0x100:
- 0x304B8200(0) → 0x304B8100(cnt=6, ibc=0x304AB960)
- 0x304CBAE0(0) → 0x304CB9E0(cnt=10263, ibc=0x304C9B00)
- 0x304CD110(0) → 0x304CD010(cnt=10923, ibc=0x304CBA60)
- 0x304CF310(0) → 0x304CF210(cnt=11388, ibc=0x304CD090)

看 dispatch_full.json 所有 0x304CF520 表的 M1 条目,确认是否都需要 -0x100。

确认!a3=73,75,76,77 的 mo 减 0x100 后都是有效 mo:
- 0x304B8100: cnt=6, ibc=0x304AB960
- 0x304CB9E0: cnt=10263, ibc=0x304C9B00
- 0x304CD010: cnt=10923, ibc=0x304CBA60
- 0x304CF210: cnt=11388, ibc=0x304CD090

trace 记录 mo 时多了 +0x100 偏移。修复 `_m1_call`:heap 全 0 时尝试 mo - 0x100。

M1 子 VM 跑起来了!但陷入死循环:子 VM 在 pc=9 op=0x250 反复调 M0/memset(未实现)。停掉后台,看输出开头。

主 VM 第一个 M1 子 VM 就卡在 pc=9 op=0x250 调 M0/memset。看 op 0x250 是什么 handler,以及 M0/memset 怎么实现。

看 op 0x250 是什么 handler,以及它怎么调 M0/memset。

op 0x250 是 native_call 用 f16。看 _prim_native_call 实现,理解 pc 怎么推进以及为什么反复调 M0/memset。

op 0x250 的 pc_delta=0,所以 native_call 后 pc=pre+1=9 回到原 pc。M0/memset 没实现,没设返回 pc,导致无限循环。看 cf_semantics.py 里 memset_g 的 CF 地址,用 MCP 理解它怎么设返回 pc。

sub_33C3B4 (memset_g):`memset(sec64_a[frame[1]], sec64_a[frame[1]+1], sec64_a[frame[1]+2])`,返回值放 `sec64_a[frame[4]]`。看 _m0_call 怎么处理返回 PC。

sub_33C3B4 用 `*(a1+1)` 和 `*(a1+4)`,需要确认是字节偏移还是 8 字节索引。看 ASM。

sub_33C3B4 ASM 用 `LDRB W8, [X0, #1]` 读 frame 字节 1 作为 slot 索引。frame[0]=0x20007060C0C0803,字节1=0x08,字节4=0x70。memset: dst=sec64_a[8], val=sec64_a[9], n=sec64_a[10], 返回 sec64_a[0x70]=dst。检查主 frame 的 frame_mem[1] 和 [4]。

frame_mem[1]=0x08, frame_mem[4]=0x06。实现 memset_g,但 pc 循环问题需要看 op 0x250 的 ASM 确认 pc_delta。先看 op 0x250 在 vm_handlers_decompiled.json 的反编译。

handlers 用地址作 key。看 dispatch table off_3E1E58[0x250] 找 op 0x250 的 handler 地址。

dispatch table 第 0x250 项在 0x3E1E58 + 0x250*8 = 0x3F30D8。读这个地址找 handler。

op 0x250 handler = 0x11AE398。反编译看它的 pc 行为。

op 0x250 handler 0x11AE398 不在 .so 内(可能运行时填充)。先实现 memset_g 看循环是否退出。

memset_g 实现没生效,日志还显示 'M0/memset not implemented'。搜代码确认日志来源。

run_pure_out.txt 被占用,Out-File 失败,显示的是旧输出。用新文件名重跑。

memset_g 生效(natives=0),但 pc=9 仍循环。op 0x250 的 pc_delta=0 导致 pc 不推进。看其他 native_call op 的 pc_delta 确认 0x250 是否应为 1。

让我检查一下后台任务的状态，以及当前 x-perseus 的实现情况。

让我检查当前的 x-perseus 生成情况，以及 MCP 是否真正连接。

MCP 正常工作。我看到 `ref_output.json` 中 Unicorn 模拟器产出的 x-perseus 是完整长串。让我检查纯算实现当前产出的 x-perseus 是什么样的。

我了解了 — `demo.py` 用的是 `xperseus.py` (Unicorn 模拟器)，而不是纯算。让我检查纯算 `xperseus_pure.py` 中 op 0x250 (native_call) 当前的 PC 推进逻辑。

让我详细查看 op 0x250 的处理逻辑和 PC 推进机制。

现在我找到了 op 0x250 的 PC 推进 bug。`pc_delta=0` 导致：
- `pre = pc + 0 - 1 = pc - 1`  
- 存档后恢复 +1：`pc = (pc-1) + 1 = pc` ← **无推进，死循环！**

让我用 MCP 反汇编 op 0x250 的 handler 来确定正确的 `pc_delta`。先找到 handler 地址。

让我用 MCP 读取 dispatch 表 off_3E1E58 中 op 0x250 的 handler 地址。

Handler 地址是 0x2F9B70。让我反汇编它来确定 pc_delta。

我看到了 ASM。op 0x250 的 handler 写了 5 次 PC (+1, +2, +3, +4, +5)，BL 前 PC = orig+5，BL 后 +1 = orig+6。当前 recipe `pc_delta=0` 完全错误。让我检查 field getter 名称。

找到了两个关键 bug：

1. `_FIELD_GETTERS` 缺少 `"f40"` — 但多个 recipe 用了 f40（包括 op 0x250 的正确实现需要它）
2. op 0x250 recipe `pc_delta=0` 导致死循环 — ASM 显示应该是 5 个操作（4 个 mov_reg + 1 个 native_call），`pc_delta=6`

让我先添加 f40 getter，再修正 op 0x250 recipe。

修复完成。让我运行纯算测试看看 op 0x250 死循环是否解决。

op 0x250 死循环已修复，但现在卡在 op 0xF2 (pc=39) — 这是另一个未实现的 opcode。让我用 MCP 查看 op 0xF2 的 handler。

Op 0xF2 handler 在 0x2ED8D8。让我反汇编它。

Op 0xF2 调用 sub_306AE4(field8, frame) — 一个 helper 函数。让我查看它在 Python 代码中的 handler 注册机制。

Op 0xF2 是简单 handler，调用 sub_306AE4。让我反编译 sub_306AE4 看它做什么。

Op 0xF2 在 pc=39 卡住 — 很早期的指令。让我反汇编 sub_306AE4 来实现它。

ASM 分析完成。op 0xF2 (sub_306AE4) 做两个槽位加法 + pc+=3：
1. field16: `sec64_a[byte1] = (s64)(s32)(sec64_a[byte0] + (s16)hiword)` (32位溢出+符号扩展)
2. field8: `sec64_a[byte1] = sec64_a[byte0] + (s16)hiword` (64位加)
3. `frame.pc += 3`

让我查看现有 _h23 作为参考。

现在实现 op 0xF2。让我找到添加 handler 方法和注册的位置。

现在注册 op 0xF2 handler。

再次运行测试。

Op 0xF2 修复成功，现在卡在 op 0x30B (pc=48)。这是 pointer-mode 操作码 (高字节 0x03)。让我查看它是否在 POINTER_MODE_RECIPES 中。

Op 0x30B 有两个操作：
1. field16: `sec64_a[byte1] = sec64_a[byte0] >> (byte2 + 0x20)` (64位 LSR)
2. field8: `sec64_a[byte2] = sec64_a[byte1] + sec64_a[byte0]` (64位加)
3. `pc += 3`

需要检查现有 primitives。

`_prim_lsr_hi32` 匹配第一操作。需要添加 `add64` primitive 用于第二操作。

现在将 `add64` 添加到 `_PRIM_MAP` 并将 0x30B 添加到 recipes。

现在添加 0x30B 的配方。让我找一下类似配方的位置。

进展中，但逐个修复效率太低。让我批量读取 dispatch 表中 0x03xx 范围的所有 handler 地址，一次性反编译它们。

逐个修复效率太低。让我写一个脚本临时跳过未实现的 opcode（pc+=1），收集所有缺失的 opcode，然后批量处理。

问题在于 `_exec_compound` 也会 halt。让我修改脚本同时 patch `_exec_compound`。

VM 在 pc=28 循环 — 跳过未实现 opcode 导致状态错乱。让我直接扫描 bytecode 看前 100 条指令的 opcode。

所有 1064 条指令都已注册。但运行时 pc=39 遇到 op 0xF2，而静态扫描显示 pc=39 是 op 0x07D。这说明 bytecode 被运行时修改了。让我检查 `load_state` 和 bc 的加载方式。

让我直接对比 — 加载状态后检查 pc=39，然后运行几条指令后再检查。

VM 运行 39 条后到 pc=53，不是 pc=39。让我检查实际的 run 方法中 bc 的使用。

让我追踪 VM 执行路径，看 op 0xF2 何时出现。

所有 opcode 都在正常执行！之前的 0xF2/0x30F 错误是在不同修复阶段的不同执行路径上。让我现在运行完整测试。

VM 卡在 `helper_30DC90` 无限循环。让我查看完整输出的前半部分。

等等 — 0x30F 和 0x30B 是**不同的** opcode！我之前搞混了。0x30F 还没实现。而且 bytecode 是不可变的，但 VM 可能在嵌套调用中使用了不同的 bc。让我检查 `_m1_call` 和 `nest_vm` 是否替换了 `self.bc`。

找到了！Line 1145: `sub.bc = bc` — M1 子 VM 使用**不同的** bytecode。op 0x30F 是在 M1 bytecode 中，不在主 bytecode。让我查看 `_m1_call` 代码。

M1 子 VM 使用从 heap 加载的不同 bytecode。op 0x30F 在 M1 bytecode 中。让我反汇编 0x30F handler (在 0x2FFD84)。

Op 0x30F: field16 做 `add64`，field8 做 `xor`，`pc+=3`。让我添加 recipe。

输出太大导致内存溢出。让我重定向到文件。

VM 卡在 M1 子 VM 的 pc=9 (op=0x250)，反复调用 `M0/memset` 但 "not implemented"。让我查看 `M0/memset` 的实现状态。

让我完整阅读 `_exec_m0` 函数确保没有遗漏。

先检查后台任务状态和当前代码状态。

发现问题。VM 卡在 pc=9 op=0x250，`M0/memset not implemented` 错误无限循环。让我检查 `memset_g` 实现状态。

让我用当前代码重新运行测试，看看实际状态。

现在 VM 卡在 pc=70，op=0x42 未实现。让我分析这个 opcode。

VM 主字节码 pc=70 是 op=0x07D（已实现）。"pc=70 op=0x42" 来自嵌套 VM。让我追踪嵌套 VM 的创建。

找到问题：M1 字节码 `m1_bc_300BC650.bin` 和 `m1_bc_304C7B10.bin` 在 pc=70 有未实现的 op=0x42。让我分析这个 opcode。

让我用 MCP 读取 dispatch table 找 op 0x42 的 handler 地址。

分析完成。op 0x42 是逻辑右移：`sec64_a[byte1] = sign_extend_32((u32)sec64_a[byte0] >> hibyte)`。让我找到 handler 注册机制并实现它。

现在实现 op 0x42 handler。先添加注册，再添加方法。

现在添加 handler 方法。让我在 `_h9` 之后插入。

op 0x42 修复了。现在两个问题：1) 主 VM pc=54 op=0x176 循环调用 helper_30DC90；2) M1 子 VM pc=79 op=0xCB 未实现。先处理 op 0xCB。

现在实现 op 0xCB handler。这是指针模式的复合比较+条件跳转。

现在添加 `_h203` 方法。让我在 `_h66` 之后添加。

两个问题需要处理。先扫描 M1 字节码中所有未实现的 opcode，然后处理主 VM pc=54 循环。

主 VM 是关键阻塞。先调查 pc=54 op=0x176 循环问题。

主 VM 调用了 8738 次 helper_30DC90，没有产出 x-perseus。让我分析 helper_30DC90。

让我检查 VM 是否有任何输出，并确认问题全貌。

现在清楚了。VM 没有产出 x-perseus，因为 `helper_30DC90` 未实现导致主 VM 死循环。让我先回答你的问题，然后继续修复。

**x-perseus 用不了的原因**：纯算 VM 还不完整，卡在以下瓶颈：

1. **主 VM 死循环**：`helper_30DC90` 被调用 20758 次但未实现，VM 在 pc=53 反复调用这个原生函数，无法继续执行
2. **M1 子 VM 失败**：69 个 opcode 未实现（如 0xC9, 0x42 等），子 VM 无法运行
3. **输出**：只产出了 3 个占位头（x-gorgon/x-helios/x-ladon），x-perseus 完全没有生成

让我继续实现缺失的原生函数。先处理 helper_30DC90（主 VM 关键阻塞）。

分析完 helper_30DC90 的汇编。它执行两个操作：
1. f16: `sec64_a[byte1] = sext32((u32)sec64_a[byte0] << byte2)`
2. f8: `sec64_a[byte1] = sec64_a[byte0] & (u64)(u16)hiword`
3. PC += 3

让我实现它。

现在添加 `_prim_helper_30DC90` 方法。让我找到 `_prim_native_call` 的位置来在附近添加。

现在测试看看主 VM 是否能通过 helper_30DC90 继续执行。

helper_30DC90 修复了（native 调用从 20758 降到 0），但 VM 现在卡在 pc=60 op=0x99 循环。让我检查这个 opcode。

让我追踪 M1 子 VM 执行找出循环点。

M1 子 VM 0x304DD880 因 op 0xC9 未实现卡在 pc=102。让我实现 op 0xC9。

op 0xC9 是复合指令：1) f24: 存字节到堆 2) f16: 从堆读字节 3) f8: XOR 4) pc+=4。让我检查现有 primitives 是否匹配。

primitives 完全匹配。op 0xC9 可以用 recipe `(4, [("f24", "store8"), ("f16", "load8"), ("f8", "xor")])`。让我添加到 POINTER_MODE_RECIPES。

---

