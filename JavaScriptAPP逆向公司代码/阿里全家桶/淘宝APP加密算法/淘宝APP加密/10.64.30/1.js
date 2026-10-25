/**
 *  Hook libsgmainso-6.8.260404.so 中偏移 0x1ECA2C 的函数，打印其入参
 *  使用 waitForModule 确保目标模块加载后执行 hook
 */

const SO_NAME = "libsgmainso-6.8.260602.so";
const OFFSET  = 0xCC570;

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
            console.log("args[0]:", args[0]);
            console.log("args[12] (CString):", args[12].readCString());
            console.log("args[13] (CString):", args[13].readCString());
            
            // 可选：打印调用堆栈，便于定位调用来源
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

// frida -Un 淘宝 -l 1.js


