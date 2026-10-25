// 配置区
const soName = "libmetasec_ml.so";
const watchSoName = "libsscronet.so";    // 指针监控SO
// frida -Uf com.ss.android.ugc.aweme  -l 不能动核心代码.js
const targetFuncAddrs = [
    0x2e01b8
];
const watchOffsets = [
    0x2e01b8
];

// 全局内存路由器用于缓存Java层明文/密文 Body，与 C 层签名一一对应
// key = x-ss-stub (大写 MD5)，value = { raw: Java byte[] , isBinary: bool }
var globalBodyCache = new Map();

//  1. Java 层：抢先拦截并缓存 Body（同时支持明文和二进制）
function initJavaBodyCapturer() {
    Java.perform(function () {
        try {
            var RetrofitRequest = Java.use("com.bytedance.retrofit2.client.Request");
            RetrofitRequest.getBody.implementation = function () {
                var typedOutput = this.getBody();
                if (typedOutput !== null) {
                    try {
                        var bos = Java.use("java.io.ByteArrayOutputStream").$new();
                        typedOutput.writeTo(bos);
                        var bodyBytes = bos.toByteArray();          // 原始字节，永不丢失
                        var bodyLen = bodyBytes.length;

                        // 计算 stub（优先用已有 header，否则自己算 MD5）
                        var stubKey = "";
                        var stubHeader = this.getFirstHeader("x-ss-stub");
                        if (stubHeader !== null) {
                            stubKey = stubHeader.getValue().toUpperCase();
                        } else {
                            var md = Java.use("java.security.MessageDigest").getInstance("MD5");
                            md.update(bodyBytes);
                            var digest = md.digest();
                            var hexString = "";
                            for (var i = 0; i < digest.length; i++) {
                                var hex = (digest[i] & 0xff).toString(16);
                                if (hex.length === 1) hexString += '0';
                                hexString += hex;
                            }
                            stubKey = hexString.toUpperCase();
                        }

                        if (stubKey && bodyLen > 0) {
                            // 判断是否像二进制（简单启发式：含大量不可打印字符）
                            var isBinary = false;
                            try {
                                var strProbe = Java.use("java.lang.String").$new(bodyBytes, "UTF-8");
                                // 如果转成字符串后长度明显变短，或者含有大量 \0 / 控制字符，认为是二进制
                                if (strProbe.length() < bodyLen * 0.8) {
                                    isBinary = true;
                                } else {
                                    for (var k = 0; k < Math.min(bodyLen, 256); k++) {
                                        var b = bodyBytes[k] & 0xff;
                                        if (b < 9 || (b > 13 && b < 32)) {
                                            isBinary = true;
                                            break;
                                        }
                                    }
                                }
                            } catch (e) {
                                isBinary = true;
                            }

                            globalBodyCache.set(stubKey, {
                                raw: bodyBytes,
                                isBinary: isBinary,
                                length: bodyLen
                            });

                            // 防止无限增长
                            if (globalBodyCache.size > 120) {
                                const firstKey = globalBodyCache.keys().next().value;
                                globalBodyCache.delete(firstKey);
                            }
                        }
                    } catch (e) {
                        // 静默
                    }
                }
                return typedOutput;
            };
            console.log("[+] Java 层 Body 监听器启动成功（支持明文 + 二进制）");
        } catch (e) {
            console.error("[-] Java 监听器初始化失败: ", e);
        }
    });
}

