console.log("[*] 注入支付宝一体化脚本 - 实名核验页面强拦截修复版 V16.0");

Java.perform(function () {
    // 异步日志，杜绝主线程阻塞卡死
    function logSafe(msg) {
        setTimeout(() => console.log(msg), 0);
    }

    // 全局黑名单关键词（统一汇总，避免重复定义）
    const blockKeywords = [ "verify", "certify", "realname", "idcard", "identity", "auth",  "20000067", "21312312312"];

    // ==============================================
    // 1. MicroApplicationContextImpl 全覆盖拦截（核心修复：所有startApp重载全部Hook）
    // ==============================================
    try {
        var MicroApplicationContextImpl = Java.use("com.alipay.mobile.core.impl.MicroApplicationContextImpl");

        // 重载1：startApp(String source, String target, Bundle)
        MicroApplicationContextImpl.startApp.overload('java.lang.String', 'java.lang.String', 'android.os.Bundle').implementation = function (sourceAppId, targetAppId, bundle) {
            if (targetAppId) {
                const lowId = targetAppId.toLowerCase();
                for(let key of blockKeywords){
                    if(lowId.includes(key)){
                        logSafe("[🚫 拦截1 实名/安全微应用：" + targetAppId);
                        return false;
                    }
                }
            }
            return this.startApp(sourceAppId, targetAppId, bundle);
        };

        // 重载2：startApp(String,String,Bundle,FragmentActivity)
        MicroApplicationContextImpl.startApp.overload('java.lang.String', 'java.lang.String', 'android.os.Bundle', 'android.support.v4.app.FragmentActivity').implementation = function (s,t,b,act) {
            if (t) {
                const lowId = t.toLowerCase();
                for(let key of blockKeywords){
                    if(lowId.includes(key)){
                        logSafe("[🚫 拦截2 实名/安全微应用：" + t);
                        return false;
                    }
                }
            }
            return this.startApp(s,t,b,act);
        };

        // 重载3：startApp(String,String,Bundle,Bundle,FragmentActivity)
        MicroApplicationContextImpl.startApp.overload('java.lang.String', 'java.lang.String', 'android.os.Bundle', 'android.os.Bundle', 'android.support.v4.app.FragmentActivity').implementation = function (s,t,b1,b2,act) {
            if (t) {
                const lowId = t.toLowerCase();
                for(let key of blockKeywords){
                    if(lowId.includes(key)){
                        logSafe("[🚫 拦截3 实名/安全微应用：" + t);
                        return false;
                    }
                }
            }
            return this.startApp(s,t,b1,b2,act);
        };

        // 拦截框架Alert弹窗、加载框
        MicroApplicationContextImpl.Alert.implementation = function (title, msg, btn1Txt, cb1, btn2Txt, cb2) {
            logSafe("[🚫] 屏蔽框架安全Alert弹窗：" + title);
            return;
        };
        MicroApplicationContextImpl.showProgressDialog.overload('java.lang.String').implementation = function (msg) {
            logSafe("[🚫] 屏蔽全局加载框：" + msg);
            return;
        };
        MicroApplicationContextImpl.showProgressDialog.overload('java.lang.String','boolean','android.content.DialogInterface$OnCancelListener').implementation = function (msg, cancelable, listener) {
            logSafe("[🚫] 屏蔽可取消加载框：" + msg);
            return;
        };

        // 拦截微应用原生页面跳转 startActivity / startExtActivity
        MicroApplicationContextImpl.startActivity.overload('com.alipay.mobile.framework.app.MicroApplication','android.content.Intent').implementation = function (app, intent) {
            if(intent){
                const actName = intent.getComponent()?.getClassName()?.toLowerCase() || "";
                for(let key of blockKeywords){
                    if(actName.includes(key)){
                        logSafe("[🚫 拦截微应用实名Activity跳转：" + actName);
                        return;
                    }
                }
            }
            return this.startActivity(app, intent);
        };

        // startExtActivity 外部跳转实名页拦截
        MicroApplicationContextImpl.startExtActivity.overload('com.alipay.mobile.framework.app.MicroApplication','android.content.Intent').implementation = function (app, intent) {
            if(intent){
                const actName = intent.getComponent()?.getClassName()?.toLowerCase() || "";
                for(let key of blockKeywords){
                    if(actName.includes(key)){
                        logSafe("[🚫 拦截外部实名核验页面：" + actName);
                        return;
                    }
                }
            }
            return this.startExtActivity(app, intent);
        };

    } catch (e) {
        console.log("[-] 微应用框架Hook异常: " + e.message);
    }

    // ==============================================
    // 2. 自愈中心关闭风控回滚弹窗
    // ==============================================
    try {
        const SelfHealingCenter = Java.use("com.alipay.mobile.base.config.SelfHealingCenter");
        SelfHealingCenter.isInRollBackMode.implementation = function () {
            return false;
        };
    } catch (e) {}

    // ==============================================
    // 3. 全局Context拦截实名、身份证、身份核验Activity页面（修复漏拦）
    // ==============================================
    try {
        const ContextWrapper = Java.use("android.content.ContextWrapper");
        ContextWrapper.startActivity.overload('android.content.Intent').implementation = function (intent) {
            if (intent != null) {
                const component = intent.getComponent();
                if (component != null) {
                    const clsName = component.getClassName().toLowerCase();
                    for(let word of blockKeywords){
                        if(clsName.includes(word)){
                            logSafe("[🚫 全局路由拦截实名页面：" + component.getClassName());
                            return;
                        }
                    }
                }
            }
            return this.startActivity(intent);
        };
    } catch (e) {}

    // ==============================================
    // 4. 全局弹窗拦截（安全弹窗、加载框、提示框）
    // ==============================================
    try {
        const Dialog = Java.use("android.app.Dialog");
        Dialog.show.implementation = function () {
            const cls = this.getClass().getName();
            let needBlock = false;
            for (let tag of blockKeywords) {
                if (cls.includes(tag) || cls.includes("DialogHelper") || cls.includes("Progress")) {
                    needBlock = true;
                    break;
                }
            }
            if (needBlock) {
                logSafe("[🚫] 屏蔽Dialog弹窗：" + cls);
                try { this.dismiss(); } catch(err) {}
                return;
            }
            return this.show();
        };
    } catch (e) {}

    try {
        const AppCompatDialog = Java.use("androidx.appcompat.app.AppCompatDialog");
        AppCompatDialog.show.implementation = function () {
            const cls = this.getClass().getName();
            for(let key of blockKeywords){
                if (cls.includes(key) || cls.includes("Progress")) {
                    logSafe("[🚫] 屏蔽AppCompat弹窗：" + cls);
                    try { this.dismiss(); } catch(err) {}
                    return;
                }
            }
            return this.show();
        };
    } catch (e) {}

    try {
        const DialogHelper = Java.use("com.alipay.mobile.common.ui.DialogHelper");
        DialogHelper.show.overload('android.content.Context','java.lang.String','java.lang.String').implementation = function(ctx, title, msg) {
            logSafe("[🚫] 屏蔽DialogHelper弹窗 " + title);
            return null;
        };
    } catch (e) {}

    // Web弹窗放行，杜绝H5页面卡死
    try {
        const WebChromeClient = Java.use("android.webkit.WebChromeClient");
        WebChromeClient.onJsAlert.implementation = function (view, url, msg, result) {
            return false;
        };
        WebChromeClient.onJsConfirm.implementation = function (view, url, msg, result) {
            return false;
        };
    } catch (e) {}

    // ==============================================
    // 5. SP持久化、传输层优化（防报错、防卡死）
    // ==============================================
    try {
        const SharedPreferencesImpl = Java.use("android.app.SharedPreferencesImpl");
        const getString = SharedPreferencesImpl.getString.overload('java.lang.String', 'java.lang.String');
        getString.implementation = function (key, defValue) {
            let res = getString.call(this, key, defValue);
            if (res && (res.includes("页面遇到一点问题") || res.includes("EM_SER_MATCH_NETWORK_ERROR") || res.includes("1009"))) {
                return defValue;
            }
            return res;
        };
    } catch (e) {}

    try {
        const TransportContext = Java.use("com.alipay.mobile.common.transport.context.TransportContext");
        TransportContext.$init.implementation = function () {
            this.$init();
            this.downgradToHttps.value = true;
            this.choseExtLinkType.value = 1;
            this.bizType.value = 1;
        };
    } catch (e) {}

    // ==============================================
    // 6. FastJSON抓包、日志埋点拦截
    // ==============================================
    try {
        const FastJson = Java.use("com.alibaba.fastjson.JSON");
        FastJson.parseObject.overload('java.lang.String', 'java.lang.reflect.Type', '[Lcom.alibaba.fastjson.parser.Feature;').implementation = function (jsonStr, type, features) {
            if (jsonStr) {
                if ((jsonStr.includes("calendarList") || jsonStr.includes("feeds") || jsonStr.includes("finIdentity"))
                    && !jsonStr.includes("resultStatus\":\"1009\"") && !jsonStr.includes("访问被拒绝")) {
                    logSafe("\n========== 捕获业务JSON ==========\n" + jsonStr);
                }
            }
            return this.parseObject(jsonStr, type, features);
        };
    } catch (e) {}

    try {
        const HttpRequestBase = Java.use("org.apache.http.client.methods.HttpRequestBase");
        const URI = Java.use("java.net.URI");
        HttpRequestBase.setURI.implementation = function (uriObj) {
            if (uriObj != null) {
                const url = uriObj.toString();
                if (url.includes("collect.alipay.com") || url.includes("mdap.alipay.com") || url.includes("loggw")) {
                    return this.setURI(URI.create("https://127.0.0.1/blackhole_tunnel"));
                }
            }
            return this.setURI(uriObj);
        };
    } catch (e) {}

    // 脚本加载完成提示
    setTimeout(() => {
        console.log("[+] 实名核验页面强拦截脚本加载完成，身份证填写页将被阻断");
    }, 500);
});
// 进程校验：仅支付宝主进程生效
Java.perform(function () {
    const name = Java.use("android.app.Application").getProcessName().toString();
    if (name !== "com.eg.android.AlipayGphone") {
        console.log("[*] 非支付宝主进程，脚本不生效");
        return;
    }
    setTimeout(function () {
        console.log("[UF] 支付宝进程脚本初始化完成，延迟校验OK");
    }, 10000);
});
// frida -Uf com.eg.android.AlipayGphone -l 篡改.js
// frida -Un 支付宝 -l 篡改.js