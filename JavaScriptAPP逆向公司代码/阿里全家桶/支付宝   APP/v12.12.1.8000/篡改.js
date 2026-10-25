Java.perform(function () {
    // 1. 【新增降维绝杀】爆破 Nebula 容器 URL 路由与渲染中心（彻底干掉全屏验证网页）
    try {
        var H5PageImpl = Java.use('com.alipay.mobile.nebulacore.core.H5PageImpl');
        // 🎯 拦截 Nebula 容器内部的网页加载与重定向入口
        H5PageImpl.loadUrl.implementation = function (url) {
            if (url) {
                var targetUrl = url.toLowerCase();
                // 彻底阻断语岩风控前端、安全实名认证、身份填写等全屏 H5 页面的加载
                if (targetUrl.indexOf("security") !== -1 || targetUrl.indexOf("verify") !== -1 || targetUrl.indexOf("certify") !== -1 || targetUrl.indexOf("yuyan") !== -1) {
                    console.log("[🚫 容器路由绝杀] 拦截到 H5 容器企图重定向至全屏风控验证页: " + url + "，已成功就地粉碎！");
                    // 强制将其重定向至一个安全的白名单空页面防止其遮挡真正的理财数据
                    return this.loadUrl("about:blank");
                }
            }
            return this.loadUrl(url);
        };
        console.log("[✓] 成功锁死 Nebula H5 网页加载控制闸。");
    } catch (e) {
        console.log("[-] 爆破 com.alipay.mobile.nebulacore.core 失败: " + e);
    }
    // 全面接管H5网桥过滤掉所有风控下发的阻断与弹出指令
    try {
        var H5BridgeImpl = Java.use("com.alipay.mobile.nebulacore.bridge.H5BridgeImpl");
        H5BridgeImpl.sendToWeb.overload('java.lang.String', 'com.alibaba.fastjson.JSONObject', 'com.alipay.mobile.h5container.api.H5CallBack').implementation = function (action, param, callback) {
            if (action) {
                var act = action.toLowerCase();
                if (act.indexOf("auth") !== -1 || act.indexOf("verify") !== -1 || act.indexOf("security") !== -1 || act.indexOf("certify") !== -1) {
                    console.log("[🚫 网桥截杀] 成功拦截 Native 向 Web 传输的安全拦截指令: " + action);
                    return; // 强行丢弃该指令，不发给前端网页
                }
            }
            return this.sendToWeb(action, param, callback);
        };
    } catch (e) {}

    // =========================================================================
    // 2. 爆破微应用管理器（拦截潜在的独立微应用组件冷启动）
    // =========================================================================
    try {
        var MicroApplicationContextImpl = Java.use("com.alipay.mobile.core.impl.MicroApplicationContextImpl");
        MicroApplicationContextImpl.startApp.overload('java.lang.String', 'java.lang.String', 'android.os.Bundle').implementation = function (sourceAppId, targetAppId, bundle) {
            if (targetAppId) {
                var appId = targetAppId.toLowerCase();
                if (appId.indexOf("security") !== -1 || appId.indexOf("verify") !== -1 || appId.indexOf("certify") !== -1 || targetAppId === "20000067") {
                    console.log("[🚫 微应用拦截] 已就地内存切断安全微应用: " + targetAppId);
                    return false; 
                }
            }
            return this.startApp(sourceAppId, targetAppId, bundle);
        };
    } catch (e) {}
    try {
        var Dialog = Java.use("android.app.Dialog");
        Dialog.show.implementation = function () {
            var dialogClass = this.getClass().getName();
            if (dialogClass.indexOf("alipay") !== -1 || dialogClass.indexOf("captcha") !== -1 || dialogClass.indexOf("security") !== -1 || dialogClass.indexOf("DialogHelper") !== -1) {
                console.log("[🚫 弹窗绝杀] 物理切断原生对话框/进度条: " + dialogClass);
                return;
            }
            return this.show();
        };
    } catch (e) {}

    // =========================================================================
    // 4. 【无损抓取大闸】FastJSON 核心反序列化层明文拦截
    // =========================================================================
    try {
        var FastJson = Java.use("com.alibaba.fastjson.JSON");
        FastJson.parseObject.overload('java.lang.String', 'java.lang.reflect.Type', '[Lcom.alibaba.fastjson.parser.Feature;').implementation = function (jsonStr, type, features) {
            if (jsonStr) {
                if (jsonStr.indexOf("calendarList") !== -1 || jsonStr.indexOf("feeds") !== -1 || jsonStr.indexOf("finIdentity") !== -1) {
                    if (jsonStr.indexOf("resultStatus\":\"1009\"") === -1 && jsonStr.indexOf("访问被拒绝") === -1) {
                        console.log("\n==================================================================================");
                        console.log("[🌟 极致爆破成功] 容器全洗白通过！成功在反序列化最上层截获核心明文数据流 🌟");
                        console.log("[📬 纯净业务明文 JSON] 📬:\n" + jsonStr);
                        console.log("==================================================================================\n");
                    }
                }
            }
            return this.parseObject(jsonStr, type, features);
        };
    } catch (e) {}

    // =========================================================================
    // 本地错误缓存清洗与强制短链降级
    // =========================================================================
    try {
        var SharedPreferencesImpl = Java.use("android.app.SharedPreferencesImpl");
        SharedPreferencesImpl.getString.overload('java.lang.String', 'java.lang.String').implementation = function (key, defValue) {
            var result = this.getString(key, defValue);
            if (result && (result.indexOf("页面遇到一点问题") !== -1 || result.indexOf("EM_SER_MATCH_NETWORK_ERROR") !== -1 || result.indexOf("1009") !== -1)) { return defValue; }
            return result;
        };
        SharedPreferencesImpl.writeToFile.implementation = function (mced, z) { return; };

        var TransportContext = Java.use("com.alipay.mobile.common.transport.context.TransportContext");
        TransportContext.$init.implementation = function () {
            this.$init();
            this.downgradToHttps.value = true;
            this.choseExtLinkType.value = 1;
            this.bizType.value = 1;
        };
    } catch (e) {}
});



// frida -Un 支付宝 -l 篡改.js
// frida -Uf com.eg.android.AlipayGphone -l 抓包.js
// 支付宝     com.eg.android.AlipayGphone




