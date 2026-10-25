Java.perform(function() {
    var LBSAuthManager = Java.use("com.baidu.lbsapi.auth.LBSAuthManager");

    // 1. Hook 填充 Map 的私有方法
    // 对应源码: private void a(HashMap<String, String> hashMap, String str, String str2)
    // 这一步对应你代码中的: a(hashMap, "ak", a2);
    LBSAuthManager.a.overload('java.util.HashMap', 'java.lang.String', 'java.lang.String').implementation = function(hashMap, key, value) {
        
        // 我们只关心 key 为 "ak" 的情况
        if (key === "ak") {
            console.log("    Key  : " + key);
            console.log("    Value: " + value);
            console.log("========================================");
            
            // 打印调用栈，看看到底是谁触发的（可选）
            console.log(Java.use("android.util.Log").getStackTraceString(Java.use("java.lang.Throwable").$new()));
        }

        // 继续执行原方法，否则APP逻辑会断
        this.a(hashMap, key, value);
    };

    // 2. Hook 获取 Key 的方法
    // 对应源码: private String a(Context context, String str)
    // 这一步对应你代码中的: String a2 = a(f2269a, str2);
    LBSAuthManager.a.overload('android.content.Context', 'java.lang.String').implementation = function(context, str) {
        var ret = this.a(context, str);
        
        console.log("[*] 读取 Manifest/Metadata 中的 Key");
        console.log("    Tag Name: " + str);
        console.log("    Result  : " + ret);
        
        return ret;
    };

    // 3. (可选) Hook 日志类 'b'
    // 对应源码: b.a("ak:" + hashMap.get("ak"));
    // 注意：'b' 是混淆后的类名，如果是在不同的APP版本中，这个名字可能会变。
    // 基于你提供的源码，类名就是 "com.baidu.lbsapi.auth.b"
    try {
        var DebugLogger = Java.use("com.baidu.lbsapi.auth.b");
        
        DebugLogger.a.overload('java.lang.String').implementation = function(msg) {
            if (msg && msg.indexOf("ak:") > -1) {
                console.log(" " + msg);
            }
            this.a(msg);
        };
    } catch (e) {
        console.log("[-] 未找到日志类 'com.baidu.lbsapi.auth.b'，可能是类名混淆导致。");
    }

});

// frida -Uf com.p1.mobile.putong -l Java测试.js


// ak:mbXIrNkknCitAg1GhbhlWOhN1dK+Vx2uilNc6So/xmAylj6NXHV+CTtlYZcQduu4aNXPXJ9qWCf3NwIExofXOOpywdYx0EUn4vaBK1/YXv0BEhz48cOhHjW9VhquABOGSEgSM9wQLuv8aKAHioQbwjynRsJLBY/d2s++gTbGXamT0z+hMzd28B5OHVkrb67VoqaltSNiotq+4EbMNamwjbDwEvVDVIj3t39oPntbcQ9IX51aiRr3YjOIMPfDovqbbzna8E+7kBiwCnzkN17ChdvfrHcbK1juRihAa9a4TDMDfjiiChTy+6vdwvaEfhA9U/rdb/iySY//l031ouAnPA==
// ak:EskcVH1KylqJeN2fLobkK0KPWF16U6+dBxiT1brQo6cCqwhFgJnYRODDjBHkOOTv07iyZ3gySjwFDcWSMLITV6A9DNIwX5latoHsfy51jZIw7PcYagylE/ZLJ8b4UK/6Mz9BRdTwrX0OMHPG73gOzXqZNGe2txOQAp2PeYfwgqnIUfl7l6Kzt1+tvgV4AUAZAowf4GmwMuQMFa6xvuHclSsxS7fSsT52WFkbGNxM0VEgorVbGcA9RwD8SN0QoNNV82eWDczgzodH2iZ3/fendGcGLZAooEo8caqBFKuV6WHZrkQw8LWBmsFfG1f4U9f8UQGsv/ZBASCz6tF+5OUpZg==




















