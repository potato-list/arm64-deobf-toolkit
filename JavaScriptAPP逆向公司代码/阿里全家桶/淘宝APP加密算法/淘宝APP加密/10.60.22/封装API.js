/**
 * 淘宝 APP (10.60.22) 全参数高保真 cURL 自动化组装引擎 (Attach/发包拦截完全体)
 */

const soName = "libsgmainso-6.8.260404.so";
const targetFuncAddrs = [ 0xcc3d0 ];

var runtimeContext = {
    apiName: "mtop.taobao.unknown.api",
    data: "{}",
    version: "1.0",
    utdid: "",
    sid: "",
    cookie: "",
    lastUpdated: 0
};

function decodeUrlComponent(str) {
    if (!str) return "";
    return str.replace(/%2B/g, "+").replace(/%2F/g, "/").replace(/%3D/g, "=").replace(/%2b/g, "+").replace(/%2f/g, "/").replace(/%3d/g, "=");
}

// ==================== 1. 终极网络层拦截（直接从发包结构体中抓全量 Header/Cookie） ====================
function initNetworkPacketInterceptor() {
    Java.perform(function () {
        // 尝试定位阿里网络请求的底层实体载体类
        const targetNetworkClasses = [
            "mtopsdk.mtop.network.domain.Request",
            "anet.channel.request.Request",
            "mtopsdk.network.domain.Request"
        ];

        targetNetworkClasses.forEach(function(className) {
            try {
                var RequestClass = Java.use(className);
                // Hook 其构建方法、或获取 Headers 的方法
                var methods = RequestClass.class.getDeclaredMethods();
                methods.forEach(function(m) {
                    var mName = m.getName();
                    // 只要方法返回 Map 或者包含 Headers 相关的获取逻辑
                    if (mName.toLowerCase().indexOf("headers") !== -1 || mName === "getHeaders") {
                        RequestClass[mName].overload().implementation = function() {
                            var headersMap = this[mName]();
                            try {
                                if (headersMap) {
                                    var cookieVal = headersMap.get("Cookie") || headersMap.get("cookie");
                                    if (cookieVal) {
                                        runtimeContext.cookie = cookieVal.toString();
                                    }
                                }
                            } catch(ex){}
                            return headersMap;
                        };
                    }
                });
                console.log(`[+] [底层发包通道] 成功切入网络请求载体: ${className}`);
            } catch(e){}
        });
    });
}

// ==================== 2. Java 层：常规业务实体上下文监听 ====================
function initJavaParamExtractor() {
    Java.perform(function () {
        try {
            var MtopRequest = Java.use("mtopsdk.mtop.domain.MtopRequest");
            MtopRequest.isLegalRequest.implementation = function () {
                var result = this.isLegalRequest();
                try {
                    var api = this.getApiName();
                    var dataStr = this.getData();
                    var v = this.getVersion();

                    if (api && dataStr) {
                        runtimeContext.apiName = api.trim();
                        runtimeContext.data = dataStr;
                        runtimeContext.version = v ? v.trim() : "1.0";
                        runtimeContext.lastUpdated = Date.now();
                        fetchDynamicEnv();
                    }
                } catch (err) {}
                return result;
            };
            console.log("[+] [Java网关层] 业务实体数据明文监听成功");
        } catch (e) {
            console.error("[-] [Java网关层] 初始化失败: ", e);
        }
    });
}

function fetchDynamicEnv() {
    try {
        var UTDevice = Java.use("com.ta.utdid2.device.UTDevice");
        var currentApp = Java.use("android.app.ActivityThread").currentApplication();
        if (currentApp) {
            var context = currentApp.getApplicationContext();
            var utdid = UTDevice.getUtdid(context);
            if (utdid) runtimeContext.utdid = utdid;
        }
    } catch (e) {}

    try {
        var LoginContext = Java.use("com.taobao.tao.login.LoginContext");
        var sid = LoginContext.getSid();
        if (sid) runtimeContext.sid = sid;
    } catch (e) {}
}

