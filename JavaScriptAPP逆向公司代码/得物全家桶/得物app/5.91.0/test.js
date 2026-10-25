const soName = "libdewuhelper.so";
// 建议重点 Hook 的偏移：
// 0x1824: 你发现的拼接字符串位置
// 0x69F8: 符号表里的 b64_encode
// 0x5CDD: 你怀疑的 AES 位置
const targetFuncAddrs = [0x1824, 0x69F8, 0x5CDD];

function hookMultipleFunctions() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log(`[!] 找不到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;

    targetFuncAddrs.forEach(offset => {
        // 注意：如果是 ARM 32位且是 Thumb 模式，地址需要 +1
        // 但 Frida 的 Interceptor.attach 通常会自动处理。如果 Hook 不到，尝试 baseAddr.add(offset).or(1)
        const funcPtr = baseAddr.add(offset);

        console.log(`[*] 准备 Hook 偏移 0x${offset.toString(16)} (绝对地址: ${funcPtr})`);

        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                this.offset = offset;
                console.log(`\n[>>>] 进入函数 0x${this.offset.toString(16)}`);

                // 1. 打印调用堆栈 (最重要！帮你找“谁调用的”)
                console.log("[堆栈回溯]:\n" +
                    Thread.backtrace(this.context, Backtracer.ACCURATE)
                    .map(DebugSymbol.fromAddress).join("\n"));

                // 2. 尝试读取前 4 个参数（ARM 传参重点）
                for (let i = 0; i < 4; i++) {
                    let arg = args[i];
                    if (arg.isNull()) continue;

                    // 尝试读取字符串
                    try {
                        let cstr = arg.readCString();
                        if (cstr && cstr.length > 4) {
                            console.log(`  Arg ${i} (String): "${cstr}"`);
                            continue;
                        }
                    } catch (e) {}

                    // 如果不是字符串，打印 HexDump（查看是否为二进制 Key 或明文数组）
                    try {
                        console.log(`  Arg ${i} (Hex): \n${hexdump(arg, { length: 32, header: true, ansi: true })}`);
                    } catch (e) {}
                }
            },
            onLeave: function(retVal) {
                console.log(`[<<<] 离开函数 0x${this.offset.toString(16)}`);
                if (!retVal.isNull()) {
                    // 同样尝试读取返回值
                    try {
                        let retStr = retVal.readCString();
                        if (retStr) console.log(`  返回值 (String): "${retStr}"`);
                    } catch (e) {}
                }
            }
        });
    });
}

// 延迟执行，确保 SO 加载完毕
setTimeout(hookMultipleFunctions, 3000);

// 053d278e191ae5cc9kDashImpl12onFilterPathEP6SkPathRKS0_P11SkStrokeRecPK6SkRectRK8SkMatrix