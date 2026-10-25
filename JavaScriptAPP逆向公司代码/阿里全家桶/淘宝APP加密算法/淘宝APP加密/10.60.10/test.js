const soName = "libsgmainso-6.7.260202.so";
// 建议保留最核心的几个点，太多 Hook 会导致系统极其缓慢甚至闪退
const targetFuncAddrs = [
    0xBE6F8
];

function safeRead(ptr, len) {
    try {
        if (ptr.isNull()) return "NULL";
        // 尝试作为字符串读取
        const str = ptr.readCString();
        if (str && str.length > 0 && /^[a-zA-Z0-9&%=\-_]+$/.test(str)) {
            return str;
        }
        // 如果不是纯文本，返回 HexDump 预览
        return "\n" + hexdump(ptr, { length: len || 32, header: false });
    } catch (e) {
        return "(Unreadable Memory)";
    }
}

function hookMultipleFunctions() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        setTimeout(hookMultipleFunctions, 1000);
        return;
    }
    const baseAddr = module.base;

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.offset = offset;
                let foundImportant = false;
                let logMsg = `\n[>>>] 命中偏移: 0x${offset.toString(16)}\n`;

                // 遍历前 4 个核心寄存器 (X0-X3)
                for (let i = 0; i < 4; i++) {
                    const val = args[i];
                    if (val.isNull()) continue;

                    // 检查是否是 wua 食材（长度 290-297）或 成品（长度 > 500）
                    try {
                        const s = val.readCString();
                        if (s) {
                            const len = s.length;
                            if ((len >= 290 && len <= 297) || len > 500) {
                                foundImportant = true;
                                logMsg += `    [!] 目标数据命中 Arg[${i}] (Len:${len}): ${s}\n`;
                            } else {
                                logMsg += `    Arg[${i}]: ${s.substring(0, 30)}\n`;
                            }
                        }
                    } catch (e) {
                        // 如果是二进制对象，展示 Hex
                        // logMsg += `    Arg[${i}] (Hex): ${val}\n`;
                    }
                }

                if (foundImportant || offset === 0x1257EC) {
                    console.log(logMsg);
                    // 打印精简版堆栈，不解析符号，防止闪退
                    const bt = Thread.backtrace(this.context, Backtracer.ACCURATE);
                    console.log("[*] 调用栈: " + bt.map(a => "0x" + a.sub(baseAddr).toString(16)).join(" -> "));
                }
            },
            onLeave: function(retval) {
                if (retval.isNull()) return;
                // 监控返回值是否产生了 wua 字符串
                const res = safeRead(retval, 64);
                if (res.length > 50) {
                    console.log(`[<<<] 偏移 0x${this.offset.toString(16)} 返回值预览: ${res.substring(0, 100)}...`);
                }
            }
        });
    });
    console.log("[+] 核心算法追踪脚本已就绪...");
}

setImmediate(hookMultipleFunctions);

// frida -Uf com.taobao.taobao -l test.js
