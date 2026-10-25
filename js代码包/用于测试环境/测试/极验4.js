function hook_dlopen() {
    // 同时 hook dlopen 和 android_dlopen_ext
    const dlopenSymbols = ['dlopen', 'android_dlopen_ext'];
    
    dlopenSymbols.forEach(symbol => {
        const dlopenAddr = Module.findExportByName(null, symbol);
        if (!dlopenAddr) {
            console.log(`[!] 未找到符号: ${symbol}`);
            return;
        }
        
        console.log(`[+] 开始 hook ${symbol} -> ${dlopenAddr}`);
        Interceptor.attach(dlopenAddr, {
            onEnter: function (args) {
                try {
                    // 不同函数的参数位置不同：
                    // dlopen: args[0] = 路径, args[1] = 标志
                    // android_dlopen_ext: args[0] = 路径, args[1] = 标志, args[2] = extinfo
                    this.fileName = args[0] ? args[0].readCString() : null;
                    this.symbolName = symbol;
                    if (this.fileName) {
                        console.log(`[+] ${symbol} 加载: ${this.fileName}`);
                    }
                } catch (e) {
                    console.log(`[!] onEnter 异常: ${e.message}`);
                }
            },
            onLeave: function (retval) {
                try {
                    if (!this.fileName) return;
                    
                    // 过滤极验相关库
                    if (this.fileName.indexOf("libmsaoaidsec.so") >= 0) {
                        console.log(`[+] 捕获极验库: ${this.fileName}`);
                        console.log(`[+] 加载结果: ${retval != 0 ? "成功" : "失败"}`);
                        
                        // 延迟获取 JNI_OnLoad（确保库已完全加载）
                        setTimeout(() => {
                            const jniOnLoad = Module.getExportByName(this.fileName, 'JNI_OnLoad');
                            if (jniOnLoad) {
                                console.log(`[+] JNI_OnLoad 地址: ${jniOnLoad}`);
                                // 可继续 hook JNI_OnLoad
                                hook_JNI_OnLoad(jniOnLoad, this.fileName);
                            } else {
                                console.log(`[!] 未找到 JNI_OnLoad (可能已加密/混淆)`);
                            }
                        }, 100); // 延迟100ms确保加载完成
                    }
                } catch (e) {
                    console.log(`[!] onLeave 异常: ${e.message}`);
                }
            }
        });
    });
}

// 可选：hook JNI_OnLoad
function hook_JNI_OnLoad(jniOnLoadAddr, libName) {
    if (!jniOnLoadAddr) return;
    Interceptor.attach(jniOnLoadAddr, {
        onEnter: function (args) {
            console.log(`[+] ${libName} JNI_OnLoad 被调用`);
            // 可在这里获取 JNIEnv 等参数
        },
        onLeave: function (retval) {
            console.log(`[+] ${libName} JNI_OnLoad 返回: ${retval}`);
        }
    });
}

// 解决进程提前终止问题：延迟执行 + 忽略异常
setImmediate(() => {
    try {
        hook_dlopen();
        console.log(`[+] Hook 初始化完成`);
    } catch (e) {
        console.log(`[!] Hook 初始化异常: ${e.message}`);
    }
});

// 防止 Frida 会话断开
setInterval(() => {}, 1000);