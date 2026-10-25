// 使用方法
// Frida -Uf com.smile.gifmaker -l __NStokensig.js
// Frida -Un 快手 -l __NStokensig.js
function hookPayRetrofitGlobalConfig() {
    console.log("[*] 开始Hook PayRetrofitGlobalConfig签名验证相关方法...");

    var dClass = Java.use("ked.d");

    // Hook ked.d.j 方法 - 这是实际生成签名的方法
    if (dClass && dClass.j) {
        dClass.j.implementation = function(request, map, map2, str) {
            console.log("[+] Hooked ked.d.j 方法 (签名生成核心方法)");
            
            // 打印传入参数
            console.log("  |- Request URL: " + request.url().toString());
            console.log("  |- Request Method: " + request.method());
            console.log("  |- Query Parameters Map: ", map ? map.toString() : "null");
            console.log("  |- Body Parameters Map: ", map2 ? map2.toString() : "null");
            console.log("  |- Additional String: " + str);

            // 调用原始方法获取结果
            var result = this.j(request, map, map2, str);
            
            console.log("  |- 返回的Pair对象: ", result);
            if (result) {
                console.log("  |- Pair First (Key): " + result.first);
                console.log("  |- Pair Second (Value): " + result.second);
            }
            
            // 记录调用栈
            console.log("  |- 调用栈:");
            AndroidRuntimeLogStackTrace();

            return result;
        };
        console.log("[*] 成功Hook ked.d.j 方法");
    }

    // Hook ked.d.a 方法 - 返回c.b接口实例
    if (dClass && dClass.a) {
        dClass.a.implementation = function(payRetrofitGlobalConfig) {
            console.log("[+] Hooked ked.d.a 方法 (返回c.b接口实例)");
            console.log("  |- PayRetrofitGlobalConfig参数: ", payRetrofitGlobalConfig);

            var result = this.a(payRetrofitGlobalConfig);
            console.log("  |- 返回的c.b接口实例: ", result);

            // 尝试Hook返回的c.b实例的a方法
            if (result) {
                hookCBAInterface(result);
            }

            return result;
        };
        console.log("[*] 成功Hook ked.d.a 方法");
    }

    // Hook PayManager.getServiceSecurity方法来获取密钥
    try {
        var PayManagerClass = Java.use("com.yxcorp.gateway.pay.api.PayManager");
        
        // Hook getInstance方法
        if (PayManagerClass.getInstance) {
            PayManagerClass.getInstance.implementation = function() {
                var instance = this.getInstance();
                console.log("[+] 获取到PayManager实例: ", instance);
                return instance;
            };
        }

        // Hook getServiceSecurity方法
        if (PayManagerClass.prototype.getServiceSecurity) {
            PayManagerClass.prototype.getServiceSecurity.implementation = function() {
                var security = this.getServiceSecurity();
                console.log("[+] PayManager.getServiceSecurity() 返回密钥: ", security);
                
                // 记录调用栈
                console.log("  |- 调用栈:");
                AndroidRuntimeLogStackTrace();
                
                return security;
            };
            console.log("[*] 成功Hook PayManager.getServiceSecurity 方法");
        }
    } catch (e) {
        console.log("[-] 尝试Hook PayManager时出错: " + e.message);
    }

    // Hook Base64编码相关方法
    try {
        var Base64Class = Java.use("android.util.Base64");
        if (Base64Class.encodeToString.overload('[B', 'int')) {
            Base64Class.encodeToString.overload('[B', 'int').implementation = function(bytes, flags) {
                var result = this.encodeToString(bytes, flags);
                console.log("[+] Base64.encodeToString 被调用");
                console.log("  |- 输入字节数组长度: " + bytes.length);
                console.log("  |- 编码标志: " + flags);
                console.log("  |- 输出结果: " + result);
                
                // 记录调用栈
                console.log("  |- 调用栈:");
                AndroidRuntimeLogStackTrace();
                
                return result;
            };
            console.log("[*] 成功Hook Base64.encodeToString 方法");
        }
    } catch (e) {
        console.log("[-] 尝试Hook Base64时出错: " + e.message);
    }

    // Hook TextUtils.join方法
    try {
        var TextUtilsClass = Java.use("android.text.TextUtils");
        if (TextUtilsClass.join.overload('java.lang.String', 'java.lang.Iterable')) {
            TextUtilsClass.join.overload('java.lang.String', 'java.lang.Iterable').implementation = function(separator, tokens) {
                var result = this.join(separator, tokens);
                console.log("[+] TextUtils.join 被调用");
                console.log("  |- 分隔符: " + separator);
                console.log("  |- tokens: ", tokens.toString());
                console.log("  |- 结果: " + result);
                
                return result;
            };
            console.log("[*] 成功Hook TextUtils.join 方法");
        }
    } catch (e) {
        console.log("[-] 尝试Hook TextUtils.join时出错: " + e.message);
    }
}

