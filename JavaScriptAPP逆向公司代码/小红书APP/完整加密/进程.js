// 纯净版：只监控 libmsaoaidsec.so + 正确显示进程名
function hookTargetSo() {
    try {
        var libc = Process.findModuleByName("libc.so");
        if (!libc) {
            libc = Process.findModuleByPath("/apex/com.android.runtime/lib64/bionic/libc.so") ||
                Process.findModuleByPath("/system/lib64/libc.so") ||
                Process.findModuleByPath("/system/lib/libc.so");
        }
        if (!libc) return;

        // ✅ 最稳获取进程包名（100% 不显示 PID，显示真实包名）
        function getPackageName() {
            try {
                return Java.use("android.app.ActivityThread").currentApplication().getPackageName();
            } catch (e) {
                return File.readAllText("/proc/self/cmdline").split("\0")[0];
            }
        }

        // 等待 Java 环境初始化
        setTimeout(function() {
            var packageName = getPackageName();

            var dlopen = libc.findExportByName("android_dlopen_ext") || libc.findExportByName("dlopen");
            if (dlopen) {
                Interceptor.attach(dlopen, {
                    onEnter: function (args) {
                        try {
                            var soPath = args[0].readCString();
                            if (soPath && soPath.indexOf("libmsaoaidsec.so") !== -1) {
                                console.log("\n🔥 目标SO加载 => libmsaoaidsec.so");
                                console.log("✅ 所属进程 => " + packageName);
                            }
                        } catch (e) {}
                    }
                });
                console.log("[+] 只监控 libmsaoaidsec.so 启动成功！");
            }
        }, 1000); // 延迟1秒等环境初始化

    } catch (e) {}
}

// ❌ 关闭线程HOOK（你不需要偏移日志）
// hookThreadCreate();

// 只运行目标SO监控
hookTargetSo();