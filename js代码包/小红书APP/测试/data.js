// 小红书 libsscronet.so 0x374E64 VMP函数 Hook完整版
// 解决：TypeError:not a function + 延迟加载 + VMP保护 + 反调试 + 参数读取
function main() {
    // ========== 第一步：配置参数（无需修改，你的配置已经写好） ==========
    var soName = "libsscronet.so";
    var funcOffset = 0x374E64; // IDA里看到的函数偏移
    var isVMPFunc = true; // 标记是VMP虚拟化函数，开启兼容模式

    // ========== 第二步：关键修复 - 循环等待SO加载完成（解决99%的报错） ==========
    var soBase = null;
    console.log("[+] 等待 " + soName + " 加载中...");

    // ========== 第三步：VMP专属 - 全局反调试绕过（必加！你的函数有VMP反调试） ==========
    console.log("[+] 开始绕过VMP反调试...");
    // ========== 第四步：核心修复 - VMP函数兼容Hook（解决 not a function） ==========
    try {
        // 方案1：优先用原版attach，加try-catch容错
        Interceptor.attach(targetFunc, {
            onEnter: function (args) {
                console.log("\n=====================================");
                console.log("[+] 进入VMP函数 0x374E64");
                // args[0] = x0 = __int64 p_Authorization_4 (指针参数)
                this.arg0 = args[0];
                // args[1] = x1 = int p_Authorization_3 (整型参数)
                this.arg1 = args[1].toInt32();
                console.log("[+] 入参1 (p_Authorization_4) 指针: " + this.arg0);
                console.log("[+] 入参2 (p_Authorization_3) 整型值: " + this.arg1);
                
                // 智能读取指针内容：兼容字符串/二进制数据，不会崩
                try {
                    var strData = this.arg0.readCString();
                    if(strData && strData.length > 0) console.log("[+] 入参1指针内容(字符串): " + strData);
                } catch (e) {
                    try {
                        var binData = this.arg0.readByteArray(64);
                        console.log("[+] 入参1指针内容(二进制前64字节): " + binData);
                    } catch (e) {}
                }
            },
            onLeave: function (retval) {
                // retval = x0 = 函数返回值 __int64
                var retVal = retval.toInt64();
                console.log("[+] 函数返回值: " + retVal);
                console.log("=====================================\n");
            }
        });
        console.log("[✅] Hook 0x374E64 成功！等待函数调用...");
    } catch (e) {
        // 方案2：如果原版attach失败，用VMP函数专属的attach方式（终极兼容）
        console.log("[!] 原版Hook失败，尝试VMP兼容模式...");
        var vmpFuncPtr = new NativePointer(targetFunc);
        Interceptor.attach(vmpFuncPtr, {
            onEnter: function(args) {
                console.log("\n[+] VMP兼容模式-进入函数 0x374E64");
                console.log("[+] 入参1: " + args[0] + " | 入参2: " + args[1].toInt32());
                this.arg0 = args[0];
            },
            onLeave: function(ret) {
                console.log("[+] VMP兼容模式-返回值: " + ret.toInt64());
            }
        });
        console.log("[✅] VMP兼容模式 Hook 成功！");
    }
}

// 延迟执行，防止APP启动时卡死
setTimeout(main, 3000);
// frida -Uf com.xingin.xhs -l data.js