// 专门Hook c.b接口的a方法
function hookCBAInterface(cBInstance) {
    try {
        // 获取c.b接口的a方法并Hook
        var CBInterface = Java.use("com.yxcorp.retrofit.c$b");
        
        // Hook c.b.a方法 - 这是您特别关注的方法
        CBInterface.a.implementation = function(request, map, map2, str) {
            console.log("[++] Hooked com.yxcorp.retrofit.c$b.a 方法 (关键签名方法)");
            
            // 打印传入参数
            console.log("  |--- Request URL: " + request.url().toString());
            console.log("  |--- Request Method: " + request.method());
            console.log("  |--- Query Parameters Map: ", map ? map.toString() : "null");
            console.log("  |--- Body Parameters Map: ", map2 ? map2.toString() : "null");
            console.log("  |--- Additional String: " + str);

            // 调用原始方法获取结果
            var result = this.a(request, map, map2, str);
            
            console.log("  |--- 返回的Pair对象: ", result);
            if (result) {
                console.log("  |--- Pair First (Key): " + result.first);
                console.log("  |--- Pair Second (Value): " + result.second);
                
                // 特别关注返回值
                console.log("  |>>> 关键返回值 - Key: " + result.first + ", Value: " + result.second);
            }
            
            // 记录调用栈
            console.log("  |--- 调用栈:");
            AndroidRuntimeLogStackTrace();

            return result;
        };
        console.log("[*] 成功Hook com.yxcorp.retrofit.c$b.a 方法");
    } catch (e) {
        console.log("[-] 尝试Hook c.b接口a方法时出错: " + e.message);
        
        // 如果直接Hook接口失败，尝试通过动态代理方式
        try {
            console.log("[*] 尝试动态代理方式Hook c.b接口实例");
            
            // 重新定义方法实现
            var originalA = cBInstance.a;
            cBInstance.a = function(request, map, map2, str) {
                console.log("[++] 动态代理 - Hooked c.b.a 方法");
                
                // 打印传入参数
                console.log("  |--- Request URL: " + request.url().toString());
                console.log("  |--- Request Method: " + request.method());
                console.log("  |--- Query Parameters Map: ", map ? map.toString() : "null");
                console.log("  |--- Body Parameters Map: ", map2 ? map2.toString() : "null");
                console.log("  |--- Additional String: " + str);

                // 调用原始方法获取结果
                var result = originalA.call(this, request, map, map2, str);
                
                console.log("  |--- 返回的Pair对象: ", result);
                if (result) {
                    console.log("  |--- Pair First (Key): " + result.first);
                    console.log("  |--- Pair Second (Value): " + result.second);
                    
                    // 特别关注返回值
                    console.log("  |>>> 关键返回值 - Key: " + result.first + ", Value: " + result.second);
                }
                
                // 记录调用栈
                console.log("  |--- 调用栈:");
                AndroidRuntimeLogStackTrace();

                return result;
            };
            console.log("[*] 成功通过动态代理Hook c.b接口实例的a方法");
        } catch (e2) {
            console.log("[-] 动态代理方式也失败: " + e2.message);
        }
    }
}

// 修复后的辅助函数：打印Android运行时调用栈
function AndroidRuntimeLogStackTrace() {
    try {
        var Thread = Java.use("java.lang.Thread");
        var currentThread = Thread.currentThread();
        var stackTrace = currentThread.getStackTrace();
        
        var relevantFrames = [];
        for (var i = 0; i < stackTrace.length; i++) {
            var className = stackTrace[i].getClassName();
            var methodName = stackTrace[i].getMethodName();
            if (className.indexOf("ked.d") >= 0 || 
                className.indexOf("Pay") >= 0 ||
                className.indexOf("retrofit") >= 0 ||
                className.indexOf("okhttp") >= 0 ||
                className.indexOf("c.b") >= 0) {
                relevantFrames.push({
                    className: className,
                    methodName: methodName,
                    lineNumber: stackTrace[i].getLineNumber()
                });
            }
        }
        
        for (var j = 0; j < relevantFrames.length; j++) {
            console.log("      [" + j + "] " + relevantFrames[j].className + "." + 
                       relevantFrames[j].methodName + ":" + relevantFrames[j].lineNumber);
        }
    } catch (e) {
        console.log("      [-] 获取调用栈时出错: " + e.message);
    }
}

