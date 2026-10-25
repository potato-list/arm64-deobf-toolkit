/**
 * Hook libmetasec_ml.so 中特定偏移的函数
 * 打印寄存器上下文、TPIDR_EL0 等价值（pthread_self）以及调用堆栈
 * 同时保留 args[1]~args[5] 与返回值打印，方便关联分析
 */

const SO_NAME = "libsgmainso-6.8.260404.so";
const OFFSET  = 0xcc3d0; // 已更新为你最新的偏移量

// 工作模式：
// 1) "hook_offset": 已知偏移，直接 hook 指定地址
// 2) "scan_tpidr": 未知偏移，扫描模块内 MRS Xn, TPIDR_EL0 指令并就地 hook
const MODE = "scan_tpidr";
const MAX_TPIDR_HOOKS = 80;
const MAX_BACKTRACE_DEPTH = 20;

let pthreadSelf = null;
const tpidrHitCounter = {};

function initPthreadSelf() {
    try {
        let pthreadSelfPtr = null;

        // Frida 版本间 API 兼容：优先 getExportByName，找不到再回退 findExportByName
        if (typeof Module.getExportByName === "function") {
            try {
                pthreadSelfPtr = Module.getExportByName(null, "pthread_self");
            } catch (e) {
                // 某些 ROM 需要指定 libc 名称
                try {
                    pthreadSelfPtr = Module.getExportByName("libc.so", "pthread_self");
                } catch (ee) {}
            }
        }

        if (!pthreadSelfPtr && typeof Module.findExportByName === "function") {
            pthreadSelfPtr = Module.findExportByName(null, "pthread_self");
            if (!pthreadSelfPtr) {
                pthreadSelfPtr = Module.findExportByName("libc.so", "pthread_self");
            }
        }

        if (pthreadSelfPtr) {
            pthreadSelf = new NativeFunction(pthreadSelfPtr, "pointer", []);
            console.log(`[+] pthread_self 已解析: ${pthreadSelfPtr}`);
        } else {
            console.log("[-] 未找到 pthread_self 导出，无法直接读取 TPIDR_EL0 等价值");
        }
    } catch (e) {
        console.log(`[-] 初始化 pthread_self 失败: ${e.message}`);
    }
}

function printArm64Registers(ctx) {
    try {
        console.log("[*] ARM64 寄存器快照:");
        const regs = [
            "x0", "x1", "x2", "x3", "x4", "x5", "x6", "x7",
            "x8", "x9", "x10", "x11", "x12", "x13", "x14", "x15",
            "x16", "x17", "x18", "x19", "x20", "x21", "x22", "x23",
            "x24", "x25", "x26", "x27", "x28", "fp", "lr", "sp", "pc"
        ];

        regs.forEach((r) => {
            if (ctx[r] !== undefined) {
                console.log(`    ${r}: ${ctx[r]}`);
            }
        });

        if (ctx.nzcv !== undefined) {
            console.log(`    nzcv: ${ctx.nzcv}`);
        }
    } catch (e) {
        console.log(`[-] 寄存器打印失败: ${e.message}`);
    }
}

function printCallstack(ctx) {
    try {
        console.log("[-] 调用堆栈:\n" +
            Thread.backtrace(ctx, Backtracer.FUZZY)
                .slice(0, MAX_BACKTRACE_DEPTH)
                .map(DebugSymbol.fromAddress)
                .join("\n")
        );
    } catch (stackErr) {
        console.log("[-] 堆栈打印失败");
    }
}

