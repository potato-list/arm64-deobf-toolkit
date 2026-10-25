setImmediate(function() {
    console.log("===== 开始Hook AntiToken相关方法 =====");

    // 等待APP完全加载（延长至5秒）
    setTimeout(function() {
        Java.perform(function() {
            hookAntiTokenClass("com.aimi.android.common.http.i");
        });
    }, 5000);
});

// 核心Hook逻辑（精准定位目标类）
function hookAntiTokenClass(className) {
    try {
        var targetClass = Java.use(className);
        console.log("[+] 成功加载类：" + className);

        // ========== Hook 方法a(String, ks1.h, boolean) ==========
        // 手动匹配参数签名，避免overloads遍历报错
        targetClass.a.overload("java.lang.String", "ks1.h", "boolean").implementation = function(str, hVar, z14) {
            console.log("\n[方法a] 调用 >> path: " + str + " | forceNewToken: " + z14);
            
            // 执行原方法
            var originalMap = this.a(str, hVar, z14);
            
            // 修复Map打印逻辑（兼容自定义Map实现）
            console.log("[方法a] 原始返回：");
            printAnyMap(originalMap);
            
            // 仅当Map非空时修改（避免null操作）
            if (originalMap && !isNil(originalMap)) {
                // 保存原始anti-token到日志
                var rawToken = getMapValue(originalMap, "anti-token");
                if (rawToken) {
                    console.log("anti-token" + rawToken);
                    // 可选：替换token
                    // setMapValue(originalMap, "anti-token", "hooked_token_123");
                    // console.log("[方法a] 替换后：");
                    // printAnyMap(originalMap);
                }
            }
            
            return originalMap;
        };

        // ========== Hook 方法b(String, boolean, ks1.h) ==========
        targetClass.b.overload("java.lang.String", "boolean", "ks1.h").implementation = function(str, z14, hVar) {
            console.log("\n[方法b] 调用 >> url: " + str + " | forceLongToken: " + z14);
            
            // 执行原方法
            var originalMap = this.b(str, z14, hVar);
            
            // 修复Map打印逻辑
            console.log("[方法b] 原始返回：");
            printAnyMap(originalMap);
            
            // 精准捕获anti-token
            if (originalMap && !isNil(originalMap)) {
                var rawToken = getMapValue(originalMap, "anti-token");
                if (rawToken) {
                    console.log("anti-token" + rawToken);
                    // 可选：修改token
                    // setMapValue(originalMap, "anti-token", "hooked_long_token_456");
                }
            }
            
            return originalMap;
        };

        console.log("[+] Hook " + className + " 已生效");
    } catch (e) {
        console.error("[-] Hook类失败：" + e.message);
    }
}

// 工具函数：判断是否为null/undefined
function isNil(obj) {
    return obj === null || obj === undefined;
}

// 工具函数：兼容所有Map实现的取值
function getMapValue(map, key) {
    try {
        // 优先调用get方法（兼容自定义Map）
        return map.get(key);
    } catch (e) {
        return null;
    }
}

// 工具函数：兼容所有Map实现的赋值
function setMapValue(map, key, value) {
    try {
        map.put(key, value);
        return true;
    } catch (e) {
        console.error("[-] Map赋值失败：" + e.message);
        return false;
    }
}

// 修复版Map打印函数（兼容自定义Map/空值）
function printAnyMap(map) {
    if (isNil(map)) {
        console.log("  └── [返回值：null]");
        return;
    }

    try {
        // 方式1：调用Map的toString()（兼容自定义实现）
        var mapStr = map.toString();
        if (mapStr && mapStr !== "{}") {
            console.log("  └── toString(): " + mapStr);
        }

        // 方式2：尝试遍历entrySet（备用）
        try {
            var entrySet = map.entrySet();
            if (entrySet) {
                var iterator = entrySet.iterator();
                var hasData = false;
                console.log("  └── 键值对：");
                while (iterator.hasNext()) {
                    hasData = true;
                    var entry = iterator.next();
                    var key = entry.getKey() || "null";
                    var value = entry.getValue() || "null";
                    console.log("      " + key + " = " + value);
                }
                if (!hasData) {
                    console.log("      [空Map]");
                }
            }
        } catch (e) {
            // 忽略遍历失败（自定义Map无entrySet）
        }

        // 方式3：直接获取anti-token（核心目标）
        var antiToken = getMapValue(map, "anti-token");
        if (antiToken) {
            console.log("  └── ✅ anti-token: " + antiToken);
        } else {
            console.log("  └── ❌ 无anti-token");
        }
    } catch (e) {
        console.log("  └── [打印失败：" + e.message + "]");
    }
}


// Frida -Un 拼多多 -l 完整加密算法.js



