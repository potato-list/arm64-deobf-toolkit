const CONFIG = {
    SO_NAME: "libsscronet.so",
    QWORD_5FC900_OFFSET: 0x5FC900,
    OFFSETS: { SUB_37CE10: 0x37CE10 },
    TARGET_HEADERS: ["X-Perseus", "X-Medusa", "X-Argus", "X-Helios", "X-Ladon", "X-Khronos", "X-Gorgon", "X-Cylons"],
    XCylons_SAMPLE_VALUE: "qiqGywL0U8Ytev5nlTt0Iaxk"
};

let SO_BASE = null;
function readDouyinString(strStructPtr) {
    try {
        if (strStructPtr.isNull()) return null;
        const strAddr = strStructPtr.readPointer();
        const strLen = strStructPtr.add(8).readU64();
        if (strAddr.isNull() || strLen <= 0 || strLen > 1024) return null;
        return strAddr.readUtf8String(strLen);
    } catch (e) {
        return null;
    }
}

function getSoBase(soName) {
    const modules = Process.enumerateModules();
    for (const module of modules) {
        if (module.name.includes(soName)) {
            console.log(`✅ SO基址: ${module.base} (0x${module.base.toString(16)})`);
            return module.base;
        }
    }
}
function hookSub37CE10() {
    if (!SO_BASE) return;
    const funcAddr = SO_BASE.add(CONFIG.OFFSETS.SUB_37CE10);
    Interceptor.attach(funcAddr, {
        onEnter: function(args) {
            try {
                const headerKey = readDouyinString(args[1]);
                const headerValue = readDouyinString(args[2]);
                
                if (headerKey && CONFIG.TARGET_HEADERS.some(t => headerKey.includes(t))) {
                    // 只打印核心堆栈信息，避免访问受保护内存
                    const pc = this.context.pc;
                    const lr = this.context.lr || this.context.x30;
                    const sp = this.context.sp;
                    
                    console.log("\n=====================================");
                    console.log(`[${headerKey} 调用堆栈]`);
                    console.log(`SO基址: 0x${SO_BASE.toString(16)}`);
                    console.log(`当前函数(PC): 0x${pc.toString(16)} (偏移: 0x${pc.sub(SO_BASE).toString(16)})`);
                    console.log(`调用函数(LR): 0x${lr.toString(16)} (偏移: 0x${lr.sub(SO_BASE).toString(16)})`);
                    console.log(`栈指针(SP): 0x${sp.toString(16)}`);
                    console.log(`键值: ${headerKey} = ${headerValue || "空"}`);
                    console.log("=====================================\n");
                }
            } catch (e) { /* 忽略错误，避免崩溃 */ }
        }
    });
    console.log(`✅ Hook启动: SUB_37CE10 (0x${funcAddr.sub(SO_BASE).toString(16)})`);
}
function hookTransitFunction() {
    if (!SO_BASE) return;
    const transitFuncAddr = SO_BASE.add(0x477cf0);
    console.log(`✅ 开始Hook中转函数: 0x${transitFuncAddr.toString(16)} (偏移: 0x477cf0)`);
    
    Interceptor.attach(transitFuncAddr, {
        onEnter: function(args) {
            console.log("\n=====================================");
            console.log(`[🔄 中转函数调用] 0x477cf0`);
            console.log(`参数0: ${args[0]} | 参数1: ${args[1]} | 参数2: ${args[2]}`);
            console.log(`PC: 0x${this.context.pc.toString(16)}`);
            console.log(`LR (上层调用者): 0x${(this.context.lr || this.context.x30).toString(16)}`);
            // LR地址就是更上层的函数，大概率包含生成逻辑
            const upperFuncOffset = (this.context.lr || this.context.x30).sub(SO_BASE);
            console.log(`上层函数偏移: 0x${upperFuncOffset.toString(16)}`);
            console.log("=====================================\n");
        }
    });
}
// 9.67.7：Hook生成函数指针，定位真正的生成函数
function findGenerateFunctionByPointer() {
    // 1. 先找到qword_5FC900的内存地址（需要先获取libsscronet.so的基址）
    const moduleBase = ptr("0x78e6402000"); // 你的libsscronet.so基址
    const funcPtrAddr = moduleBase.add(0x5FC900); // qword_5FC900的偏移
    
    console.log(`✅ 监控生成函数指针: 0x${funcPtrAddr.toString(16)}`);

    // 2. Hook atomic_load读取这个指针的行为
    Interceptor.attach(Module.findExportByName(null, "atomic_load"), {
        onEnter: function(args) {
            // 检查是否读取的是qword_5FC900
            if (args[0].equals(funcPtrAddr)) {
                console.log("\n=====================================");
                console.log(`[🔍 读取生成函数指针]`);
                console.log(`指针地址: 0x${args[0].toString(16)}`);
                // 读取指针指向的生成函数地址
                const generateFunc = funcPtrAddr.readPointer();
                console.log(`生成函数地址: 0x${generateFunc.toString(16)}`); // 这就是0x79c0f6d00c
                this.isTarget = true;
            } else {
                this.isTarget = false;
            }
        },
        onLeave: function(retval) {
            if (this.isTarget) {
                console.log(`生成函数指针返回值: 0x${retval.toString(16)}`);
                console.log("=====================================\n");
                
                // 3. 立即Hook这个生成函数
                const generateFunc = retval;
                hookRealGenerateFunction(generateFunc);
            }
        }
    });

    
    // 4. Hook生成函数的调用（捕获参数和返回值）
    function hookRealGenerateFunction(funcAddr) {
        if (funcAddr.isNull() || funcAddr.equals(ptr(0))) return;
        
        console.log(`✅ 开始Hook真正的生成函数: 0x${funcAddr.toString(16)}`);
        Interceptor.attach(funcAddr, {
            onEnter: function(args) {
                console.log("\n=====================================");
                console.log(`[🔥 生成函数被调用] 0x${funcAddr.toString(16)}`);
                console.log(`参数0: 0x${args[0].toString(16)}`);
                console.log(`参数1: 0x${args[1].toString(16)}`);
                console.log(`参数2: 0x${args[2].toString(16)}`);
                console.log(`参数3: 0x${args[3].toString(16)}`);
                this.args0 = args[0];
                this.args1 = args[1];
            },
            onLeave: function(retval) {
                console.log(`[生成函数返回值] 0x${retval.toString(16)}`);
                try {
                    const headerData = retval.readCString(200);
                    console.log(`生成的加密头内容: ${headerData}`);
                } catch (e) {
                    const binData = retval.readByteArray(64);
                    console.log(`生成的二进制数据: ${hexdump(binData)}`);
                }

                console.log("=====================================\n");
            }
        });
    }
}
function main() {
    SO_BASE = getSoBase(CONFIG.SO_NAME);
    if (SO_BASE) {
        hookSub37CE10();
        hookTransitFunction();
        findGenerateFunctionByPointer();

    }
}

setImmediate(main);
