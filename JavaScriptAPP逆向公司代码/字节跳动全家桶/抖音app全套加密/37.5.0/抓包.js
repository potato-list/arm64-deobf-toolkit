const soName = "libsscronet.so";
const targetOffset = 0x3ED568;

function hookFunc() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.error("[!] 找不到模块：" + soName);
        return;
    }
    const base = module.base;
    const funcAddr = base.add(targetOffset);

    console.log("[*] 模块基址: " + base);
    console.log("[*] 目标函数: " + funcAddr);

    // 最干净、最稳定的写法：只改返回值，不破坏堆栈
    Interceptor.attach(funcAddr, {
        onLeave: function (retval) {
            console.log("[+] 原返回值: 0x" + retval.toString(16));
            // ARM64 强制返回 0（最安全，不会闪退）
            this.context.x0 = 0;
            console.log("[✅] 已强制返回 0");
        }
    });

    console.log("[✅] Hook 成功：只修改返回值，不破坏程序");
}

// 立即执行，不延迟
hookFunc();



