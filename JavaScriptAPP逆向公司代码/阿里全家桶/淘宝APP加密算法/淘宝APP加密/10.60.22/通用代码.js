/**
 * 淘宝 APP (10.60.22) MTOP网关明文与底层安全算法全自动对齐引擎
 * 核心逻辑：基于JNI导出符号动态拦截，彻底解决SO版本迭代、偏移失效问题
 */

// ==================== 配置区 ====================
const soName = "libsgmainso-6.8.260404.so";

// 全局明文路由表：用于缓存 Java 层 MtopRequest 对象的明文数据
// Key: apiName, Value: { version: string, data: string, timestamp: number }
var globalMtopCache = new Map();


// ==================== 1. Java 层：抢先拦截网关并缓存明文 ====================
function initJavaBodyCapturer() {
    Java.perform(function () {
        try {
            var MtopRequest = Java.use("mtopsdk.mtop.domain.MtopRequest");

            // 拦截合法性校验函数（此时 MtopRequest 内部各字段已填充完毕）
            MtopRequest.isLegalRequest.implementation = function () {
                var result = this.isLegalRequest();

                try {
                    var apiName = this.getApiName();
                    var version = this.getVersion();
                    var dataStr = this.getData(); // 明文 JSON 字符串

                    if (apiName && dataStr) {
                        var cacheKey = apiName.trim();
                        globalMtopCache.set(cacheKey, {
                            "version": version,
                            "data": dataStr,
                            "ts": Date.now()
                        });

                        console.log(`[Java网关捕获] API: ${apiName}`);

                        // 内存缓冲区防爆处理
                        if (globalMtopCache.size > 200) {
                            const firstKey = globalMtopCache.keys().next().value;
                            globalMtopCache.delete(firstKey);
                        }
                    }
                } catch (innerErr) {}

                return result;
            };
            console.log("[+] [Java层] 阿里 MTOP 明文拦截网关已成功挂载。");
        } catch (e) {
            console.error("[-] [Java层] MTOP 拦截网关挂载失败: ", e);
        }
    });
}


