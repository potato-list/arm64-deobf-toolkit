// ==================== 配置区 ====================

const soName = "libmetasec_ov.so";       // 主加密SO

const watchSoName = "libsscronet.so";    // 指针监控SO

// frida -Uf com.ss.android.ugc.aweme  -l 不能动核心代码.js

const targetFuncAddrs = [
    0x9af80
];

const watchOffsets = [
    0x4CCE00
];
// 全局内存路由器：用于缓存 Java 层明文 Body，实现与 C 层签名一一对应
var globalBodyCache = new Map();
function initJavaBodyCapturer() {
    Java.perform(function () {
        try {
            var targetClass = "com.bytedance.retrofit2.client.Request";
            var isHooked = false;

            // 动态遍历所有的类加载器
            Java.enumerateClassLoaders({
                onMatch: function (loader) {
                    try {
                        // 尝试用当前类加载器寻找目标类
                        if (loader.findClass(targetClass)) {
                            console.log("[+] 成功找到正确的 ClassLoader，正在切换上下文...");
                            // 关键：将 Frida 的类加载器上下文切换为当前找到的 loader
                            Java.classFactory.loader = loader;

                            // 执行具体的 Hook 逻辑
                            doJavaHook();
                            isHooked = true;
                        }
                    } catch (e) {
                        // 没找到会抛异常，直接忽略，继续找下一个 loader
                    }
                },
                onComplete: function () {
                    if (!isHooked) {
                        console.error("[-] 遍历所有 ClassLoader 结束，仍未找到 target 业务类！");
                    }
                }
            });

        } catch (e) {
            console.error("[-] Java 监听器初始化失败: ", e);
        }
    });
}

