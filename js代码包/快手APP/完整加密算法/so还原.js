function main() {
    const soName = "libcore.so";
    function hookLogic(baseAddr) {
        console.log(`[+] 成功拦截 libcore.so, 基址: ${baseAddr}`);

        const getClockAddr = baseAddr.add(0x2030);
        Interceptor.attach(getClockAddr, {
            onEnter: function (args) {
                console.log("\n" + "=".repeat(30));
                console.log("[*] getClock 进入");

                // 在 arm64 中：x0:Env, x1:jclass, x2:context, x3:byte[]
                // 重点！你看你之前的 IDA 代码，参数可能是 (env, class, context, data, version)
                // 所以真正的 byte[] 可能在 args[3]
                
                let possibleArgs = [args[2], args[3]]; 

                possibleArgs.forEach((jbyteArray, index) => {
                    try {
                        const len = Java.vm.getEnv().getArrayLength(jbyteArray);
                        if (len > 0 && len < 10000) { // 过滤掉不合理的长度
                            const rawPtr = Java.vm.getEnv().getByteArrayElements(jbyteArray, null);
                            console.log(`[*] 发现有效参数 (Index: ${index+2}, Len: ${len}):`);
                            console.log(hexdump(rawPtr, { length: len > 64 ? 64 : len, header: true }));
                            
                            // 尝试打印字符串明文
                            console.log("[*] 明文预览: " + Memory.readUtf8String(rawPtr, Math.min(len, 100)));
                            
                            Java.vm.getEnv().releaseByteArrayElements(jbyteArray, rawPtr, 0);
                        }
                    } catch (e) {
                        // 忽略错误的参数尝试
                    }
                });
            },
            onLeave: function (retval) {
                // 返回值通常是 x0 中的 jstring 指针
                if (!retval.isNull()) {
                    try {
                        console.log("[<<<] 返回值指针: " + retval);
                        // 强制转换打印
                        Java.perform(() => {
                            var jstr = Java.cast(retval, Java.use("java.lang.String"));
                            console.log("[<<<] 最终 Sig 字符串: " + jstr.toString());
                        });
                    } catch (e) {}
                }
            }
        });

        // 拿盐值 sub_FD8 (0x0FD8)
        const sub_FD8_addr = baseAddr.add(0x0FD8);
        Interceptor.attach(sub_FD8_addr, {
            onLeave: function (retval) {
                if (!retval.isNull()) {
                    console.log("\n[!] sub_FD8 返回 (可能为 Salt):");
                    console.log(hexdump(retval, { length: 32 }));
                    try {
                        console.log("字符串内容: " + retval.readCString());
                    } catch(e){}
                }
            }
        });
    }

    let module = Process.findModuleByName(soName);
    if (module) {
        hookLogic(module.base);
    }
}

Java.perform(main);