// 通用Hook函数 - Hook所有相关类的方法
function hookAllRelatedClasses() {
    console.log("[*] 开始Hook所有相关类...");

    // Hook PayRetrofitGlobalConfig类的所有方法
    try {
        var PayRetrofitGlobalConfigClass = Java.use("com.yxcorp.gateway.pay.api.PayRetrofitGlobalConfig");
        var methods = PayRetrofitGlobalConfigClass.class.getDeclaredMethods();
        console.log("[*] PayRetrofitGlobalConfig类方法数量: " + methods.length);
    } catch (e) {
        console.log("[-] 获取PayRetrofitGlobalConfig类方法失败: " + e.message);
    }

    // Hook c.b接口
    try {
        var CBInterface = Java.use("com.yxcorp.retrofit.c$b");
        console.log("[*] 成功加载 c.b 接口");
    } catch (e) {
        console.log("[-] 加载 c.b 接口失败: " + e.message);
    }
}

// 主函数
function main() {
    Java.perform(function() {
        console.log("=========================================================");
        console.log("        PayRetrofitGlobalConfig签名验证完整Hook脚本");
        console.log("        目标: 捕获com.yxcorp.retrofit.c$b.a方法的返回值");
        console.log("        重点关注: return new Pair(\"__clientSign\", signature)");
        console.log("        作者: Qwen");
        console.log("=========================================================");
        
        // Hook所有相关方法
        hookPayRetrofitGlobalConfig();
        
        // Hook所有相关类
        hookAllRelatedClasses();
        
        console.log("[*] 所有Hook设置完成，等待触发...");
    });
}

// 启动脚本
main();

// 额外功能：拦截并修改返回值的函数
function interceptAndModifyReturnValue() {
    Java.perform(function() {
        var dClass = Java.use("ked.d");
        
        // 修改ked.d.j方法的返回值
        if (dClass && dClass.j) {
            dClass.j.implementation = function(request, map, map2, str) {
                console.log("[!] 拦截并修改ked.d.j的返回值");
                
                // 执行原始逻辑但不调用，仅记录参数
                console.log("  |- 原始参数 - URL: " + request.url().toString());
                console.log("  |- Query Params: ", map ? map.toString() : "null");
                console.log("  |- Body Params: ", map2 ? map2.toString() : "null");
                
                // 创建一个自定义的Pair对象作为返回值
                var Pair = Java.use("android.util.Pair");
                var customSignature = "__CUSTOM_CLIENT_SIGN_VALUE_" + Date.now();
                
                console.log("  |- 返回自定义签名值: " + customSignature);
                
                return Pair.$new("__clientSign", customSignature);
            };
            console.log("[*] 已启用返回值修改功能");
        }
    });
}

// 额外功能：仅记录而不修改返回值
function logOnlyMode() {
    Java.perform(function() {
        var dClass = Java.use("ked.d");
        
        if (dClass && dClass.j) {
            dClass.j.implementation = function(request, map, map2, str) {
                console.log("[*] [日志模式] ked.d.j 方法被调用");
                
                // 记录输入参数
                console.log("  |- INPUT - URL: " + request.url().toString());
                console.log("  |- INPUT - Method: " + request.method());
                console.log("  |- INPUT - Query: ", map ? map.toString() : "null");
                console.log("  |- INPUT - Body: ", map2 ? map2.toString() : "null");
                
                // 调用原始方法
                var result = this.j(request, map, map2, str);
                
                // 记录输出结果
                if (result) {
                    console.log("  |- OUTPUT - Key: " + result.first);
                    console.log("  |- OUTPUT - Value: " + result.second);
                    console.log("  |- FINAL_PAIR: " + result.first + "=" + result.second);
                } else {
                    console.log("  |- OUTPUT - Result is null");
                }
                
                return result;
            };
            console.log("[*] 已启用日志记录模式");
        }
    });
}


// frida -Uf com.smile.gifmaker -l __NStokensig.js