// 将具体的 Hook 逻辑抽离出来
function doJavaHook() {
    var RetrofitRequest = Java.use("com.bytedance.retrofit2.client.Request");
    RetrofitRequest.getBody.implementation = function () {
        var typedOutput = this.getBody();
        if (typedOutput !== null) {
            try {
                var bos = Java.use("java.io.ByteArrayOutputStream").$new();
                typedOutput.writeTo(bos);
                var bodyString = bos.toString("UTF-8");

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
    console.log("[+] Java 层明文 Body 监听器启动成功，正在静默缓存输入端...");
}



// ==================== 2. 批量 Hook 与 cURL + 动态算法请求头全自动组装引擎 ====================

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

                onEnter: function(args) {

                    this.currentOffset = offset;

                    this.extractedStub = null;



                    this.currentUrl = "";

                    this.headerLines = [];



                    // 1. 遍历底层参数，提取并过滤出原始要素

                    for (let i = 0; i < 20; i++) {

                        try {

                            if (args[i].isNull()) continue;

                            const str = args[i].readCString();

                            if (str === null) continue;



                            if (str.indexOf("http") === 0) {

                                this.currentUrl = str;

                            } else if (str.indexOf("cookie") === 0 || str.indexOf("x-tt") === 0 || str.indexOf("accept") === 0 || str.indexOf("user-agent") === 0 || str.indexOf("User-Agent") === 0) {

                                // 将传入的原始 Headers 按行切分，干净地存入数组，去掉空行

                                let rawLines = str.split(/\r?\n/);

                                for (let j = 0; j < rawLines.length; j++) {

                                    let line = rawLines[j].trim();

                                    if (line.length > 0) {

                                        this.headerLines.push(line);

                                    }

                                }



                                const stubMatch = str.match(/x-ss-stub\r?\n([A-F0-9]{32})/i) || str.match(/x-ss-stub=([A-F0-9]{32})/i);

                                if (stubMatch && stubMatch[1]) {

                                    this.extractedStub = stubMatch[1].toUpperCase();

                                }

                            }

                        } catch (e) {

                            continue;

                        }

                    }

                },

                onLeave: function(retVal) {

                    try {

                        if (!this.currentUrl) return; // 没拿到关键元素，直接放行



                        // 1. 拦截并深度解析函数返回的算法请求头大文本

                        let algoHeaderString = "";

                        if (!retVal.isNull()) {

                            const retStr = retVal.readCString();

                            if (retStr !== null) {

                                algoHeaderString = retStr;

                            }

                        }



                        // 2. 准备碰撞 Java 层明文 Body

                        let matchedBody = null;

                        if (this.extractedStub && globalBodyCache.has(this.extractedStub)) {

                            matchedBody = globalBodyCache.get(this.extractedStub);

                        }



                        console.log(`\n\n==================== [触发加密层出口 0x${this.currentOffset.toString(16)}] ====================`);



                        // 3. 动态判断请求方法 (Method)

                        // 如果有绑定的明文 Body，或者存在 x-ss-stub（一般代表有Body体），则判定为 POST，否则为 GET

                        let isPost = (matchedBody !== null || this.extractedStub !== null);

                        let method = isPost ? "POST" : "GET";



                        // 4. 开始拼装标准 cURL

                        let curlCmd = `curl -X ${method} '${this.currentUrl}' \\\n`;



                        // 5. 解析并拼接原始入参 Headers

                        for (let h = 0; h < this.headerLines.length; h++) {

                            let currentLine = this.headerLines[h];



                            if (currentLine.indexOf(':') !== -1) {

                                let colonIndex = currentLine.indexOf(':');

                                let key = currentLine.substring(0, colonIndex).trim();

                                let val = currentLine.substring(colonIndex + 1).trim();



                                if (val.endsWith(';') && h + 1 < this.headerLines.length && this.headerLines[h+1].indexOf(':') === -1) {

                                    val += " " + this.headerLines[++h];

                                }

                                curlCmd += `  -H '${key}: ${val}' \\\n`;

                            } else {

                                if (h + 1 < this.headerLines.length && this.headerLines[h+1].indexOf(':') === -1) {

                                    let key = currentLine;

                                    let val = this.headerLines[++h];

                                    curlCmd += `  -H '${key}: ${val}' \\\n`;

                                } else {

                                    curlCmd += `  -H '${currentLine}: ' \\\n`;

                                }

                            }

                        }



                        // 6. 完美对齐 So 层算出来的算法头 (如 X-Gorgon/X-Medusa 等)

                        if (algoHeaderString) {

                            let algoLines = algoHeaderString.split(/\r?\n/).map(l => l.trim()).filter(l => l.length > 0);



                            for (let k = 0; k < algoLines.length; k++) {

                                let line = algoLines[k];



                                if (line.indexOf(':') !== -1) {

                                    let cIdx = line.indexOf(':');

                                    let key = line.substring(0, cIdx).trim();

                                    let val = line.substring(cIdx + 1).trim().replace(/'/g, "'\\''");

                                    curlCmd += `  -H '${key}: ${val}' \\\n`;

                                }

                                else if (line.indexOf("X-") === 0 || line.indexOf("x-") === 0) {

                                    let key = line;

                                    if (k + 1 < algoLines.length && algoLines[k+1].indexOf("X-") !== 0 && algoLines[k+1].indexOf("x-") !== 0) {

                                        let val = algoLines[++k].replace(/'/g, "'\\''");

                                        curlCmd += `  -H '${key}: ${val}' \\\n`;

                                    } else {

                                        curlCmd += `  -H '${key}: ' \\\n`;

                                    }

                                }

                            }

                        }



                        // 7. 挂载数据体 (Body)

                        if (matchedBody) {

                            let escapedBody = matchedBody.replace(/'/g, "'\\''");

                            curlCmd += `  --data-raw '${escapedBody}' \\\n`;

                        } else if (this.extractedStub && method === "POST") {

                            // 如果判定是 POST 但没拿到明文体，保底留个 Stub 标记

                            curlCmd += `  -H 'X-SS-STUB: ${this.extractedStub}' \\\n`;

                            curlCmd += `  --data-raw '{"info": "明文Body未被捕获"}' \\\n`;

                        }



                        // 8. 闭合结尾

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



// ==================== 3. 指针监控函数 ====================

function startPointerWatcher() {


}



// ==================== 统一启动 ====================

setImmediate(function () {

    initJavaBodyCapturer();

    setTimeout(hookMultipleFunctions, 3000);

});

// frida -Uf com.ss.android.ugc.aweme  -l 不能动核心代码.js
// frida -Un 红果免费短剧  -l 不能动核心代码.js
// frida -Un TikTok -l 不能动核心代码.js

// frida -Un 抖音  -l 不能动核心代码.js


