// ==================== 2. Native 层：动态追踪算法出口并精准对齐 ====================
function hookNativeSignEngine() {
    try {
        const soModule = Process.findModuleByName(soName);
        if (!soModule) {
            console.error(`[-] [Native层] 未找到目标模块 ${soName}，请确认APP已完全启动`);
            return;
        }

        console.log(`[+] [Native层] 成功锁定 ${soName}，开始动态解析签名导出符号...`);

        // 策略：直接拦截无线保镖面向 Java 层的常用符号（免去核对 IDA 偏移的烦恼）
        const exports = soModule.enumerateExports();
        let targetSymbols = [];

        exports.forEach(exp => {
            // 扫描包含 sign, main, wua, vmp, doCommand 的核心导出函数
            if (exp.name.indexOf("main") !== -1 || exp.name.indexOf("sign") !== -1 || exp.name.indexOf("doCommand") !== -1) {
                targetSymbols.push(exp);
            }
        });

        // 如果未找到匹配的导出符号，则保底使用你提供的函数（或根据虚函数计算）
        if (targetSymbols.length === 0) {
            console.log("[!] 未找到标准导出符号，强制启用保底 Hook 机制...");
            // 如果你找到了新的主控偏移，可以填在下面 add(0xXXXX)
            targetSymbols.push({ name: "保底主控函数", address: soModule.base.add(0xcc3d0) });
        }

        targetSymbols.forEach(symbol => {
            console.log(`[*] 正在监控算法核心点: ${symbol.name} -> 地址: ${symbol.address}`);

            Interceptor.attach(symbol.address, {
                onEnter: function(args) {
                    this.currentUrl = "";
                    this.headerLines = [];
                    this.apiNameFound = "";

                    // 步进式扫描当前寄存器传入的参数，提取 URL 和网络要素
                    for (let i = 0; i < 15; i++) {
                        try {
                            if (args[i].isNull()) continue;
                            const str = args[i].readCString();
                            if (!str || str.length < 5) continue;

                            // 1. 抓取 URL
                            if (str.indexOf("http") === 0) {
                                this.currentUrl = str;
                                // 从 URL 中提取 api 字段
                                let apiMatch = str.match(/[&?]api=([^&]+)/i);
                                if (apiMatch && apiMatch[1]) {
                                    this.apiNameFound = decodeURIComponent(apiMatch[1]);
                                }
                            }
                            // 2. 抓取通用 Headers 基础框架
                            else if (str.indexOf("cookie") === 0 || str.indexOf("x-") === 0 || str.indexOf("User-Agent") === 0) {
                                let lines = str.split(/\r?\n/);
                                lines.forEach(l => {
                                    let trimmed = l.trim();
                                    if (trimmed.length > 0) this.headerLines.push(trimmed);
                                });
                            }
                        } catch (e) {
                            continue;
                        }
                    }
                },
                onLeave: function(retVal) {
                    try {
                        if (!this.currentUrl) return; // 如果没有核心网络请求要素，直接放行

                        // 提取算法计算结束返回给 Java 层的“密文算法请求头大块”
                        let algoHeaderString = "";
                        if (!retVal.isNull()) {
                            const retStr = retVal.readCString();
                            if (retStr && retStr.indexOf(":") !== -1) {
                                algoHeaderString = retStr;
                            }
                        }

                        // 【核心碰撞区】实现一个算法对应一个 Data 参数
                        let finalMatchedBody = null;
                        if (this.apiNameFound) {
                            if (globalMtopCache.has(this.apiNameFound)) {
                                let cacheObj = globalMtopCache.get(this.apiNameFound);
                                finalMatchedBody = cacheObj.data; // 成功锁定了对应的明文 Data！
                            }
                        }

                        // 开始动态全自动拼装 cURL
                        console.log(`\n\n==================== [ 算法 联动 成功 ] ====================`);
                        console.log(`[触发接口] : ${this.apiNameFound || "未知API"}`);

                        let curlCmd = `curl -X POST '${this.currentUrl}' \\\n`;

                        // 1. 拼接网关自带的基础 Headers
                        this.headerLines.forEach(line => {
                            if (line.indexOf(':') !== -1) {
                                let parts = line.split(':');
                                curlCmd += `  -H '${parts[0].trim()}: ${parts.slice(1).join(':').trim()}' \\\n`;
                            }
                        });

                        // 2. 拼接本轮算法刚算出来的核心追加头（如著名的 x-sign, x-mini-wua, x-sgext 等）
                        if (algoHeaderString) {
                            let algoLines = algoHeaderString.split(/\r?\n/).map(l => l.trim()).filter(l => l.length > 0);
                            algoLines.forEach(line => {
                                if (line.indexOf(':') !== -1) {
                                    let cIdx = line.indexOf(':');
                                    let key = line.substring(0, cIdx).trim();
                                    let val = line.substring(cIdx + 1).trim().replace(/'/g, "'\\''");
                                    curlCmd += `  -H '${key}: ${val}' \\\n`;
                                }
                            });
                        }

                        // 3. 完美挂载针对此 API 的明文参数 Data
                        if (finalMatchedBody) {
                            let escapedBody = finalMatchedBody.replace(/'/g, "'\\''");
                            curlCmd += `  --data-raw '${escapedBody}' \\\n`;
                        } else {
                            curlCmd += `  --data-raw '{"info": "提示：该算法对应的明文 Data 未在内存同步表中找到"}' \\\n`;
                        }

                        curlCmd += `  --http2`;

                        console.log(`------------------------ 终极全解版 cURL 自动化输出 ------------------------`);
                        console.log(curlCmd);
                        console.log(`----------------------------------------------------------------------------\n\n`);

                    } catch (e) {
                        console.error("[-] cURL 闭环拼装引擎执行异常: ", e);
                    }
                }
            });
        });

    } catch (e) {
        console.error("[-] [Native层] 挂载动态算法监控异常: ", e);
    }
}


// ==================== 3. 统一时序控制 ====================
setImmediate(function () {
    // 优先启动 Java 网关明文采集器
    initJavaBodyCapturer();

    // 延迟 5 秒启动底层安全算法拦截，给淘宝核心安全组件留足解密、释放和初始化时间
    setTimeout(hookNativeSignEngine, 5000);
});