//  2. 批量 Hook 与 cURL + 动态算法请求头全自动组装引擎
function hookMultipleFunctions() {
    try {
        const soModule = Process.findModuleByName(soName);
        if (!soModule) {
            console.error("[-] 未找到模块：" + soName);
            return;
        }
        const baseAddr = soModule.base;

        targetFuncAddrs.forEach(offset => {
            const funcPtr = baseAddr.add(offset);
            console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);

            Interceptor.attach(funcPtr, {
                onEnter: function (args) {
                    this.currentOffset = offset;
                    this.extractedStub = null;
                    this.currentUrl = "";
                    this.headerLines = [];

                    for (let i = 0; i < 20; i++) {
                        try {
                            if (args[i].isNull()) continue;
                            const str = args[i].readCString();
                            if (str === null) continue;
                            if (str.indexOf("http") === 0) {
                                this.currentUrl = str;
                            } else if (str.indexOf("cookie") === 0 ||
                                       str.indexOf("x-tt") === 0 ||
                                       str.indexOf("accept") === 0 ||
                                       str.indexOf("user-agent") === 0 ||
                                       str.indexOf("User-Agent") === 0) {

                                let rawLines = str.split(/\r?\n/);
                                for (let j = 0; j < rawLines.length; j++) {
                                    let line = rawLines[j].trim();
                                    if (line.length > 0) {
                                        this.headerLines.push(line);
                                    }
                                }
                                const stubMatch = str.match(/x-ss-stub\r?\n([A-F0-9]{32})/i) ||
                                                  str.match(/x-ss-stub=([A-F0-9]{32})/i);
                                if (stubMatch && stubMatch[1]) {
                                    this.extractedStub = stubMatch[1].toUpperCase();
                                }
                            }
                        } catch (e) {
                            continue;
                        }
                    }
                },

                onLeave: function (retVal) {
                    try {
                        if (!this.currentUrl) return;

                        let algoHeaderString = "";
                        if (!retVal.isNull()) {
                            const retStr = retVal.readCString();
                            if (retStr !== null) {
                                algoHeaderString = retStr;
                            }
                        }

                        // 从缓存取 Body（可能是明文，也可能是加密后的二进制）
                        let matched = null;
                        if (this.extractedStub && globalBodyCache.has(this.extractedStub)) {
                            matched = globalBodyCache.get(this.extractedStub);
                        }

                        console.log(`\n\n [触发加密层出口 0x${this.currentOffset.toString(16)}] `);

                        let isPost = (matched !== null || this.extractedStub !== null);
                        let method = isPost ? "POST" : "GET";

                        let curlCmd = `curl -X ${method} '${this.currentUrl}' \\\n`;

                        // 原始 Headers
                        for (let h = 0; h < this.headerLines.length; h++) {
                            let currentLine = this.headerLines[h];
                            if (currentLine.indexOf(':') !== -1) {
                                let colonIndex = currentLine.indexOf(':');
                                let key = currentLine.substring(0, colonIndex).trim();
                                let val = currentLine.substring(colonIndex + 1).trim();
                                if (val.endsWith(';') && h + 1 < this.headerLines.length &&
                                    this.headerLines[h + 1].indexOf(':') === -1) {
                                    val += " " + this.headerLines[++h];
                                }
                                curlCmd += `  -H '${key}: ${val}' \\\n`;
                            } else {
                                if (h + 1 < this.headerLines.length &&
                                    this.headerLines[h + 1].indexOf(':') === -1) {
                                    let key = currentLine;
                                    let val = this.headerLines[++h];
                                    curlCmd += `  -H '${key}: ${val}' \\\n`;
                                } else {
                                    curlCmd += `  -H '${currentLine}: ' \\\n`;
                                }
                            }
                        }

                        // 算法头
                        if (algoHeaderString) {
                            let algoLines = algoHeaderString.split(/\r?\n/)
                                .map(l => l.trim())
                                .filter(l => l.length > 0);

                            for (let k = 0; k < algoLines.length; k++) {
                                let line = algoLines[k];
                                if (line.indexOf(':') !== -1) {
                                    let cIdx = line.indexOf(':');
                                    let key = line.substring(0, cIdx).trim();
                                    let val = line.substring(cIdx + 1).trim().replace(/'/g, "'\\''");
                                    curlCmd += `  -H '${key}: ${val}' \\\n`;
                                } else if (line.indexOf("X-") === 0 || line.indexOf("x-") === 0) {
                                    let key = line;
                                    if (k + 1 < algoLines.length &&
                                        algoLines[k + 1].indexOf("X-") !== 0 &&
                                        algoLines[k + 1].indexOf("x-") !== 0) {
                                        let val = algoLines[++k].replace(/'/g, "'\\''");
                                        curlCmd += `  -H '${key}: ${val}' \\\n`;
                                    } else {
                                        curlCmd += `  -H '${key}: ' \\\n`;
                                    }
                                }
                            }
                        }

                        // ========== Body 输出（核心修改） ==========
                        if (matched) {
                            let bodyBytes = matched.raw;
                            let isBinary = matched.isBinary;

                            if (isBinary) {
                                // 二进制 / 加密 Body → 用 base64 输出，curl 用 --data-binary @-
                                // 或者直接输出 hex，这里选 base64 更通用
                                let Base64 = Java.use("android.util.Base64");
                                let b64 = Base64.encodeToString(bodyBytes, 2); // NO_WRAP
                                curlCmd += `  --data-binary $'` + b64.replace(/'/g, "'\\''") + `' \\\n`;
                                // 如果你更喜欢 hex，可以改成：
                                // let hex = Array.from(new Uint8Array(bodyBytes)).map(b => b.toString(16).padStart(2,'0')).join('');
                                // curlCmd += `  --data-binary $'` + hex + `' \\\n`;
                            } else {
                                // 普通文本
                                let bodyStr = Java.use("java.lang.String").$new(bodyBytes, "UTF-8").toString();
                                let escapedBody = bodyStr.replace(/'/g, "'\\''");
                                curlCmd += `  --data-raw '${escapedBody}' \\\n`;
                            }
                        } else if (this.extractedStub && method === "POST") {
                            // 真的完全没捕获到，才写提示（但仍然带上 stub）
                            curlCmd += `  -H 'X-SS-STUB: ${this.extractedStub}' \\\n`;
                            curlCmd += `  --data-raw '{"info": "Body未捕获到（可能已被提前释放或非 Retrofit 路径）"}' \\\n`;
                        }

                        curlCmd += `  --http2`;

                        console.log(`------------------------ 终极追加版 cURL 自动拼装输出 ------------------------`);
                        console.log(curlCmd);
                        console.log(`----------------------------------------------------------------------------`);

                    } catch (e) {
                        console.error("[-] cURL 算法追加重构引擎发生内部异常: ", e);
                    }
                }
            });
        });

        console.log(`[*] 成功将【全套算法请求头追加引擎】挂载至模块: ${soName}`);
    } catch (e) {
        console.error("[-] 挂载自动化转换引擎失败：", e);
    }
}

//  3. 指针监控函数（原样保留）
function startPointerWatcher() {
}

//  统一启动
setImmediate(function () {
    initJavaBodyCapturer();
    setTimeout(hookMultipleFunctions, 2000);
});

// frida -Un 抖音 -l 不能动核心代码.js
// frida -Uf com.ss.android.ugc.aweme -l 不能动核心代码.js