const soName = "libjgcai.so";

function bypassJgcai() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log(`[-] 未找到 ${soName}，可能尚未加载`);
        return;
    }
    const baseAddr = module.base;
    console.log(`[*] 发现 ${soName}，基址: ${baseAddr}`);

    /**
     * 1. 拦截数据收集函数 sub_12ADC
     * 作用：当加固层尝试记录 "检测到Frida" 或 "检测到Root" 时，强行把结果改为 "正常"。
     */
    const sub_12ADC_addr = baseAddr.add(0x12ADC);
    Interceptor.attach(sub_12ADC_addr, {
        onEnter: function(args) {
            const keyPtr = args[1];
            const valPtr = args[2];
            
            if (!keyPtr.isNull()) {
                const key = keyPtr.readCString();
                // 重点关注：jc(越狱/Root), ed(环境), vm(虚拟机), ab(异常)
                const sensitiveKeys = ["jc", "ed", "vm", "ab", "k", "o", "s", "r"];
                
                if (sensitiveKeys.includes(key)) {
                    // console.log(`[*] 检测到敏感项上报: ${key}，尝试伪造数据...`);
                    // 大部分加固标志位 0 代表安全，1 代表风险。强制改回 0。
                    if (!valPtr.isNull()) {
                        valPtr.writeU8(0); 
                    }
                }
            }
        }
    });

    /**
     * 2. 拦截网络上报函数 sub_165A0
     * 作用：让上报请求直接失效，或者返回“成功”但不真正发包。
     */
    const sub_165A0_addr = baseAddr.add(0x165A0);
    Interceptor.attach(sub_165A0_addr, {
        onEnter: function(args) {
            const url = args[0].readCString();
            if (url && url.indexOf("appjiagu.com") !== -1) {
                console.log(`[!] 拦截到加固请求: ${url}，正在阻断上报。`);
                // 这里可以根据需要进一步操作
            }
        },
        onLeave: function(retval) {
            // 强行返回 1 (通常代表成功)，欺骗调用者以为数据已发送
            retval.replace(0x1);
        }
    });

    /**
     * 3. 拦截退出函数 (防止检测后自杀)
     * 作用：如果加固层本地校验失败尝试 exit(0)，我们拦截它。
     */
    Interceptor.replace(Module.findExportByName(null, "exit"), new NativeCallback(function(status) {
        console.log(`[!] 拦截到进程退出尝试 (exit status: ${status})，强制维持运行。`);
        // 不执行原有的退出
    }, 'void', ['int']));

    console.log(`[*] ${soName} 防护绕过逻辑已注入。`);
}

// 延迟执行，确保 SO 已解密加载
setTimeout(bypassJgcai, 5000);
// # git add test.py
// # git commit -m "add 抓包.py again"
// # git push --set-upstream origin main -f


