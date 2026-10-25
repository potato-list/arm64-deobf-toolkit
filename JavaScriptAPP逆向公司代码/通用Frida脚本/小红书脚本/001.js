// 零函数封装版：仅抓a1/v10（Frida 17.5.1专用）
// 操作方式：复制全部代码 → 粘贴到Frida交互式控制台执行
var soBase = null;
var callCount = 0;


// 延迟3秒（等抖音加载SO）
setTimeout(function() {
    // 1. 原生找SO基地址（无函数封装）
    var mods = Process.enumerateModulesSync();
    for (var i = 0; i < mods.length; i++) {
        if (mods[i].name == "libsscronet.so") {
            soBase = ptr(mods[i].base);
            console.log("[" + new Date().toLocaleTimeString() + "] ✅ 找到SO基地址：" + soBase);
            break;
        }
    }
    
    if (!soBase) {
        console.log("[" + new Date().toLocaleTimeString() + "] ❌ 未找到libsscronet.so");
        return;
    }
    
    // 2. 计算qword_5FC8F8绝对地址
    var qwordAddr = soBase.add(0x5FC8F8);
    console.log("[" + new Date().toLocaleTimeString() + "] ℹ️ 监控生成函数指针：" + qwordAddr);
    
    // 3. 原生轮询找生成函数（无函数封装）
    var elapsed = 0;
    var timer = setInterval(function() {
        elapsed++;
        if (elapsed >= 120) {
            clearInterval(timer);
            console.log("[" + new Date().toLocaleTimeString() + "] ❌ 轮询超时！进直播间重试");
            return;
        }
        
        var funcAddr = qwordAddr.readPointer();
        if (funcAddr && !funcAddr.isNull() && funcAddr.toInt64() > 0x1000) {
            clearInterval(timer);
            console.log("[" + new Date().toLocaleTimeString() + "] ✅ 找到生成函数：" + funcAddr);
            
            // 4. 原生Hook（无函数封装，仅抓a1/v10）
            Interceptor.attach(funcAddr, {
                onEnter: function(args) {
                    callCount++;
                    var a1 = args[0];
                    var v10 = args[1];
                    
                    // 仅打印a1/v10（无任何加密逻辑）
                    console.log("\n[" + new Date().toLocaleTimeString() + "] ===== 参数 #" + callCount + " =====");
                    console.log("[" + new Date().toLocaleTimeString() + "] a1 十六进制：0x" + a1.toString(16));
                    console.log("[" + new Date().toLocaleTimeString() + "] a1 十进制：" + a1);
                    console.log("[" + new Date().toLocaleTimeString() + "] v10 十六进制：0x" + v10.toString(16));
                    console.log("[" + new Date().toLocaleTimeString() + "] v10 十进制：" + v10);
                    console.log("[" + new Date().toLocaleTimeString() + "] ========================\n");
                },
                onLeave: function(ret) {}
            });
            
            console.log("[" + new Date().toLocaleTimeString() + "] ✅ Hook成功！进直播间触发参数输出");
        } else if (elapsed % 10 === 0) {
            console.log("[" + new Date().toLocaleTimeString() + "] ⚠️ 轮询" + elapsed + "秒，生成函数地址暂未赋值");
        }
    }, 1000);
}, 3000);

// frida -Un 抖音 -l 001.js

