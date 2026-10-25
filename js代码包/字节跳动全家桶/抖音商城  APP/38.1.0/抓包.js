const soName = "libsscronet.so";
const targetFuncAddrs = [
    0x3DC4CC  // 你的目标函数偏移
];

function hookMultipleFunctions() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log("[!] 未找到库：" + soName + "，1秒后重试...");
        setTimeout(hookMultipleFunctions, 1000);
        return;
    }

    const baseAddr = module.base;
    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);

        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.currentOffset = offset;
                console.log(`\n[+] 进入函数 偏移 0x${this.currentOffset.toString(16)}`);
            },
            onLeave: function(retval) {
                console.log(`[偏移 0x${this.currentOffset.toString(16)}] 原返回值: ${retval}`);
                
                // 强制改成返回 0
                retval.replace(0);
                
                console.log(`[偏移 0x${this.currentOffset.toString(16)}] ✅ 已强制返回 0`);
            }
        });
    });

    console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
}

setTimeout(hookMultipleFunctions, 3000);