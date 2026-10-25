// ==================== 签名与风控全流程追踪脚本 ====================
const soName = "libmetasec_ml.so";

// 关键流程节点偏移定义
const OFFSETS = {
    // SIGN_ENTRY: 0x17700C,     // 1. 网络签名总入口
    // STATE_MACHINE: 0x2E6694,  // 2. 状态机调度与内存寻址
    // PACKING_CORE: 0x2E66B4,   // 3. 结构体与指纹融合
    STRING_ENGINE: 0x358E14   // 4. 哈希链派生与常量输出
};

function safeString(ptr) {
    if (!ptr || ptr.isNull()) return null;
    try {
        var str = ptr.readCString();
        if (str && str.length > 0) return str;
    } catch (e) {}
    return null;
}

function hookPipeline() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.error("[-] 未找到目标 SO: " + soName);
        return;
    }
    const base = module.base;
    console.log(`[+] 已定位模块: ${soName}, 基址: ${base}`);

    // 1. 追踪签名入口：捕获原始请求要素
    Interceptor.attach(base.add(OFFSETS.SIGN_ENTRY), {
        onEnter: function (args) {
            console.log("\n" + "=".repeat(25) + " [1. 触发签名计算入口] " + "=".repeat(25));
            for (let i = 0; i < 8; i++) {
                let str = safeString(args[i]);
                if (str) {
                    if (str.startsWith("http://") || str.startsWith("https://")) {
                        console.log(`[+] 目标请求 URL: ${str}`);
                    } else if (str.length === 32 && /^[0-9a-fA-F]+$/.test(str)) {
                        console.log(`[+] 请求 Body 摘要 (STUB): ${str}`);
                    } else if (str.length > 0 && str.length < 120) {
                        console.log(`[+] 业务上下文参数 [Arg ${i}]: ${str}`);
                    }
                }
            }
            console.log("=".repeat(70));
        }
    });

    // 2. 追踪状态机轮转与内存计算：观察各阶段状态流转
    Interceptor.attach(base.add(OFFSETS.STATE_MACHINE), {
        onEnter: function (args) {
            try {
                let a1 = args[0];
                if (!a1.isNull()) {
                    let v1 = a1.readPointer().readPointer();
                    let dynIdx = v1.readU8();
                    let calcOffset = 8 * dynIdx + 24688;
                    let targetVal = v1.add(calcOffset).readPointer();
                    console.log(`[2. 状态机调度] 状态索引: ${dynIdx} -> 偏移 0x${calcOffset.toString(16)} -> 状态值: ${targetVal}`);
                }
            } catch (e) {}
        }
    });

    // 3. 追踪结构体装配：捕获体检报告明文与密钥要素
    Interceptor.attach(base.add(OFFSETS.PACKING_CORE), {
        onEnter: function (args) {
            for (let i = 0; i < 15; i++) {
                let str = safeString(args[i]);
                if (str) {
                    if (str.indexOf('"cmr"') !== -1 && str.indexOf('"fl"') !== -1) {
                        console.log(`\n[3. 风控结构体组装] 体检明文 JSON:\n${str}`);
                    } else if (str.length === 128 && /^[0-9a-fA-F]+$/.test(str)) {
                        console.log(`[3. 密钥要素提取] 客户端公钥 ClientKey: ${str}`);
                    }
                }
            }
        }
    });

    // 4. 追踪哈希链与 Token 产出出口
    Interceptor.attach(base.add(OFFSETS.STRING_ENGINE), {
        onEnter: function (args) {
            this.inputStr = null;
            for (let i = 0; i < 5; i++) {
                let s = safeString(args[i]);
                if (s && s.length >= 8 && s.length <= 128) {
                    this.inputStr = s;
                    break;
                }
            }
        },
        onLeave: function (retval) {
            if (retval.isNull()) return;
            let outStr = safeString(retval);
            if (outStr && /^[\x20-\x7E]+$/.test(outStr)) {
                if (outStr.length === 32 && /^[0-9a-fA-F]+$/.test(outStr)) {
                    console.log(`[4. 哈希链推导] Input: "${this.inputStr || ''}" -> MD5/Hash: ${outStr}`);
                } else if (outStr.length >= 40 && !outStr.startsWith("http")) {
                    console.log(`\n[+] >>> 最终生成请求头 Token <<<`);
                    console.log(`    Token 密文 (len=${outStr.length}): ${outStr}`);
                    console.log(`    调用栈:\n` + Thread.backtrace(this.context, Backtracer.ACCURATE)
                        .map(DebugSymbol.fromAddress).join("\n") + "\n");
                }
            }
        }
    });

    console.log("[*] 7 参数全链路逆向追踪器已启动...\n");
}

setImmediate(function () {
    setTimeout(hookPipeline, 2000);
});


// frida -Uf  com.ss.android.ugc.aweme -l test指纹.js

