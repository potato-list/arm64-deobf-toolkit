// ==================== 配置区 ====================
const soName = "libmetasec_ml.so";       // 主加密SO
const targetFuncAddrs = [
    0x27D288
];

// 🎯 【高精准过滤配置】只要包含搜索特征，才会被重构并打印
const targetUrlKeywords = [
    "/reading/bookapi/search/tab/v"
];

// 全局内存路由器：用于缓存 Java 层明文 Body
var globalBodyCache = new Map();
// 兜底路由：用于缓存 Java 层最新请求 the URL
var lastJavaUrl = "";

// ==================== 1. Java 层：抢先拦截并缓存明文 Body 和 URL ====================
function initJavaBodyCapturer() {
    Java.perform(function () {
        try {
            var RetrofitRequest = Java.use("com.bytedance.retrofit2.client.Request");

            RetrofitRequest.getUrl.implementation = function () {
                var url = this.getUrl();
                if (url !== null) {
                    lastJavaUrl = url.toString();
                }
                return url;
            };

            RetrofitRequest.getBody.implementation = function () {
                var typedOutput = this.getBody();
                if (typedOutput !== null) {
                    try {
                        var bos = Java.use("java.io.ByteArrayOutputStream").$new();
                        typedOutput.writeTo(bos);
                        var bodyString = bos.toString("UTF-8");

                        var urlObj = this.getUrl();
                        if (urlObj !== null) {
                            lastJavaUrl = urlObj.toString();
                        }

                        var stubKey = "";
                        var stubHeader = this.getFirstHeader("x-ss-stub");
                        if (stubHeader !== null) {
                            stubKey = stubHeader.getValue().toUpperCase();
                        } else {
                            var md = Java.use("java.security.MessageDigest").getInstance("MD5");
                            md.update(Java.use("java.lang.String").$new(bodyString).getBytes("UTF-8"));
                            var digest = md.digest();
                            var hexString = "";
                            for (var i = 0; i < digest.length; i++) {
                                var hex = (digest[i] & 0xff).toString(16);
                                if (hex.length === 1) hexString += '0';
                                hexString += hex;
                            }
                            stubKey = hexString.toUpperCase();
                        }
                        if (stubKey && bodyString) {
                            globalBodyCache.set(stubKey, bodyString);
                            if (globalBodyCache.size > 100) {
                                const firstKey = globalBodyCache.keys().next().value;
                                globalBodyCache.delete(firstKey);
                            }
                        }
                    } catch (e) {}
                }
                return typedOutput;
            };
        } catch (e) {}
    });
}

// ==================== Helper: 针对无冒号单行大文本的硬核切分清洗器 ====================
function parseRawHeadersStrong(rawString) {
    let map = new Map();
    if (!rawString) return map;

    // 🔥 核心修复：针对字节系底层 SO 吐出的无换行、无冒号粘连文本进行强行规范化
    let normalized = rawString
        // 1. 先修复标准的带冒号前缀
        .replace(/\b(cookie|user-agent|accept|x-ss-req-ticket|x-reading-request|s-trace-span-id|authorization|passport-sdk-version|x-tt-trace-id):/gi, "\n$1:")
        // 2. 重点：针对粘连在一起且可能没有冒号的核心算法名，强行切断并补齐换行与冒号
        .replace(/\b(accept-encoding)(gzip)/gi, "\n$1: $2")
        .replace(/\b(cookie)(\s+|$)/gi, "\n$1: ")
        .replace(/\b(x-argus)\b:?/gi, "\nx-argus:")
        .replace(/\b(x-gorgon)\b:?/gi, "\nx-gorgon:")
        .replace(/\b(x-helios)\b:?/gi, "\nx-helios:")
        .replace(/\b(x-khronos)\b:?/gi, "\nx-khronos:")
        .replace(/\b(x-ladon)\b:?/gi, "\nx-ladon:")
        .replace(/\b(x-medusa)\b:?/gi, "\nx-medusa:");

    let lines = normalized.split(/\r?\n/);
    let lastKey = null;

    for (let i = 0; i < lines.length; i++) {
        let line = lines[i].trim();
        if (line.length === 0) continue;

        let colonIndex = line.indexOf(':');
        if (colonIndex !== -1) {
            let key = line.substring(0, colonIndex).trim().toLowerCase();
            let val = line.substring(colonIndex + 1).trim();
            if (key) {
                map.set(key, val);
                lastKey = key;
            }
        } else {
            // 如果某行没有冒号，它必然是上一个超长密文算法（如 X-Medusa）的粘连后半段，补回给上一个键
            if (lastKey && map.has(lastKey)) {
                let prevVal = map.get(lastKey);
                map.set(lastKey, prevVal + line);
            }
        }
    }
    return map;
}