function scanTpidrReadSites(module) {
    const matches = [];
    const seen = {};
    const ranges = module.enumerateRanges("r-x");

    // AArch64: MRS Xn, TPIDR_EL0
    // 基础编码: 0xD53BD040 | Rt
    // 小端字节形态: [0x40~0x5f] d0 3b d5
    // 注意：部分 Frida 版本对 "?? d0 3b d5" 通配写法会报 invalid match pattern
    // 因此改为 32 种精确模式逐个扫描，兼容性更稳
    const patterns = [];
    for (let b = 0x40; b <= 0x5f; b++) {
        const lo = b.toString(16).padStart(2, "0");
        patterns.push(`${lo} d0 3b d5`);
    }

    ranges.forEach((range) => {
        patterns.forEach((pattern) => {
            const hits = Memory.scanSync(range.base, range.size, pattern);
            hits.forEach((h) => {
                const k = h.address.toString();
                if (!seen[k]) {
                    seen[k] = true;
                    matches.push(h.address);
                }
            });
        });
    });

    return matches;
}

function hookTpidrReadSite(addr, index, module) {
    try {
        Interceptor.attach(addr, {
            onEnter(args) {
                const siteKey = addr.toString();
                tpidrHitCounter[siteKey] = (tpidrHitCounter[siteKey] || 0) + 1;
                const hitNo = tpidrHitCounter[siteKey];

                console.log(`\n========== 命中 TPIDR_EL0 读指令 #${index} @ ${addr} (hit=${hitNo}) ==========`);
                try {
                    const off = ptr(addr).sub(module.base);
                    console.log(`[ * ] 模块偏移: ${off}`);
                } catch (e) {}

                try {
                    if (pthreadSelf) {
                        console.log(`[ * ] pthread_self(等价TPIDR_EL0): ${pthreadSelf()}`);
                    }
                } catch (e) {}

                printArm64Registers(this.context);
                printCallstack(this.context);
            }
        });
        return true;
    } catch (e) {
        console.log(`[-] hook TPIDR 读指令失败 @ ${addr}: ${e.message}`);
        return false;
    }
}

function scanAndHookTpidr(module) {
    console.log(`[*] 模式=scan_tpidr，开始扫描 ${module.name} 中 TPIDR_EL0 读指令...`);
    const sites = scanTpidrReadSites(module);
    console.log(`[+] 扫描到候选指令数量: ${sites.length}`);

    if (sites.length === 0) {
        console.log("[-] 未扫描到 TPIDR_EL0 读指令，建议换 so 或检查是否壳/解密后代码段");
        return;
    }

    let mounted = 0;
    for (let i = 0; i < sites.length; i++) {
        if (mounted >= MAX_TPIDR_HOOKS) {
            console.log(`[*] 已达到最大挂载数量 ${MAX_TPIDR_HOOKS}，停止继续挂载`);
            break;
        }
        if (hookTpidrReadSite(sites[i], i, module)) {
            mounted++;
        }
    }
    console.log(`[+] TPIDR_EL0 读指令 hook 挂载完成: ${mounted}/${sites.length}`);
}

function waitForModuleSafe(soName, callback) {
    let module = Process.findModuleByName(soName);
    if (module) {
        console.log(`[+] [顺检] ${soName} 已经存在于内存，基址: ${module.base}`);
        callback(module);
        return;
    }

    console.log(`[*] [监控] 开始内存轮询，等待 ${soName} 加载...`);

    const timer = setInterval(() => {
        module = Process.findModuleByName(soName);
        if (module) {
            clearInterval(timer);
            console.log(`[+] [命中] 检测到 ${soName} 已加载！基址: ${module.base}`);

            setTimeout(() => {
                callback(module);
            }, 100);
        }
    }, 100);
}

