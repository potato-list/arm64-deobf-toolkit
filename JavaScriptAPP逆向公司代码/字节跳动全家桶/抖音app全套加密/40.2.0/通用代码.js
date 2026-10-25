    // ==================== 配置区 ====================
// 【核心说明】所有偏移量 + SO 对应功能注释
// SO 说明：
//    libmetasec_ml.so  →  红果/小荷健康 核心加密算法 SO（metasec 加密层）
//    libsscronet.so    →  网络底层 SO（存放函数指针表，用于定位真实加密函数）
const soName = "libmetasec_ml.so";       // 主加密SO：metasec 加密核心库
const watchSoName = "libmetasec_ml.so";    // 指针监控SO：网络层 + 函数指针表

// 批量Hook偏移
// 0x2AACCC → 签名总入口（生成6个头：X-Argus/X-Gorgon/X-Helios/X-Khronos/X-Ladon/X-Medusa）
const targetFuncAddrs = [
// 0x2aadf4,
0x2AD8AC
];

// 指针监控偏移
// 0x5F5458  →  加密函数指针存储地址（用于动态定位被隐藏的加密函数）g
const watchOffsets = [
    0x2AE74C
    // 0x3589F0
];

// ==================== 1. 指针监控函数 ====================
function startPointerWatcher() {
    console.log("[*] 开始 Hook 小荷健康 metasec 函数指针...");

    try {
        const so = Process.findModuleByName(watchSoName);
        if (!so) {
            console.error("[-] 未找到 " + watchSoName);
            Process.enumerateModules().forEach(m => {
                console.log("    " + m.name);
            });
            return;
        }

        console.log("[+] 找到 " + watchSoName + "，基址：" + so.base);

        const pointerList = watchOffsets.map(offset => ({
            name: "qword_" + offset.toString(16).toUpperCase(),
            ptr: so.base.add(offset)
        }));

        console.log("[+] 总共加载监控指针数量：" + pointerList.length);

        setInterval(() => {
            pointerList.forEach(item => {
                try {
                    const func = item.ptr.readPointer();
                    if (func.isNull()) return;
                    const mod = Process.findModuleByAddress(func);
                    if (!mod) return;

                    console.log("\n[成功定位 " + item.name + " 对应的加密函数]");
                    console.log("SO 名称：", mod.name);
                    console.log("函数绝对地址：", func);
                    console.log("函数相对偏移：", "0x" + func.sub(mod.base).toString(16));
                } catch (e) {}
            });
        }, 1000);

    } catch (e) {
        console.error("[-] 指针监控初始化失败：", e);
    }
}



// ==================== 2. 批量Hook函数 ====================
function hookMultipleFunctions() {
    try {
        const soModule = Process.findModuleByName(soName);
        if (!soModule) {
            console.error("[-] 未找到模块：" + soName);
            return;
        }

        const baseAddr = soModule.base;
        targetFuncAddrs.forEach(offset => {
            const funcPtr = baseAddr.add(offset);
            console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);

            Interceptor.attach(funcPtr, {
                onEnter: function(args) {
                    this.currentOffset = offset;
                    // 只读 a0(url) 和 a1(headers)，避免读20个参数踩内存导致crash
                    try {
                        const s0 = args[0].readCString();
                        console.log(`[偏移 0x${this.currentOffset.toString(16)}] Arg0(url): "${s0 ? s0.substring(0, 100) : ''}"`);
                    } catch (e) {}
                    try {
                        const s1 = args[1].readCString();
                        console.log(`[偏移 0x${this.currentOffset.toString(16)}] Arg1(headers): "${s1 ? s1.substring(0, 200) : ''}"`);
                    } catch (e) {}
                },
                onLeave: function(retVal) {
                    try {
                        if (!retVal.isNull()) {
                            const retStr = retVal.readCString();
                            console.log(`[偏移 0x${this.currentOffset.toString(16)}] 返回值(6头KV):\n${retStr}`);
                        }
                    } catch (e) {}
                }
            });
        });
        console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
    } catch (e) {
        console.error("[-] Hook 函数失败：", e);
    }
}