// ==================== 3. Native 层：RAW 载荷组装与密文映射洗涤 ====================
function initNativeHookEngine() {
    try {
        const soModule = Process.findModuleByName(soName);
        if (!soModule) return;

        const baseAddr = soModule.base;
        targetFuncAddrs.forEach(offset => {
            const funcPtr = baseAddr.add(offset);
            Interceptor.attach(funcPtr, {
                onEnter: function(args) {
                    let isContextFresh = (Date.now() - runtimeContext.lastUpdated < 3000);
                    let currentApi = isContextFresh ? runtimeContext.apiName : "mtop.taobao.unknown.api";
                    let currentData = isContextFresh ? runtimeContext.data : "{}";
                    let currentV = isContextFresh ? runtimeContext.version : "1.0";

                    let timestamp = Math.floor(Date.now() / 1000);
                    let baseUrl = `https://guide-acs.m.taobao.com/gw/${currentApi}/${currentV}`;

                    let queryParams = [
                        `api=${currentApi}`,
                        `v=${currentV}`,
                        `type=original`,
                        `ttid=600000%40taobao_android_10.60.22`,
                        `m-pv=2.0`,
                        `t=${timestamp}`
                    ];

                    if (runtimeContext.utdid) queryParams.push(`deviceId=${encodeURIComponent(runtimeContext.utdid)}`);
                    if (runtimeContext.sid) queryParams.push(`sid=${encodeURIComponent(runtimeContext.sid)}`);

                    let completeUrl = `${baseUrl}?${queryParams.join("&")}`;
                    let curlCmd = `curl -X POST '${completeUrl}' \\\n`;

                    curlCmd += `  -H 'User-Agent: Mozilla/5.0 (Linux; Android 10; SM-G780G Build/QP1A.190711.020) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Mobile Safari/537.36 MTOP/2.0' \\\n`;
                    curlCmd += `  -H 'Content-Type: application/json;charset=UTF-8' \\\n`;
                    curlCmd += `  -H 'x-appkey: 21646297' \\\n`;
                    curlCmd += `  -H 'x-app-ver: 10.60.22' \\\n`;
                    curlCmd += `  -H 'x-features: 27' \\\n`;
                    curlCmd += `  -H 'x-t: ${timestamp}000' \\\n`;

                    if (runtimeContext.utdid) curlCmd += `  -H 'x-utdid: ${runtimeContext.utdid}' \\\n`;
                    if (runtimeContext.sid) curlCmd += `  -H 'x-sid: ${runtimeContext.sid}' \\\n`;

                    // 写入动态抽取的有效 Cookie
                    if (runtimeContext.cookie && runtimeContext.cookie.length > 5) {
                        curlCmd += `  -H 'Cookie: ${runtimeContext.cookie.replace(/\r?\n/g, "")}' \\\n`;
                    } else {
                        curlCmd += `  -H 'Cookie: [NEED_ATTACH_OR_MANUAL_COOKIE]' \\\n`;
                    }

                    for (let i = 0; i < 20; i++) {
                        try {
                            if (args[i].isNull()) continue;
                            const str = args[i].readCString();
                            if (str === null || str.length < 10) continue;

                            let cleanStr = decodeUrlComponent(str).replace(/'/g, "'\\''").replace(/\r?\n/g, "");

                            if (i === 12) {
                                curlCmd += `  -H 'x-mini-wua: ${cleanStr}' \\\n`;
                            } else if (i === 13) {
                                curlCmd += `  -H 'x-sign: ${cleanStr}' \\\n`;
                            } else if (i === 15) {
                                curlCmd += `  -H 'x-sgext: ${cleanStr}' \\\n`;
                            } else if (i === 18 || i === 19) {
                                curlCmd += `  -H 'x-umt: ${cleanStr}' \\\n`;
                            } else {
                                curlCmd += `  -H 'x-sign-ext-${i}: ${cleanStr}' \\\n`;
                            }
                        } catch (e) {}
                    }

                    let escapedBody = currentData.replace(/'/g, "'\\''");
                    curlCmd += `  -d '${escapedBody}' \\\n`;
                    curlCmd += `  --http2`;

                    console.log(`\n------------------------ [RAW 载荷最终完全体 cURL] ------------------------`);
                    console.log(curlCmd);
                    console.log(`-------------------------------------------------------------------\n`);
                },
                onLeave: function(retVal) {}
            });
        });
    } catch (e) {}
}

// ==================== 4. 协同调度中心 ====================
setImmediate(function () {
    initNetworkPacketInterceptor();
    initJavaParamExtractor();
    setTimeout(initNativeHookEngine, 3500);
});