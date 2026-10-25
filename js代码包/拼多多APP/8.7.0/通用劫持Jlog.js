setImmediate(function() {
    console.log("[*] 开始监控 JNI 字符串生成接口 (NewStringUTF)...");

    // 动态寻找当前进程的 JNIEnv 虚函数表
    const env = Java.vm.getEnv();
    const handle = env.handle.readPointer();
    
    // NewStringUTF 在 JNIEnv 虚函数表中的索引是 167 (ARM64 物理偏移为 167 * 8)
    const newStringUTF_addr = handle.add(167 * Process.pointerSize).readPointer();

    const TARGET_SO = "libpdd_secure.so";

    Interceptor.attach(newStringUTF_addr, {
        onEnter: function(args) {
            try {
                // ====== 🛠️ 核心修改：精准过滤调用源头 ======
                // this.returnAddress 是当前函数执行完后要返回的地址，即调用 NewStringUTF 的上一级 Native 地方
                const callerAddr = this.returnAddress;
                const module = Process.findModuleByAddress(callerAddr);
                
                // 如果找不到模块，或者找到的模块名字不是我们想要的，直接放行，不执行任何打印
                if (!module || module.name !== TARGET_SO) {
                    return; 
                }
                // ==========================================

                // args[1] 是传入的带有 CString 签名的 C 字符串指针
                if (args[1] && !args[1].isNull()) {
                    const cstr = args[1].readCString();
                    
                    if (cstr) {
                        // 🛠️ 【新增】在此处定义你想要的长度过滤条件 (例如：长度小于等于 30)
                        const isLengthMatch = cstr.length >= 120; 

                        // 🔍 原有的字符串内容匹配条件
                        const isContentMatch = cstr.startsWith("c7f74f5a35d0478f9e6833490bb348e4") || 
                                               cstr.indexOf("565b") !== -1 || 
                                               cstr.startsWith("x-mini-wua");

                        // 💡 组合条件：只要满足【内容匹配】或者【长度匹配】，就触发打印
                        if (isContentMatch || isLengthMatch) {
                            
                            // 计算相对偏移，方便你去 IDA 对应位置分析
                            const relativeOffset = callerAddr.sub(module.base);

                            console.log(`\n[🔥 JNI 出口截获最终密文] 来自模块: ${module.name} (相对偏移: ${relativeOffset})`);
                            console.log(`内容: ${cstr} (当前长度: ${cstr.length})`);
                            
                            // --- 循环读取并打印 20 个 args 寄存器/堆栈值 ---
                            console.log(`[*] 触发上下文中的前 20 个参数/寄存器快照:`);
                            for (let i = 0; i < 20; i++) {
                                try {
                                    console.log(`    args[${i}]: ${args[i]}`);
                                } catch (err) {
                                    break; 
                                }
                            }

                            // --- 修复防闪退逻辑：改为 FUZZY 并加上独立的 try-catch ---
                            console.log('\n[*] 真实来源调用栈:');
                            try {
                                const backtraceStr = Thread.backtrace(this.context, Backtracer.FUZZY)
                                    .map(DebugSymbol.fromAddress)
                                    .join('\n');
                                console.log(backtraceStr);
                            } catch (stackErr) {
                                console.log("[-] 警告：堆栈回溯失败，已跳过以防止崩溃。");
                            }
                            
                            console.log(`--------------------------------------------------`);
                        }
                    }
                }
            } catch(e) {
                // 捕获可能由于 args[1] 读取引发的异常
            }
        }
    });
});


// frida -Uf com.xunmeng.pinduoduo -l 字节跳动通用代码.js
// frida -Uf com.xunmeng.pinduoduo -l 通用Frida.js
// frida -Uf com.xunmeng.pinduoduo -l 通用劫持Jlog.js
// com.xunmeng.pinduoduo