// ==================== 3. 调用栈 + 加密核心 + 动态Hook虚函数 ====================
var hookedVFuncs = new Set();
function hookEncryptionCore() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log(`[-] 未找到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;

    // 加密主控 0x27D288 → 总加密入口
    const func_1569C4 = baseAddr.add(0x2DB62C);
    Interceptor.attach(func_1569C4, {
        onEnter: function(args) {
            console.log("\n==================================================");
            console.log("[!] 进入加密主控 sub_27D288", func_1569C4);
            // 打印完整调用栈（定位上层调用）
            console.log('[*] 调用栈:\n' + Thread.backtrace(this.context, Backtracer.ACCURATE)
                .map(DebugSymbol.fromAddress).join('\n'));

            this.a1 = args[0];

            try {
                console.log(`[*] 入参明文: ${args[0].readCString()}`);
            } catch(e) {}
        },
        onLeave: function(retval) {
            if (retval.isNull()) return;
            try {
                const urlResult = retval.readCString();
                console.log(`[*] 返回值(URL明文): ${urlResult}`);

                // 动态定位虚函数（真正的Hash计算处）
                const vtable = this.a1.readPointer();
                const vfuncAddr = vtable.add(224).readPointer();
                console.log(`[+] 发现隐藏Hash虚函数: ${vfuncAddr.subtract(baseAddr)} -> ${vfuncAddr}`);

                hookDynamicFunc(vfuncAddr);
            } catch(e) {}
        }
    });

    console.log("[*] 加密核心Hook + 调用栈追踪 已启动");
}

// 动态Hook虚函数
function hookDynamicFunc(addr) {
    if (hookedVFuncs.has(addr.toString())) return;
    hookedVFuncs.add(addr.toString());

    Interceptor.attach(addr, {
        onEnter: function(args) {
            console.log(`\n[>>>] 进入虚函数计算: ${addr}`);
            console.log(hexdump(args[1], { length: 64 }));
        },
        onLeave: function(ret) {
            console.log(`[<<<] 虚函数计算结束，结果: ${ret}`);
        }
    });
}

// ==================== 4. Stalker block覆盖追踪（定位6算法真实执行块） ====================
// 原理：0x2AACCC 是 CFF 状态机入口，块间用 B/BR X1 连接（不是BL），
//   所以必须用 block 事件记录执行覆盖。魔数DCQ区是死路诱饵不会被执行，
//   输出的执行块序列 = 6个头生成的真实路径（不patch指令，不会闪退）。
// 关键地址（IDA静态还原）：
//   0x2AAFB4 = 状态分发头（W22/W9 比较 0xA7/0xCF/0x28...）
//   0x2AB2CC = 拼接块: strlen→malloc→headers+"\r\nURL\r\n"+url → BR X1
//   0x2AB1E8 = 不透明谓词(272^2+1 != 7*125^2 恒假) → 魔数区全是死路诱饵
let stalkerSO = null;
let stalkerBlocks = [];
let stalkerDone = false;   // 只追踪首次调用，避免高频混乱

function startCallChainTrace() {
    stalkerSO = Process.findModuleByName(soName);
    if (!stalkerSO) {
        console.error("[-] Stalker: 未找到 " + soName);
        return;
    }
    console.log("[*] Stalker block覆盖追踪挂载 0x2AACCC, 基址: " + stalkerSO.base);
    console.log("[*] Stalker 只追踪首次 sub_2AACCC 调用，输出后自动 unfollow");

    Interceptor.attach(stalkerSO.base.add(0x2AACCC), {
        onEnter: function (args) {
            if (stalkerDone) return;
            stalkerDone = true;
            stalkerBlocks = [];
            this.tid = Process.getCurrentThreadId();
            const lo = stalkerSO.base;
            const hi = stalkerSO.base.add(stalkerSO.size);
            console.log("\n[Stalker] ★ 开始追踪首次调用 tid=" + this.tid);
            Stalker.follow(this.tid, {
                events: { block: true, call: true },
                onReceive: function (raw) {
                    const evs = Stalker.parse(raw, { stringify: false });
                    for (let i = 0; i < evs.length; i++) {
                        const ev = evs[i];
                        const addr = (ev[0] === "block") ? ev[1] : ev[2];
                        if (addr.compare(lo) >= 0 && addr.compare(hi) < 0) {
                            stalkerBlocks.push((ev[0] === "block" ? "B " : "C ") + addr.sub(lo).toInt32().toString(16));
                        }
                    }
                }
            });
        },
        onLeave: function (retval) {
            if (!stalkerDone || this.tid === undefined) return;
            Stalker.unfollow(this.tid);
            Stalker.flush();
            // 相邻去重后打印执行块链
            const chain = [];
            for (let i = 0; i < stalkerBlocks.length; i++) {
                if (chain.length === 0 || chain[chain.length - 1] !== stalkerBlocks[i]) {
                    chain.push(stalkerBlocks[i]);
                }
            }
            console.log("\n[Stalker] ★ 本次签名执行链, 共 " + chain.length + " 个节点:");
            for (let i = 0; i < chain.length; i++) {
                console.log("   [" + i + "] " + chain[i]);
            }
            // dump 引擎对象 + vtable 全部槽位（真正的算法派发入口）
            try {
                const engPtr = stalkerSO.base.add(0x458880).readPointer();
                if (!engPtr.isNull()) {
                    const obj = engPtr.readPointer(); // 320字节引擎对象
                    console.log("\n[Stalker] 引擎单例 qword_458880 -> " + obj);
                    const vtable = obj.readPointer();
                    console.log("   vtable @ " + vtable);
                    console.log("   vtable 全部槽位:");
                    for (let i = 0; i < 16; i++) {
                        try {
                            const slot = vtable.add(i * 8).readPointer();
                            if (slot.isNull() || slot.compare(stalkerSO.base) < 0 || slot.compare(stalkerSO.base.add(stalkerSO.size)) >= 0) break;
                            const off = slot.sub(stalkerSO.base).toInt32();
                            console.log("     [" + i + "] sub_" + off.toString(16).toUpperCase() + "  (" + slot + ")");
                        } catch (e) { break; }
                    }
                    // dump 引擎三个子对象和状态机
                    console.log("   子对象  +0x08 : " + obj.add(0x08).readPointer());
                    console.log("   子对象  +0x30 : " + obj.add(0x30).readPointer());
                    console.log("   子对象  +0x58 : " + obj.add(0x58).readPointer());
                    console.log("   状态机  +0x80 : " + obj.add(0x80));
                    // dump 状态机对象内部 vtable
                    try {
                        const stateObj = obj.add(0x80);
                        const stateVtable = stateObj.readPointer();
                        console.log("   状态机 vtable @ " + stateVtable);
                        for (let i = 0; i < 8; i++) {
                            try {
                                const slot = stateVtable.add(i * 8).readPointer();
                                if (slot.isNull() || slot.compare(stalkerSO.base) < 0 || slot.compare(stalkerSO.base.add(stalkerSO.size)) >= 0) break;
                                const off = slot.sub(stalkerSO.base).toInt32();
                                console.log("     state[" + i + "] sub_" + off.toString(16).toUpperCase() + "  (" + slot + ")");
                            } catch (e) { break; }
                        }
                    } catch (e) {}
                } else {
                    console.log("[Stalker] 引擎单例尚未初始化");
                }
            } catch (e) {
                console.log("[Stalker] dump 引擎失败: " + e);
            }
        }
    });
}

// ==================== 4. 引擎键值写入追踪（6算法输出捕获器） ====================
// 原理：sub_2815B0(引擎, key, value) 是把"X-Argus=xxx"等头写入引擎map的位置。
//   每次调用 = 一个头算完。a2=key字符串, a3=value字符串。
//   hook此处能逐个抓到6个头的输出，并通过调用栈反推每个头的计算函数。
let engineOutputCount = 0;
function hookEngineInsert() {
    const so = Process.findModuleByName(soName);
    if (!so) { console.error("[-] 未找到 " + soName); return; }
    console.log("[*] 引擎键值写入追踪挂载 sub_2815B0 (偏移 0x2815B0)");

    Interceptor.attach(so.base.add(0x2815B0), {
        onEnter: function (args) {
            this.key = "";
            this.val = "";
            try { this.key = args[1].readCString() || ""; } catch (e) {}
            try { this.val = args[2].readCString() || ""; } catch (e) {}
            engineOutputCount++;
            console.log("\n[引擎KV#" + engineOutputCount + "] key=\"" + this.key + "\"");
            console.log("               value(截断80)=\"" + (this.val.length > 80 ? this.val.substring(0, 80) + "..." : this.val) + "\"");
            console.log("               调用栈:");
            console.log(Thread.backtrace(this.context, Backtracer.ACCURATE)
                .map(DebugSymbol.fromAddress).map(s => "                 " + s).join('\n'));
        },
        onLeave: function (retval) {
            console.log("               返回=" + retval + " (改值=0则说明key已存在)");
        }
    });
}

// ==================== 5. 引擎单例获取追踪 ====================
// 原理：sub_17700C() 是引擎单例的获取入口，hook它看引擎何时被调用
function hookEngineGetter() {
    const so = Process.findModuleByName(soName);
    if (!so) return;
    console.log("[*] 引擎单例获取追踪挂载 sub_17700C (偏移 0x17700C)");

    Interceptor.attach(so.base.add(0x17700C), {
        onEnter: function () {
            console.log("\n[引擎] sub_17700C 被调用，请求签名");
            console.log("       调用栈:");
            console.log(Thread.backtrace(this.context, Backtracer.ACCURATE)
                .map(DebugSymbol.fromAddress).map(s => "         " + s).join('\n'));
        },
        onLeave: function (retval) {
            console.log("[引擎] 返回引擎map指针: " + retval);
        }
    });
}

// ==================== 4. 5个签名头算法调度器追踪（BDGuard VM入口） ====================
// 静态分析最终结论：5个签名头算法（X-Argus/X-Gorgon/X-Helios/X-Ladon/X-Medusa）
// 通过5个相同模板的调度器 sub_2AE74C ~ sub_2AE94C 调用，最终进 BDGuard VM 执行。
//   调度器模板：sub_2AExxC(a1) → sub_1816FC(&unk_EExA0, &a1, &off_3DCxx0, &off_3DCxx8, ctx)
//   → BR X15 → ... → sub_2AF818(callback, data)
//   → callback("bd_guard_25-BG2.8.2.4_9a151dd2cc1b155228c051279ab64c1f2583a963", data)
//   → BDGuard VM 执行算法 → 返回单个签名头值
// 第6个 X-Khronos 是时间戳，直接 strtol 生成不走 VM。
let algoCallCount = 0;
function hookBDGuardAlgo() {
    const so = Process.findModuleByName(soName);
    if (!so) { console.error("[-] 未找到 " + soName); return; }
    const algos = [
        { offset: 0x2AE74C, label: "算法1" },
        { offset: 0x2AE7CC, label: "算法2" },
        { offset: 0x2AE84C, label: "算法3" },
        { offset: 0x2AE8CC, label: "算法4" },
        { offset: 0x2AE94C, label: "算法5" },
    ];
    console.log("[*] 5个签名头算法调度器挂载 (BDGuard VM 入口)");
    algos.forEach(a => {
        Interceptor.attach(so.base.add(a.offset), {
            onEnter: function (args) {
                this.label = a.label;
                algoCallCount++;
                console.log("\n[算法#" + algoCallCount + " " + a.label + "] 进入 sub_" + a.offset.toString(16).toUpperCase());
                console.log("               输入参数 a1: " + args[0]);
                try {
                    const dump = args[0].readByteArray(64);
                    if (dump) {
                        const hex = Array.from(new Uint8Array(dump)).map(b => b.toString(16).padStart(2, '0')).join(' ');
                        console.log("               输入前64字节(hex): " + hex);
                    }
                } catch (e) {}
            },
            onLeave: function (retval) {
                console.log("[" + this.label + "] 返回值指针: " + retval);
                try {
                    if (!retval.isNull()) {
                        const retStr = retval.readCString();
                        if (retStr && retStr.length > 0) {
                            const preview = retStr.length > 80 ? retStr.substring(0, 80) + "..." : retStr;
                            console.log("[" + this.label + "] 返回字符串: \"" + preview + "\"");
                            if (/^[A-Za-z0-9+/=]+$/.test(retStr) || retStr.length === 40) {
                                console.log("[" + this.label + "] ★ 看起来是签名头值 (len=" + retStr.length + ")");
                            }
                        } else {
                            const dump = retval.readByteArray(64);
                            if (dump) {
                                const hex = Array.from(new Uint8Array(dump)).map(b => b.toString(16).padStart(2, '0')).join(' ');
                                console.log("[" + this.label + "] 返回前64字节(hex): " + hex);
                            }
                        }
                    }
                } catch (e) {}
            }
        });
    });
}

// ==================== 5b. BDGuard VM 真实入口追踪 ====================
function hookBDGuardVMEntry() {
    const so = Process.findModuleByName(soName);
    if (!so) return;
    console.log("[*] BDGuard VM 入口挂载 sub_2AF818 (偏移 0x2AF818)");
    Interceptor.attach(so.base.add(0x2AF818), {
        onEnter: function (args) {
            console.log("\n[BDGuard] sub_2AF818 被调用");
            console.log("           VM入口callback: " + args[0]);
            console.log("           数据指针: " + args[1]);
            try {
                const dump = args[1].readByteArray(128);
                if (dump) {
                    const hex = Array.from(new Uint8Array(dump)).map(b => b.toString(16).padStart(2, '0')).join(' ');
                    console.log("           数据前128字节(hex): " + hex);
                }
            } catch (e) {}
            console.log("           调用栈:");
            console.log(Thread.backtrace(this.context, Backtracer.ACCURATE)
                .map(DebugSymbol.fromAddress).map(s => "             " + s).join('\n'));
        },
        onLeave: function (retval) {
            console.log("[BDGuard] VM返回: " + retval);
            try {
                if (!retval.isNull()) {
                    const s = retval.readCString();
                    if (s) console.log("[BDGuard] 返回字符串(截80): \"" + (s.length > 80 ? s.substring(0, 80) + "..." : s) + "\"");
                }
            } catch (e) {}
        }
    });
}

// ==================== 统一启动（延时执行） ====================
setImmediate(function () {
    // setTimeout(startPointerWatcher, 6000);     // 指针监控
    setTimeout(hookMultipleFunctions, 5000);   // 批量Hook（hook 0x2AACCC 看输入输出）
    // setTimeout(startCallChainTrace, 5500);       // ★ Stalker block覆盖追踪 - 唯一能定位算法的工具
    // setTimeout(hookBDGuardAlgo, 5300);         // 已确认：sub_2AE74C等5个调度器和签名头无关，不调用
    // setTimeout(hookBDGuardVMEntry, 5500);       // 已确认：sub_2AF818在签名流程中不被调用
    // setTimeout(hookEngineInsert, 5500);        // 已确认是SDK配置map，不是签名头
    // setTimeout(hookEngineGetter, 5800);        // 引擎单例获取追踪
    // setTimeout(hookEncryptionCore, 5000);      // 调用栈追踪
});

// frida -Uf  com.ss.android.ugc.aweme -l 通用代码.js
// frida -Un 抖音 -l 通用代码.js
// frida -Uf  com.ss.android.ugc.aweme -l 通用代码.js > 通用代码.txt







