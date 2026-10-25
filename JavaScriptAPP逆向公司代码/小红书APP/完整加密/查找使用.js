function hookDlopenLite() {
    try {
        var libdl = Process.findModuleByName("libdl.so");
        if (!libdl) {
            libdl = Process.findModuleByPath("/apex/com.android.runtime/lib64/bionic/libdl.so") ||
                    Process.findModuleByPath("/system/lib64/libdl.so");
        }

        if (!libdl) return false;
        // 2. 直接从libdl查找函数（移除内存扫描）
        var dlopen = libdl.findExportByName("dlopen");
        var android_dlopen_ext = libdl.findExportByName("android_dlopen_ext");
        if (dlopen) {
            Interceptor.attach(dlopen, {
                onEnter: function (args) {
                    try {
                        if (args[0] && !args[0].isNull()) {
                            const path = args[0].readCString();
                            if (path && path.includes(".so")) {
                            }
                        }
                    } catch (e) {}
                }
            });
        }

        // 4. Hook android_dlopen_ext
        if (android_dlopen_ext) {
            Interceptor.attach(android_dlopen_ext, {
                onEnter: function (args) {
                    try {
                        if (args[0] && !args[0].isNull()) {
                            const path = args[0].readCString();
                            if (path && path.includes(".so")) {
                                console.log(`[android_dlopen_ext] ${path}`);
                            }
                        }
                    } catch (e) {}
                }
            });
        }

        // 5. 极简模块监听（只打印关键so）
        Process.events.listen('module-added', function (module) {
            try {
                if (module.name && module.name.endsWith(".so") &&
                    !module.path.includes("/system/") && !module.path.includes("/vendor/")) {
                    console.log(`[B站加载SO] ${module.name} - ${module.path}`);
                }
            } catch (e) {}
        });
        return true;
    } catch (e) {
        return false;
    }

}
hookDlopenLite();
// frida -Uf  com.jump.first_business_project  -l 查找使用.js
// 得物              com.shizhuang.duapp
// frida -Uf com.xingin.xhs -l 查找使用.js
// 携程旅行            ctrip.android.view

// 养基宝             yangjibao.app

// 黄金天眼                    com.wiki.fgold
