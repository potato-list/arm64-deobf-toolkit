function hook_core_algo() {
    // 1. 替换为你真实的 So 名称，例如 "libmetasec_ml.so"
    var soName = "libmetasec_ml.so"; 
    var soBase = Module.findBaseAddress(soName);
    
    if (soBase) {
        console.log("[+] 成功找到 So 基址: " + soBase);
        
        // 2. 动态计算绝对地址：基址 + IDA中的偏移
        var targetAddr = soBase.add(0x2A3BE0); 
        console.log("[+] 目标函数绝对地址: " + targetAddr);
        
        Interceptor.attach(targetAddr, {
            onEnter: function(args) {
                console.log("[+] ---------- sub_2A3BE0 被成功触发！ ----------");
                // 打印前 64 字节入参明文
                try {
                    console.log(hexdump(args[0], { length: 64, header: true, answers: true }));
                } catch(e) {
                    console.log("[-] 无法读取参数内存: " + e);
                }
            },
            onLeave: function(retval) {
                console.log("[+] 函数返回，返回值: " + retval);
            }
        });
    } else {
        console.log("[-] 未找到 So: " + soName + "，请确认名字是否正确，或 So 是否还未加载。");
    }
}

// 确保在 So 加载后执行
setImmediate(hook_core_algo);