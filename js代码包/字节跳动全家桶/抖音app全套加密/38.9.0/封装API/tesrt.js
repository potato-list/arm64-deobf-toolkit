// ==================== 核心配置区 ====================
const soName = "libmetasec_ml.so";
const targetFuncAddrs = [ 0x2c7148 ];

var globalBodyCache = new Map();
var signResultQueue = []; // 长效高速队列

rpc.exports = {
    getLatestSignature: function () {
        if (signResultQueue.length > 0) {
            var temp = signResultQueue.shift();
            return {
                "status": "success",
                "data": temp,
                "remaining": signResultQueue.length
            };
        }
        return { "status": "empty", "msg": "真机流水队列目前为空。请在手机上滑动刷新抖音首页或商城触发流量！" };
    }
};

// Java 层拦截并缓存明文 Body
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
                        }
                    } catch (e) {}
                }
                return typedOutput;
            };
        } catch (e) {}
    });
}

// C 层拦截引擎（带长效异步探测机制）
function verifyAndHookEngine() {
    try {
        const soModule = Process.findModuleByName(soName);

        // 【核心修复】：如果当前瞬间 SO 还没被系统加载入内存，绝不 Return 退出，而是等待 200ms 后继续探测！
        if (!soModule) {
            setTimeout(verifyAndHookEngine, 200);
            return;
        }

        const baseAddr = soModule.base;
        targetFuncAddrs.forEach(offset => {
            const funcPtr = baseAddr.add(offset);

            Interceptor.attach(funcPtr, {
                onEnter: function(args) {
                    this.currentUrl = "";
                    this.rawHeadersText = "";
                    this.extractedStub = null;

                    for (let i = 0; i < 20; i++) {
                        try {
                            if (args[i].isNull()) continue;
                            const str = args[i].readCString();
                            if (str === null) continue;

                            if (str.indexOf("http") === 0) {
                                this.currentUrl = str;
                            } else if (str.indexOf("cookie") !== -1 || str.indexOf("x-tt") !== -1 || str.indexOf("user-agent") !== -1 || str.indexOf("User-Agent") !== -1) {
                                this.rawHeadersText += str + "\n";
                                const stubMatch = str.match(/x-ss-stub\r?\n([A-F0-9]{32})/i) || str.match(/x-ss-stub=([A-F0-9]{32})/i);
                                if (stubMatch && stubMatch[1]) {
                                    this.extractedStub = stubMatch[1].toUpperCase();
                                }
                            }
                        } catch (e) { continue; }
                    }
                },
                onLeave: function(retVal) {
                    try {
                        let algoHeaderString = "";
                        if (!retVal.isNull()) {
                            const retStr = retVal.readCString();
                            if (retStr !== null) algoHeaderString = retStr;
                        }

                        if (!algoHeaderString) return;

                        let matchedBody = null;
                        if (this.extractedStub && globalBodyCache.has(this.extractedStub)) {
                            matchedBody = globalBodyCache.get(this.extractedStub);
                        }

                        var finalUrl = this.currentUrl || "https://aweme.snssdk.com/motor/保底动态拦截URL";

                        var packet = {
                            "url": finalUrl,
                            "method": (matchedBody !== null || this.extractedStub !== null) ? "POST" : "GET",
                            "input_headers_raw": this.rawHeadersText,
                            "algo_headers_raw": algoHeaderString,
                            "body": matchedBody || ""
                        };

                        signResultQueue.push(packet);
                        if (signResultQueue.length > 300) {
                            signResultQueue.shift();
                        }

                        // 向 Python 控制台发送捕获成功的显式标志
                        send({ type: "log", payload: "[+] [成功打通] 加密头已成功塞入真机流水线队列！" });

                    } catch (e) {
                        console.error("[-] 出口回调异常: ", e);
                    }
                }
            });
        });
        send({ type: "log", payload: "[+] [核心阻断解除] 拦截引擎已完美咬合 libmetasec_ml.so 内存域！" });
    } catch (e) {
        setTimeout(verifyAndHookEngine, 200);
    }
}

// 启动执行
setImmediate(function () {
    initJavaBodyCapturer();
    verifyAndHookEngine(); // 开始顽固死守探测
});