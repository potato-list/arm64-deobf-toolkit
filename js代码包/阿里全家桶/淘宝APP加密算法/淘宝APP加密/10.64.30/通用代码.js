const soName = "libsgmainso-6.8.260602.so";

// 常见安全 SDK / 开源算法魔数与名称映射表
const ALGORITHM_MAP = {
    0x0: "MD5",
    0x1: "SHA1",
    0x2: "SHA256",
    0x3: "HMAC-MD5",
    0x4: "HMAC-SHA1",
    0x5: "HMAC-SHA256",
    0x6: "SM3 (国密)",
    0x10: "AES-ECB",
    0x11: "AES-CBC",
    0x12: "AES-GCM",
    0x20: "SM4-CBC",
    0x80: "SG_CUSTOM_SIGN (阿里自定义签名)"
};

// 全局缓存：保存最近一次请求URL，加密函数读取上下文
let globalLatestUrl = "暂无捕获URL";
// 自定义URL过滤关键词，匹配才打印日志，空数组=全部打印
const URL_FILTER_KEYWORDS = ["api.", "sign", "request"];

// 尝试识别数据是否为有效字符串，否则输出 Hex
function safeReadMemory(ptr, len) {
    if (!ptr || ptr.isNull()) return "(null)";
    try {
        const bytes = ptr.readByteArray(len || 64);
        return hexdump(bytes, { offset: 0, length: len || 64, header: false, ansi: false });
    } catch (e) {
        return `<Memory Access Error: ${e.message}>`;
    }
}

// 解析 args 结构体与识别算法，附带当前URL上下文
function parseAlgorithmAndArgs(args, offset) {
    console.log(`\n==================== [当前请求URL] ====================`);
    console.log(`URL: ${globalLatestUrl}`);
    console.log(`\n[+] ==================== [偏移 0x${offset.toString(16)}] 算法 ====================`);

    const arg0 = args[0];
    const arg1 = args[1];

    console.log(`[*] arg0 (Context/ID): ${arg0}`);
    console.log(`[*] arg1 (Data/Key)  : ${arg1}`);

    // 判断 arg0 是否直接为 Algorithm ID 数值
    const arg0Value = arg0.toInt32();
    if (ALGORITHM_MAP[arg0Value]) {
        console.log(`[★] 成功识别算法 [via arg0 Value]: ${ALGORITHM_MAP[arg0Value]} (ID: 0x${arg0Value.toString(16)})`);
    }

    // 读取 arg0 结构体头部（前4字节算法ID）
    try {
        if (!arg0.isNull()) {
            const possibleType = arg0.readU32();
            if (ALGORITHM_MAP[possibleType]) {
                console.log(`[★] 成功识别算法 [via struct arg0->type]: ${ALGORITHM_MAP[possibleType]} (Type: 0x${possibleType.toString(16)})`);
            }
        }
    } catch (e) {}

    // 读取输入明文
    try {
        if (!arg1.isNull()) {
            const str = arg1.readCString();
            if (str && str.length > 0 && str.length < 2048) {
                console.log(`[*] arg1 明文内容字符串: "${str}"`);
            } else {
                console.log(`[*] arg1 Hex 内存Dump:\n${safeReadMemory(arg1, 64)}`);
            }
        }
    } catch (e) {
        console.log(`[*] arg1 Hex 内存Dump:\n${safeReadMemory(arg1, 64)}`);
    }
}

// Hook Java OkHttp/HttpURLConnection 捕获请求URL（安卓通用网络拦截）
function hookNetworkCapture() {
    // OkHttp3 拦截
    try {
        const okhttpClass = Java.use("okhttp3.Request");
        okhttpClass.url.implementation = function () {
            const urlObj = this.url();
            const urlStr = urlObj.toString();
            // 过滤逻辑
            let needPrint = URL_FILTER_KEYWORDS.length === 0;
            for (const key of URL_FILTER_KEYWORDS) {
                if (urlStr.includes(key)) {
                    needPrint = true;
                    break;
                }
            }
            globalLatestUrl = urlStr;
            if (needPrint) {
                console.log(`\n[Network] 捕获请求URL: ${urlStr}`);
            }
            return urlObj;
        };
        console.log("[*] OkHttp URL捕获Hook加载成功");
    } catch (err) {
        console.log(`[-] OkHttp 不存在: ${err.message}`);
    }

    // HttpURLConnection 备用捕获
    try {
        const httpConn = Java.use("java.net.HttpURLConnection");
        httpConn.getURL.implementation = function () {
            const urlObj = this.getURL();
            const urlStr = urlObj.toString();
            globalLatestUrl = urlStr;
            console.log(`\n[Network] HttpURL 请求URL: ${urlStr}`);
            return urlObj;
        };
        console.log("[*] HttpURLConnection Hook加载成功");
    } catch (err) {
        console.log(`[-] HttpURLConnection Hook失败: ${err.message}`);
    }
}

// Hook SO加密算法入口
function hookTargetAlgorithms() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.error(`[-] 未找到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;

    // 目标加密入口偏移
    const offsets = [
        0x148A8C,
        0x27d288
    ];

    offsets.forEach(offset => {
        const targetPtr = baseAddr.add(offset);
        Interceptor.attach(targetPtr, {
            onEnter: function (args) {
                this.offset = offset;
                parseAlgorithmAndArgs(args, offset);
            },
            onLeave: function (retval) {
                console.log(`[<<< 偏移 0x${this.offset.toString(16)}] 函数返回`);
                if (!retval.isNull()) {
                    try {
                        const resStr = retval.readCString();
                        console.log(`返回字符串结果: "${resStr}"`);
                    } catch (e) {
                        console.log(`返回指针地址: ${retval}`);
                        console.log(`返回内存数据:\n${safeReadMemory(retval, 64)}`);
                    }
                }
            }
        });
    });
    console.log(`[*] 算法提取 Hook 启动成功，监控 ${offsets.length} 个核心偏移点。`);
}

// 启动入口
Java.perform(function () {
    hookNetworkCapture();
    setTimeout(hookTargetAlgorithms, 1500);
});


