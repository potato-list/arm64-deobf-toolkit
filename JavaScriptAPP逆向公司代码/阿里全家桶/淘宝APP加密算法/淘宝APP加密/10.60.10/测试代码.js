const soName = "libsgmainso-6.8.260403.so";
const targetFuncAddrs = [
// 能获取算法  sub_1360CC
// 0x1360CC,
// 0x1189a4,
// 0x11895C,
// 0x37BC0
// 0xD5CE8,
// 0xD4332,
0x159180
// 0xCB426
// 0xCB3DC
// 0x5785C
// 测试
// 0xEB5D8
]
function hookMultipleFunctions() {
    try {
        const module = Process.findModuleByName(soName);
        if (!module) {
            console.log(`[-] 未找到模块: ${soName}`);
            return;
        }
        const baseAddr = module.base;
        let successCount = 0;

        targetFuncAddrs.forEach(offset => {
            try {
                const funcPtr = baseAddr.add(offset);

                // 关键：校验内存是否可读可执行，无效地址直接跳过
                if (!funcPtr.readPointer()) {
                    console.log(`[-] 跳过无效偏移: 0x${offset.toString(16)} (内存不可访问)`);
                    return;
                }

                console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);

                // Hook 核心逻辑，套上独立try/catch，单个Hook失败不影响其他
                Interceptor.attach(funcPtr, {
                    onEnter: function(args) {
                        this.currentOffset = offset;
                        for (let i = 0; i < 20; i++) {
                            try {
                                if (args[i].isNull()) {
                                    continue;
                                }
                                const str = args[i].readCString();
                                if (str === null) continue;
                                console.log(`[偏移 0x${this.currentOffset.toString(16)}] Arg ${i}: "${str}"`);
                            } catch (e) { continue; }
                        }
                    },
                    onLeave: function(retVal) {
                        try {
                            if (!retVal.isNull()) {
                                const retStr = retVal.readCString();
                                console.log(`[偏移 0x${this.currentOffset.toString(16)}] 返回值:`, retStr);
                                if (retStr !== null && retStr.length === 40) {
                                    console.log(`[偏移 0x${this.currentOffset.toString(16)}] [+] 返回值 (len=40): "${retStr}"`);
                                }
                            }
                        } catch (e) {}
                    }
                });
                successCount++;
            } catch (e) {
                // 有问题的偏移量直接跳过，只打印提示不崩溃
                console.log(`[-] 跳过异常偏移: 0x${offset.toString(16)}, 错误: ${e.message}`);
            }
        });

        console.log(`[*] 最终成功 Hook ${successCount} 个函数，跳过无效/异常偏移`);
    } catch (e) {
        console.log(`[-] Hook 总流程异常: ${e.message}`);
    }
}

setTimeout(hookMultipleFunctions, 2000);

// frida -Uf com.taobao.taobao -l 测试代码.js
// frida -Un 淘宝 -l 测试代码.js
// > tb.txt










