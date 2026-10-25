const soName = "libsgmainso-6.8.260403.so";

// frida -Uf com.taobao.taobao -l 调用.js
function hookEncryptionCore() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log(`[-] 未找到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;
    // 1. Hook 业务入口函数，查看是谁在调用它，以及它返回了什么
        const func_1569C4 = baseAddr.add(0x159180);
    Interceptor.attach(func_1569C4, {
        onEnter: function(args) {
            console.log("\n[!] 进入", func_1569C4);
            // 打印调用栈，直接定位上层逻辑
            console.log('[*] 调用栈:\n' + Thread.backtrace(this.context, Backtracer.ACCURATE)
                .map(DebugSymbol.fromAddress).join('\n'));

            // 保存 a1 寄存器，用于稍后计算虚函数地址
            // this.a1 = args[0];
            this.a1 = args;
            console.log(`[*] 入参明文: ${args[0].readCString()}`)
            // console.log(`[*] 入参明文: ${args[1].readCString()}`)
            // console.log(`[*] 入参明文: ${args[12].readCString()}`);
            // 记录 Arg 12 (明文参数)
            try {
                // console.log(`[*] 入参明文: ${args[300].readCString()}`);
            } catch(e) {}
        },
        onLeave: function(retval) {
            if (retval.isNull()) return;
            try {
                const urlResult = retval.readCString();
                console.log(`[*] 返回值(URL明文): ${urlResult}`);

                // --- 核心修改：追踪虚函数调用 ---
                // v6 = (*(a1 + 224))(a1)
                const vtable = this.a1.readPointer();
                const vfuncAddr = vtable.add(224).readPointer(); // 偏移 0xE0
                console.log(`[+] 发现隐藏虚函数 (可能是真正Hash处): ${vfuncAddr.subtract(baseAddr)} -> ${vfuncAddr}`);

                // 如果这个地址还没被 Hook，可以动态 Hook 它
                hookDynamicFunc(vfuncAddr);
            } catch(e) {}
        }
    });
}


// 用于 Hook 动态发现的虚函数
var hookedVFuncs = new Set();
function hookDynamicFunc(addr) {
    if (hookedVFuncs.has(addr.toString())) return;
    hookedVFuncs.add(addr.toString());

    Interceptor.attach(addr, {
        onEnter: function(args) {
            console.log(`\n[>>>] 进入虚函数计算: ${addr}`);
            // 这里通常处理的是二进制，所以 dump hex
            console.log(hexdump(args[1], { length: 64 }));
        },
        onLeave: function(ret) {
            console.log(`[<<<] 虚函数计算结束，结果: ${ret}`);
        }
    });
}

setTimeout(hookEncryptionCore, 3000);


// frida -Un 淘宝 -l 调用.js

// frida -Uf com.taobao.taobao -l 调用.js










