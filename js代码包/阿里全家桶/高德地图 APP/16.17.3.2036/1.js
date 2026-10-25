/**
 *  Hook libsgmainso-6.8.260404.so 中偏移 0x1ECA2C 的函数，打印其入参
 *  使用 waitForModule 确保目标模块加载后执行 hook
 */

const SO_NAME = "libsgmainso-6.7.260202.so";
const OFFSET  = 0xd3f28;

// 等待 SO 加载并执行回调
function waitForModule(soName, callback) {
    const module = Process.findModuleByName(soName);
    if (module) {
        console.log(`[+] ${soName} 已加载，基址: ${module.base}`);
        callback(module);
        return;
    }

    console.log(`[*] 等待 ${soName} 加载...`);
    const dlopen = Module.findExportByName(null, "android_dlopen_ext")
                || Module.findExportByName(null, "dlopen");

    Interceptor.attach(dlopen, {
        onEnter(args) {
            const path = args[0].readCString();
            if (path && path.indexOf(soName) >= 0) {
                this.isTarget = true;
            }
        },
        onLeave(retval) {
            if (this.isTarget) {
                let mod = Process.findModuleByName(soName);
                // 备选：枚举模块查找
                if (!mod) {
                    Process.enumerateModules().forEach(m => {
                        if (m.name.indexOf("sscronet") >= 0) mod = m;
                    });
                }
                if (mod) {
                    console.log(`[+] ${soName} 已加载，基址: ${mod.base}`);
                    callback(mod);
                }
                this.isTarget = false;
            }
        }
    });
}

// 具体 hook 实现：打印入参
function hookTarget(module) {
    const targetAddr = module.base.add(OFFSET);
    console.log(`[*] 正在 hook 地址: ${targetAddr}`);

    Interceptor.attach(targetAddr, {
        onEnter(args) {
            console.log("---------- 入参信息 ----------");
            // console.log("args[0]:", args[0]);
            // console.log("args[1] (Raw):", args[1]);

            // 1. 基础指针有效性校验 (排除空指针或明显不是指针的小整数)
            if (args[1].isNull() || parseInt(args[1]) < 0x10000) {
                console.log("args[1]: 空指针或无效地址，跳过读取");
            } else {
                // 2. 内存可读性校验与异常保护
                try {
                    // 检查该地址是否可读
                    const memoryInfo = Process.findRangeByAddress(args[1]);
                    if (memoryInfo && memoryInfo.protection.indexOf('r') !== -1) {
                        // 安全读取 CString
                        const cstr = args[12].readCString();
                        console.log("args[1] (CString):", cstr);
                    } else {
                        console.log("args[1]: 地址不可读 (No Read Permission)");
                    }
                } catch (e) {
                    console.log("args[1]: 读取 CString 失败: " + e.message);
                }
            }

            // 可选：打印调用堆栈
            console.log("调用堆栈:\n" +
                Thread.backtrace(this.context, Backtracer.FUZZY)
                    .map(DebugSymbol.fromAddress)
                    .join("\n")
            );
            console.log("------------------------------");
        },
        onLeave(retval) {
            // 如需查看返回值可在此处理
        }
    });
}

// 入口
function main() {
    waitForModule(SO_NAME, hookTarget);
}

main();

// frida -Un 高德地图 -l 1.js