// 具体 hook 实现
function hookTarget(module) {
    const targetAddr = module.base.add(OFFSET);
    console.log(`[*] 正在对目标地址注入 Hook: ${targetAddr}`);

    try {
        Interceptor.attach(targetAddr, {
            onEnter(args) {
                console.log("\n---------- 收到网络库回调 ----------");
                console.log("[ - ] args[0]:", args[0]);

                // _ReadStatusReg(TPIDR_EL0) 在 AArch64 通常是 MRS 指令（非普通函数）
                // 这里用 pthread_self() 读取线程指针，作为 TPIDR_EL0 的等价值进行观测
                try {
                    if (pthreadSelf) {
                        const tpidrEl0Like = pthreadSelf();
                        console.log(`[ * ] TPIDR_EL0(等价-pthread_self): ${tpidrEl0Like}`);
                    }
                } catch (e) {
                    console.log(`[-] 读取 TPIDR_EL0 等价值失败: ${e.message}`);
                }

                printArm64Registers(this.context);

                // ====== 顺序连续获取并打印 5 个入参 ======
                for (let i = 1; i <= 5; i++) {
                    const arg = args[i];

                    if (!arg || arg.isNull()) {
                        console.log(`[ + ] args[${i}]: NULL (或0)`);
                        continue;
                    }

                    // 尝试将参数作为指针去读取字符串
                    try {
                        const utf8Str = arg.readUtf8String();
                        if (utf8Str && utf8Str.length > 0) {
                            console.log(`[ + ] args[${i}] (Utf8): ${utf8Str}`);
                            continue;
                        }
                    } catch (e) {
                        try {
                            const cStr = arg.readCString();
                            if (cStr && cStr.length > 0) {
                                console.log(`[ + ] args[${i}] (CString): ${cStr}`);
                                continue;
                            }
                        } catch (ee) {
                            // 不是有效的字符串指针
                        }
                    }

                    // 尝试打印内存预览或纯数值
                    try {
                        console.log(`[ + ] args[${i}] (Hex/Pointer): ${arg} -> 内存预览: ${hexdump(arg, { length: 16, header: false, answers: false })}`);
                    } catch (dumpErr) {
                        console.log(`[ + ] args[${i}] (Value): ${arg}`);
                    }
                }

                // 打印调用堆栈
                printCallstack(this.context);
            },

            // ====== 补齐的返回值打印逻辑 ======
            onLeave(retval) {
                console.log("\n[ * ] ---------- 函数执行完毕 ----------");

                if (!retval || retval.isNull()) {
                    console.log(`[ = ] 返回值 (retval): NULL (或0)`);
                } else {
                    // 1. 尝试作为 Utf8 字符串解析
                    try {
                        const utf8Str = retval.readUtf8String();
                        if (utf8Str && utf8Str.length > 0) {
                            console.log(`[ = ] 返回值 (Utf8): ${utf8Str}`);
                            return;
                        }
                    } catch (e) {
                        // 2. 尝试作为 CString 字符串解析
                        try {
                            const cStr = retval.readCString();
                            if (cStr && cStr.length > 0) {
                                console.log(`[ = ] 返回值 (CString): ${cStr}`);
                                return;
                            }
                        } catch (ee) {}
                    }

                    // 3. 尝试读取返回值指向的内存（如结构体）或直接打印纯数值
                    try {
                        console.log(`[ = ] 返回值 (Hex/Pointer): ${retval} -> 内存预览: ${hexdump(retval, { length: 16, header: false, answers: false })}`);
                    } catch (dumpErr) {
                        console.log(`[ = ] 返回值 (Value): ${retval} (十进制: ${retval.toInt32()})`);
                    }
                }
                console.log("------------------------------------\n");
            }
        });
        console.log(`[+] Hook 成功挂载，等待触发入参...`);
    } catch (err) {
        console.log(`[-] Hook 挂载失败，请检查偏移量 OFFSET 是否正确: ${err.message}`);
    }
}

// 脚本入口
function main() {
    initPthreadSelf();
    waitForModuleSafe(SO_NAME, (module) => {
        if (MODE === "scan_tpidr") {
            scanAndHookTpidr(module);
            return;
        }
        hookTarget(module);
    });
}

main();


// frida -Uf com.taobao.taobao -l test.js
// frida -Un 淘宝 -l test.js

// libsgmainso-6.8.260404.so!0x54f00
