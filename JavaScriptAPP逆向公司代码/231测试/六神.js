Java.perform(function () {
    var Interceptor = Java.use("com.meituan.android.common.mtguard.wtscore.plugin.sign.interceptors.CommonCandyInterceptor");

    Interceptor.getRequestSignature.overload(
        'java.lang.String',
        'java.net.URI',
        'java.lang.String',
        'java.lang.String',
        'java.lang.String',
        '[B'
    ).implementation = function (method, uri, str2, str3, str4, body) {

        console.log("=== CommonCandyInterceptor.getRequestSignature hooked ===");
        console.log("method =", method);
        console.log("uri =", uri.toString());
        console.log("str2 =", str2);
        console.log("str3 =", str3);
        console.log("str4 =", str4);

        if (body !== null) {
            try {
                console.log("body length =", body.length);
            } catch(e){}
        } else {
            console.log("body = null");
        }

        // 调原函数
        var result = this.getRequestSignature(method, uri, str2, str3, str4, body);

        console.log("mtgsig =", result);

        return result;
    };
});

// com.sankuai.meituan
// frida -U -n 美团 -l 六神.js
