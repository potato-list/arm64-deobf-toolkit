/**
 * Hook libmetasec_ml.so 中特定偏移的函数
 * 采用内存轮询机制，批量安全打印 5 个入参 (args[1] ~ args[5]) 以及返回值 retval
 */

const SO_NAME = "libsgmainso-6.7.260202.so";       // 主加密SO：metasec 加密核心库
const OFFSET  = 0x143DF4; // 已更新为你最新的偏移量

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

                // ====== 顺序连续获取并打印 5 个入参 ======
                for (let i = 1; i <= 20; i++) {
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
                try {
                    console.log("[-] 调用堆栈:\n" +
                        Thread.backtrace(this.context, Backtracer.FUZZY)
                            .map(DebugSymbol.fromAddress)
                            .join("\n")
                    );
                } catch(stackErr) {
                    console.log("[-] 堆栈打印失败");
                }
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
    waitForModuleSafe(SO_NAME, hookTarget);
}

main();
// frida -Uf com.taobao.taobao -l 堆栈.js
// frida -Uf com.taobao.idlefish -l 堆栈.js
// frida -Un 闲鱼 -l 堆栈.js



