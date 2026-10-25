// ==================== 配置区 ====================
const soName = "libmetasec_ml.so";       // 主加密SO
const targetFuncAddrs = [
    0x27D288
];

// 🎯 【高精准过滤配置】只要包含搜索特征，才会被重构并打印
const targetUrlKeywords = [
    "/reading/bookapi/search/tab/v"
];

// 🤖 【自动化配置区】你想自动搜索的关键字
const autoSearchKeywords = ["武侠", "翻身"];
var currentSearchIndex = 0;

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

// ==================== 2. 核心自动化触发引擎：修复 getRootViews 兼容性 ====================
function startAutoSearchEngine() {
    Java.perform(function () {
        console.log("[+] 自动化双阶段搜索引擎已就绪（Activity 根视图适配版）...");

        setInterval(function() {
            Java.scheduleOnMainThread(function() {
                try {
                    // 🎯 绕过 WindowManagerGlobal，通过当前线程的 Activity 链条获取 DecorView
                    var ActivityThread = Java.use("android.app.ActivityThread");
                    var currentActivityThread = ActivityThread.currentActivityThread();
                    var mActivities = currentActivityThread.mActivities.value;
                    var it = mActivities.values().iterator();

                    var topDecorView = null;
                    while (it.hasNext()) {
                        var activityRecord = it.next();
                        var activity = activityRecord.activity.value;
                        if (activity && !activity.isFinishing()) {
                            var window = activity.getWindow();
                            if (window) {
                                topDecorView = window.getDecorView();
                            }
                        }
                    }

                    if (!topDecorView) {
                        return; // 如果未找到当前活跃窗口，等待下一次循环
                    }

                    var word = autoSearchKeywords[currentSearchIndex];

                    // 优先尝试寻找输入框进行文本填入并搜索
                    var foundEditText = findAndActionEditText(topDecorView, word);

                    if (foundEditText) {
                        // 成功输入并触发搜索后，轮巡切换下一个词
                        currentSearchIndex = (currentSearchIndex + 1) % autoSearchKeywords.length;
                    } else {
                        // 如果没有在当前视图树中找到 EditText，说明在首页，执行点击搜索栏入口
                        findAndClickSearchButton(topDecorView);
                    }

                } catch (err) {
                    console.error("[-] 自动化引擎运行异常: ", err);
                }
            });
        }, 6000); // 每 6 秒执行一次状态检测与指令下发
    });
}

// 辅助函数 A：寻找首页的搜索框入口并模拟点击
function findAndClickSearchButton(view) {
    if (!view) return false;
    var ViewGroup = Java.use("android.view.ViewGroup");
    var TextView = Java.use("android.widget.TextView");

    if (view instanceof TextView || view.$className === "android.widget.TextView") {
        var text = Java.cast(view, TextView).getText();
        if (text && (text.toString().indexOf("搜索") !== -1 || text.toString().indexOf("想看") !== -1)) {
            view.performClick();
            console.log("[🤖 自动执行] 成功点击首页【搜索入口】组件，等待打开搜索页面...");
            return true;
        }
    }

    try {
        var resIdName = view.getResources().getResourceEntryName(view.getId());
        if (resIdName && (resIdName.indexOf("search") !== -1 || resIdName.indexOf("feed_search") !== -1)) {
            view.performClick();
            console.log(`[🤖 自动执行] 通过 ID [${resIdName}] 成功点击【搜索栏】...`);
            return true;
        }
    } catch(e) {}

    if (view instanceof ViewGroup || view.$className.indexOf("ViewGroup") !== -1 || view.$className.indexOf("Layout") !== -1) {
        var group = Java.cast(view, ViewGroup);
        var count = group.getChildCount();
        for (var i = 0; i < count; i++) {
            if (findAndClickSearchButton(group.getChildAt(i))) {
                return true;
            }
        }
    }
    return false;
}

// 辅助函数 B：在搜索页面中寻找文本输入框，写入剧名并触发网络搜索
function findAndActionEditText(view, text) {
    if (!view) return false;
    var ViewGroup = Java.use("android.view.ViewGroup");
    var EditText = Java.use("android.widget.EditText");

    if (view.$className === "android.widget.EditText" || view instanceof EditText) {
        var editText = Java.cast(view, EditText);

        editText.setText(Java.use("java.lang.String").$new(text));
        editText.setSelection(text.length);

        // 模拟软键盘右下角 “搜索/确定” (IME_ACTION_SEARCH = 3)
        editText.onEditorAction(3);
        console.log(`[🤖 自动执行] 成功定位输入框！已填入剧名:【${text}】并激活底层网络流量！`);
        return true;
    }

    if (view instanceof ViewGroup || view.$className.indexOf("ViewGroup") !== -1 || view.$className.indexOf("Layout") !== -1) {
        var group = Java.cast(view, ViewGroup);
        var count = group.getChildCount();
        for (var i = 0; i < count; i++) {
            if (findAndActionEditText(group.getChildAt(i), text)) {
                return true;
            }
        }
    }
    return false;
}

// ==================== Helper: 针对无冒号单行大文本的硬核切分清洗器 ====================
function parseRawHeadersStrong(rawString) {
    let map = new Map();
    if (!rawString) return map;

    let normalized = rawString
        .replace(/\b(cookie|user-agent|accept|x-ss-req-ticket|x-reading-request|s-trace-span-id|authorization|passport-sdk-version|x-tt-trace-id):/gi, "\n$1:")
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
            if (lastKey && map.has(lastKey)) {
                let prevVal = map.get(lastKey);
                map.set(lastKey, prevVal + line);
            }
        }
    }
    return map;
}

// ==================== 3. C 层出口解密全吞吐引擎 ====================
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

                        let curlCmd = `curl -X ${method} '${finalUrl}' \\\n`;

                        finalHeaderMap.forEach((val, key) => {
                            if (key.indexOf('http') === 0 || key.length < 2 || key.indexOf('/') !== -1) return;

                            let formattedKey = key;
                            if (key.startsWith('x-')) {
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

                        console.log("\n" + curlCmd + "\n");

                    } catch (e) {}
                }
            });
        });
    } catch (e) {}
}

// ==================== 统一启动区 ====================
setImmediate(function () {
    initJavaBodyCapturer();                   // 1. 拦截底层基础网络包
    setTimeout(hookMultipleFunctions, 3000); // 2. 挂载 SO 导出层算法截获器
    setTimeout(startAutoSearchEngine, 4000); // 3. 运行全新 Activity-DecorView 自动引擎
});


