// 目标类完整路径
const TARGET_CLASS = "com.yxcorp.gifshow.util.CPU";

// Frida 脚本入口
function hookCPUClass() {
    console.log("[+] 开始 Hook com.yxcorp.gifshow.util.CPU 类...");

    // Java 层执行
    Java.perform(function () {
        try {
            // 获取 CPU 类
            const CPUClass = Java.use(TARGET_CLASS);
            console.log("[+] 成功找到 CPU 类");

            // ==================== Hook getClock() ====================
            // public static native String getClock(Context context, byte[] bArr, int i10);
            CPUClass.getClock.overload("android.content.Context", "[B", "int").implementation = function (context, byteArr, i10) {
                console.log("\n========== Hook getClock 触发 ==========");
                console.log("Context =", context);
                console.log("byte[] 长度 =", byteArr ? byteArr.length : "null");
                console.log("int 参数 =", i10);

                // 调用原始方法，获取返回值
                const result = this.getClock(context, byteArr, i10);
                console.log(" sig =", result);
                console.log("=======================================\n");

                // 可以在这里篡改返回值
                // return "hooked_clock_123456";

                return result;
            };
            console.log("[+] Hook getClock 完成");

            // ==================== Hook getMagic() ====================
            // public static native String getMagic(Context context, int i10);
            CPUClass.getMagic.overload("android.content.Context", "int").implementation = function (context, i10) {
                console.log("\n========== Hook getMagic 触发 ==========");
                console.log("Context =", context);
                console.log("int 参数 =", i10);

                // 调用原始方法
                const result = this.getMagic(context, i10);
                console.log("getMagic 返回值 =", result);
                console.log("=======================================\n");

                // 可以在这里篡改返回值
                // return "hooked_magic_7890";

                return result;
            };
            console.log("[+] Hook getMagic 完成\n");

        } catch (error) {
            console.error("[-] Hook 失败:", error.message);
        }
    });
}

// 立即执行
setImmediate(hookCPUClass);

 // frida -Uf com.smile.gifmaker -l Java代码还原.js