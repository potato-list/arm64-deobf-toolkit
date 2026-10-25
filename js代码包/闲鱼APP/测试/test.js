Java.perform(function () {
    // ========== 修复1：通用 HashMap 解析函数（替代 JSON.stringify） ==========
    function parseHashMap(map) {
        if (!map) return "null";
        const result = {};
        try {
            const entrySet = map.entrySet().iterator();
            while (entrySet.hasNext()) {
                const entry = entrySet.next();
                const key = entry.getKey();
                let value = entry.getValue();
                // 处理嵌套对象/字节数组
                if (value && typeof value === 'object' && value.getClass) {
                    if (value.getClass().getName() === "[B") { // 字节数组
                        value = "byte[](" + value.length + " bytes)";
                    } else {
                        value = value.toString();
                    }
                }
                result[key] = value;
            }
        } catch (e) {
            return map.toString();
        }
        return JSON.stringify(result, null, 2);
    }

    // ========== 修复2：Hook 动态代理的 getSecurityFactors（核心） ==========
    // 方式1：通过 Java.registerNatives 强制 Hook 代理类的方法
    const IUnifiedSecurityComponent = Java.use("com.alibaba.wireless.security.open.middletier.IUnifiedSecurityComponent");
    // 先获取方法签名
    const getSecurityFactorsMethod = IUnifiedSecurityComponent.getSecurityFactors;
    const methodSig = getSecurityFactorsMethod.methodDescriptor;

    // 方式2：Hook 所有实现 InvocationHandler 的代理类（针对 $Proxy34）
    const InvocationHandler = Java.use("java.lang.reflect.InvocationHandler");
    InvocationHandler.invoke.implementation = function (proxy, method, args) {
        // 过滤出 getSecurityFactors 方法
        if (method.getName() === "getSecurityFactors" && method.getReturnType().getName() === "java.util.HashMap") {
            console.log("\n[===] 动态代理调用 getSecurityFactors ===]");
            console.log("   代理类:", proxy.$className);
            console.log("   入参 HashMap:", parseHashMap(args[0]));

            // 监控 SO 加载（重点：过滤核心安全 SO）
            const preSO = getLoadedSO();
            // 执行原方法
            const result = this.invoke(proxy, method, args);
            const postSO = getLoadedSO();

            // ========== 修复3：精准识别核心安全 SO ==========
            const securitySOKeywords = ["sg", "security", "middletier", "avmp", "umid", "secure", "sign"];
            const allSecuritySO = preSO.filter(so => {
                return securitySOKeywords.some(key => so.toLowerCase().includes(key));
            });
            const newSO = postSO.filter(so => !preSO.includes(so) && securitySOKeywords.some(key => so.toLowerCase().includes(key)));

            console.log("[+] 核心安全 SO 列表（已加载）:");
            if (allSecuritySO.length === 0) {
                console.log("     无匹配的安全 SO，打印所有已加载 SO:");
                preSO.slice(0, 20).forEach(so => console.log(`     - ${so}`));
            } else {
                allSecuritySO.forEach(so => console.log(`     → ${so}`));
            }
            if (newSO.length > 0) {
                console.log("[+] 调用后新增安全 SO:");
                newSO.forEach(so => console.log(`     [NEW] → ${so}`));
            }

            console.log("   返回值 HashMap:", parseHashMap(result));
            return result;
        }
        // 其他方法正常执行
        return this.invoke(proxy, method, args);
    };

    // ========== 修复4：Hook InnerSignImpl.getUnifiedSign（增强日志） ==========
    try {
        const InnerSignImpl = Java.use("mtopsdk.security.InnerSignImpl");
        InnerSignImpl.getUnifiedSign.implementation = function (hashMap, hashMap2, str, str2, z, str3) {
            console.log("\n[+] InnerSignImpl.getUnifiedSign 被调用");
            console.log("   appKey:", str);
            console.log("   原始参数 hashMap:", parseHashMap(hashMap));
            console.log("   扩展参数 hashMap2:", parseHashMap(hashMap2));
            console.log("   authCode:", str2);
            console.log("   useWua:", z);
            console.log("   requestId:", str3);

            const result = this.getUnifiedSign(hashMap, hashMap2, str, str2, z, str3);
            
            console.log("   getUnifiedSign 返回值:", parseHashMap(result));
            return result;
        };
    } catch (e) {
        console.warn("[-] Hook InnerSignImpl 失败:", e.message);
    }

    // ========== 辅助函数：获取已加载的 SO（优化性能） ==========
    function getLoadedSO() {
        const soSet = new Set();
        try {
            // 优先读取 /proc/self/maps（最完整）
            const mapsContent = File.read("/proc/self/maps").toString();
            const soRegex = /(\/[\w\/\-\.]+?\.so)(?:\s|$)/g;
            let match;
            while ((match = soRegex.exec(mapsContent)) !== null) {
                soSet.add(match[1]);
            }
        } catch (e) {
            // 降级使用 Frida 内置方法
            Process.enumerateModules().forEach(mod => {
                if (mod.path.endsWith(".so")) {
                    soSet.add(mod.path);
                }
            });
        }
        // 去重 + 排序
        return Array.from(soSet).sort();
    }

    // ========== 额外：启动时主动打印已加载的安全 SO ==========
    console.log("\n[+] App 启动时已加载的核心安全 SO:");
    const initSO = getLoadedSO();
    const securitySO = initSO.filter(so => {
        const lowerSo = so.toLowerCase();
        return lowerSo.includes("sg") || lowerSo.includes("security") || lowerSo.includes("middletier");
    });
    if (securitySO.length > 0) {
        securitySO.forEach(so => console.log(`     → ${so}`));
    } else {
        console.log("     未检测到核心安全 SO，打印前30个已加载 SO:");
        initSO.slice(0, 30).forEach(so => console.log(`     - ${so}`));
    }
});

