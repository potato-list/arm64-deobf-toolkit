// Hook XhsHttpInterceptor.newInstance方法的Frida脚本
function hookXhsHttpInterceptor() {
    Java.perform(function() {
        console.log("[*] 开始Hook XhsHttpInterceptor类");

        // Hook newInstance(String str) 方法
        try {
            var XhsHttpInterceptorClass = Java.use("com.xingin.shield.http.XhsHttpInterceptor");
            
            // Hook newInstance(String) 方法
            var newInstanceMethod = XhsHttpInterceptorClass.newInstance.overload("java.lang.String");
            newInstanceMethod.implementation = function(token) {
                console.log("[+] 拦截到 newInstance(String) 调用");
                console.log("    参数 token: " + token);
                
                var result = this.newInstance(token);
                console.log("[+] newInstance(String) 返回值: " + result);
                console.log("[+] 返回值类型: " + typeof result);
                
                return result;
            };
            
            console.log("[*] 成功Hook newInstance(String) 方法");
        } catch (e) {
            console.log("[-] Hook newInstance(String) 方法失败: " + e);
        }

        // Hook newInstance(String, b<Request>) 方法
        try {
            // 需要先获取泛型接口类型
            var RequestClass = Java.use("okhttp3.Request");
            var PredicateClass = Java.use("yu9.b");
            
            var newInstanceMethod2 = XhsHttpInterceptorClass.newInstance.overload("java.lang.String", "yu9.b");
            newInstanceMethod2.implementation = function(token, predicate) {
                console.log("[+] 拦截到 newInstance(String, b<Request>) 调用");
                console.log("    参数 token: " + token);
                console.log("    参数 predicate: " + predicate);
                
                var result = this.newInstance(token, predicate);
                console.log("[+] newInstance(String, b<Request>) 返回值: " + result);
                console.log("[+] 返回值类型: " + typeof result);
                
                return result;
            };
            
            console.log("[*] 成功Hook newInstance(String, b<Request>) 方法");
        } catch (e) {
            console.log("[-] Hook newInstance(String, b<Request>) 方法失败: " + e);
        }

        // Hook 构造函数
        try {
            var constructor = XhsHttpInterceptorClass.$init.overload("java.lang.String", "yu9.b");
            constructor.implementation = function(token, predicate) {
                console.log("[+] 拦截到 XhsHttpInterceptor 构造函数调用");
                console.log("    参数 token: " + token);
                console.log("    参数 predicate: " + predicate);
                
                var result = this.$init(token, predicate);
                console.log("[+] 构造函数执行完成");
                
                return result;
            };
            
            console.log("[*] 成功Hook 构造函数");
        } catch (e) {
            console.log("[-] Hook 构造函数失败: " + e);
        }

        // Hook intercept方法
        try {
            var ChainClass = Java.use("okhttp3.Interceptor$Chain");
            var ResponseClass = Java.use("okhttp3.Response");
            
            var interceptMethod = XhsHttpInterceptorClass.intercept.overload("okhttp3.Interceptor$Chain");
            interceptMethod.implementation = function(chain) {
                console.log("[+] 拦截到 intercept 方法调用");
                console.log("    Chain对象: " + chain);
                
                try {
                    var request = chain.request();
                    console.log("    请求URL: " + request.url().toString());
                    console.log("    请求方法: " + request.method());
                    
                    // 获取请求头信息
                    var headers = request.headers();
                    console.log("    请求头数量: " + headers.size());
                    
                    for (var i = 0; i < headers.size(); i++) {
                        console.log("    Header " + i + ": " + headers.name(i) + " -> " + headers.value(i));
                    }
                } catch (e) {
                    console.log("    获取请求信息失败: " + e);
                }
                
                var result = this.intercept(chain);
                console.log("[+] intercept 方法返回值: " + result);
                
                if (result !== null) {
                    try {
                        console.log("    响应状态码: " + result.code());
                        console.log("    响应消息: " + result.message());
                        console.log("    响应URL: " + result.request().url().toString());
                        
                        // 获取响应头
                        var responseHeaders = result.headers();
                        console.log("    响应头数量: " + responseHeaders.size());
                        
                        for (var j = 0; j < responseHeaders.size(); j++) {
                            console.log("    Response Header " + j + ": " + responseHeaders.name(j) + " -> " + responseHeaders.value(j));
                        }
                    } catch (e) {
                        console.log("    获取响应信息失败: " + e);
                    }
                }
                
                return result;
            };
            
            console.log("[*] 成功Hook intercept 方法");
        } catch (e) {
            console.log("[-] Hook intercept 方法失败: " + e);
        }

        // 监控Native相关的调用
        try {
            var NativeClass = Java.use("com.xingin.shield.http.Native");
            
            // Hook initialize方法
            if (NativeClass.initialize) {
                var initMethod = NativeClass.initialize;
                initMethod.implementation = function(token) {
                    console.log("[+] 拦截到 Native.initialize 调用");
                    console.log("    Token参数: " + token);
                    
                    var result = this.initialize(token);
                    console.log("[+] Native.initialize 返回值: " + result);
                    
                    return result;
                };
                console.log("[*] 成功Hook Native.initialize 方法");
            }
            
            // Hook intercept方法
            if (NativeClass.intercept) {
                var nativeInterceptMethod = NativeClass.intercept;
                nativeInterceptMethod.implementation = function(chain, ptr) {
                    console.log("[+] 拦截到 Native.intercept 调用");
                    console.log("    Chain对象: " + chain);
                    console.log("    指针值: " + ptr);
                    
                    var result = this.intercept(chain, ptr);
                    console.log("[+] Native.intercept 返回值: " + result);
                    
                    return result;
                };
                console.log("[*] 成功Hook Native.intercept 方法");
            }
            
        } catch (e) {
            console.log("[-] Hook Native 类方法失败: " + e);
        }
    });
}

// 等待Java环境就绪后执行Hook
if (Java.available) {
    hookXhsHttpInterceptor();
} else {
    Java.performOnJavaAvailable(hookXhsHttpInterceptor);
}



// frida -Uf com.xingin.xhs -l test.js