// ==================== 2. C 层出口解密全吞吐引擎 ====================
function hookMultipleFunctions() {
    try {
        const soModule = Process.findModuleByName(soName);
        if (!soModule) return;

        const baseAddr = soModule.base;
        targetFuncAddrs.forEach(offset => {
            const funcPtr = baseAddr.add(offset);

            Interceptor.attach(funcPtr, {
                onEnter: function(args) {
                    this.passivelySavedUrl = lastJavaUrl;
                    this.backupInbound = "";
                    for (let i = 0; i < 5; i++) {
                        try {
                            if (args[i].isNull()) continue;
                            let s = args[i].readCString();
                            if (s && s.length > 5 && s.indexOf("http") !== 0) {
                                this.backupInbound += "\n" + s;
                            }
                        } catch(e){}
                    }
                },
                onLeave: function(retVal) {
                    try {
                        let algoHeaderString = "";
                        if (!retVal.isNull()) {
                            try {
                                const retStr = retVal.readCString();
                                if (retStr !== null) {
                                    algoHeaderString = retStr;
                                }
                            } catch(e){}
                        }

                        let fullTextChunk = this.backupInbound + "\n" + algoHeaderString;

                        let finalUrl = this.passivelySavedUrl;
                        let urlMatch = fullTextChunk.match(/https?:\/\/[^\s']+/i);
                        if (urlMatch && urlMatch[0]) {
                            finalUrl = urlMatch[0];
                        }

                        if (!finalUrl) return;

                        let isSearchTarget = false;
                        for (let k = 0; k < targetUrlKeywords.length; k++) {
                            if (finalUrl.indexOf(targetUrlKeywords[k]) !== -1) {
                                isSearchTarget = true;
                                break;
                            }
                        }
                        if (!isSearchTarget) return;

                        // 解析清洗粘连文本
                        let finalHeaderMap = parseRawHeadersStrong(fullTextChunk);

                        let extractedStub = null;
                        let stubMatch = fullTextChunk.match(/x-ss-stub[:= ]*([A-F0-9]{32})/i);
                        if (stubMatch && stubMatch[1]) {
                            extractedStub = stubMatch[1].toUpperCase();
                        }

                        let matchedBody = null;
                        if (extractedStub && globalBodyCache.has(extractedStub)) {
                            matchedBody = globalBodyCache.get(extractedStub);
                        } else if (finalHeaderMap.has("x-ss-stub")) {
                            let stubFromHeader = finalHeaderMap.get("x-ss-stub").toUpperCase();
                            if (globalBodyCache.has(stubFromHeader)) {
                                matchedBody = globalBodyCache.get(stubFromHeader);
                            }
                        }

                        let isPost = (matchedBody !== null || extractedStub !== null || finalHeaderMap.has("x-ss-stub"));
                        let method = isPost ? "POST" : "GET";

                        // 🌟 核心要求：去除控制台包装旗帜，直接开始干净拼接 cURL
                        let curlCmd = `curl -X ${method} '${finalUrl}' \\\n`;

                        finalHeaderMap.forEach((val, key) => {
                            if (key.indexOf('http') === 0 || key.length < 2 || key.indexOf('/') !== -1) return;

                            let formattedKey = key;
                            if (key.startsWith('x-')) {
                                // 强制完美对齐算法大写外观
                                formattedKey = 'X-' + key.substring(2).charAt(0).toUpperCase() + key.substring(3);
                            } else {
                                formattedKey = key.split('-').map(part => part.charAt(0).toUpperCase() + part.slice(1)).join('-');
                            }

                            let escapedVal = val.replace(/'/g, "'\\''");
                            curlCmd += `  -H '${formattedKey}: ${escapedVal}' \\\n`;
                        });

                        if (matchedBody) {
                            let escapedBody = matchedBody.replace(/'/g, "'\\''");
                            curlCmd += `  --data-raw '${escapedBody}' \\\n`;
                        }

                        curlCmd += `  --http2`;

                        // 直接输出最纯净的结果
                        console.log("\n" + curlCmd + "\n");

                    } catch (e) {}
                }
            });
        });
    } catch (e) {}
}

// ==================== 统一启动 ====================
setImmediate(function () {
    initJavaBodyCapturer();
    setTimeout(hookMultipleFunctions, 3000);
});




