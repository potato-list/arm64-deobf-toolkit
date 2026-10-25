// 得物APP newSign 抓取脚本（精准拦截签名生成）
(function() {
    'use strict';

    console.log("[+] 得物 newSign 精准抓取脚本启动...");

    // 延迟8秒，等待所有类加载完成（适配得物慢加载+混淆）
    setTimeout(() => {
        try {
            Java.perform(() => {
                console.log("[+] 开始Hook 签名生成核心逻辑...");

                // ========== 1. Hook 字符串拼接（newSign常由参数拼接生成） ==========
                try {
                    const StringBuilder = Java.use("java.lang.StringBuilder");
                    // Hook StringBuilder.append（拼接参数）
                    StringBuilder.append.overload("java.lang.String").implementation = function(str) {
                        const result = this.append(str);
                        // console.log(result)
                        // 过滤签名相关关键词
                        const signKeys = ["newSign", "sign", "timestamp", "device_id", "nonce", "token", "mobile"];
                        if (str && signKeys.some(key => str.includes(key) || this.toString().includes(key))) {
                            console.log("\n===== [签名参数拼接] =====");
                            // console.log("拼接字符串：", str);
                            console.log("当前完整拼接：", this.toString());
                        }

                        return result;
                    };
                    console.log("[+] 成功Hook StringBuilder.append()");
                } catch (e) {
                    console.log("[-] Hook StringBuilder失败：", e.message);
                }

                // ========== 2. Hook 加密算法（MD5/SHA256，newSign核心生成算法） ==========
                // Hook MD5
                try {
                    const MessageDigest = Java.use("java.security.MessageDigest");
                    MessageDigest.digest.overload().implementation = function() {
                        const result = this.digest();
                        // 转换为16进制字符串（MD5结果）
                        const hexStr = bytesToHex(result);
                        // 过滤签名长度（MD5=32位，SHA256=64位）
                        if (hexStr.length === 32 || hexStr.length === 64) {
                        }
                        return result;
                    };
                    console.log("[+] 成功Hook MessageDigest.digest()");
                } catch (e) {
                    console.log("[-] Hook MessageDigest失败：", e.message);
                }

                // ========== 3. Hook Map/HashMap（存储签名参数） ==========
                try {
                    const HashMap = Java.use("java.util.HashMap");
                    HashMap.put.implementation = function(key, value) {
                        const result = this.put(key, value);
                        // 过滤签名相关Key
                        if (key && (key.toString() === "newSign" || key.toString() === "sign" || key.toString().includes("sign"))) {
                            // console.log("Key：", key);
                            console.log("newSign", value);
                            // 打印完整Map
                            console.log("完整参数Map：", this.toString());
                        }
                        return result;
                    };
                    console.log("[+] 成功Hook HashMap.put()");
                } catch (e) {
                    console.log("[-] Hook HashMap失败：", e.message);
                }

                // ========== 4. Hook OkHttp拦截器（绕过混淆，抓取最终请求参数） ==========
                try {
                    const Interceptor = Java.use("okhttp3.Interceptor");
                    // Hook 拦截器的intercept方法（得物所有请求都会走拦截器）
                    Interceptor.intercept.implementation = function(chain) {
                        try {
                            const request = chain.request();
                            const url = request.url().toString();
                            // 只关注包含sign/newSign的请求
                            if (url.includes("sign") || url.includes("newSign") || url.includes("login") || url.includes("api")) {
                                console.log("\n===== [拦截器请求参数] =====");
                                console.log("请求URL：", url);
                                // 抓取请求参数（URL Query + Body）
                                const query = request.url().query();
                                if (query) {
                                    console.log("URL参数：", query);
                                }
                                // 抓取请求体
                                const body = request.body();
                                if (body) {
                                    const buffer = Java.use("okio.Buffer").$new();
                                    body.writeTo(buffer);
                                    try {
                                        const bodyStr = buffer.readUtf8();
                                        if (bodyStr.includes("newSign") || bodyStr.includes("sign")) {
                                            console.log("请求体（含newSign）：", bodyStr);
                                        }
                                    } catch (e) {}
                                }
                            }
                        } catch (e) {}
                        return this.intercept(chain);
                    };
                    console.log("[+] 成功Hook OkHttp Interceptor.intercept()");
                } catch (e) {
                    console.log("[-] Hook OkHttp拦截器失败：", e.message);
                }

                // ========== 工具函数：字节数组转16进制（解密MD5/SHA结果） ==========
                function bytesToHex(bytes) {
                    const hexArray = "0123456789abcdef".split("");
                    let hex = "";
                    for (let i = 0; i < bytes.length; i++) {
                        const v = bytes[i] & 0xFF;
                        hex += hexArray[v >> 4] + hexArray[v & 0x0F];
                    }
                    return hex;
                }

                console.log("[+] 所有签名Hook初始化完成！");
                console.log("[+] 操作APP（登录/提交订单）触发newSign生成...");

            });
        } catch (e) {
            console.log("[-] Java层Hook失败：", e.message);
        }
    }, 8000); // 延迟8秒，适配得物混淆类加载

})();

// frida -Uf com.shizhuang.duapp -l newSign.js




