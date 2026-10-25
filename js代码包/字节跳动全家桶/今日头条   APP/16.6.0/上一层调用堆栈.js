// 等待模块加载完成，再获取地址（解决找不到 so 的问题）
setImmediate(function () {
    console.log("[*] 开始 Hook 小荷健康 metasec 函数指针...");

    // 延时等待 SO 加载
    setTimeout(function () {
        try {
            const so = Process.findModuleByName("libsscronet.so");

            if (!so) {
                console.error("[-] 未找到 libsscronet.so");
                Process.enumerateModules().forEach(m => {
                    console.log("    " + m.name);
                });
                return;
            }

            console.log("[+] 找到 libsscronet.so，基址：" + so.base);

            // ===================== 所有要监控的偏移量 =====================
            const offsets = [
                        0x446420
            ];

            // 批量生成指针
            const pointerList = offsets.map(offset => ({
                name: "qword_" + offset.toString(16).toUpperCase(),
                ptr: so.base.add(offset)
            }));

            console.log("[+] 总共加载监控指针数量：" + pointerList.length);

            // 轮询所有指针
            setInterval(() => {
                pointerList.forEach(item => {
                    try {
                        const func = item.ptr.readPointer();
                        if (func.isNull()) return;

                        const mod = Process.findModuleByAddress(func);
                        if (!mod) return;

                        console.log("\n[成功定位 " + item.name + " 对应的加密函数]");
                        console.log("SO 名称：", mod.name);
                        console.log("函数绝对地址：", func);
                        console.log("函数相对偏移：", "0x" + func.sub(mod.base).toString(16));
                    } catch (e) { }
                });
            }, 1000);

        } catch (e) {
            console.error("[-] 初始化失败：", e);
        }
    }, 3000);
});


// frida -Uf com.ss.android.article.news -l 上一层调用堆栈.js
// frida -Uf com.ss.android.article.news -l 不能动核心代码.js
// frida -Un Hypic -l 不能动核心代码.js
// 今日头条            com.ss.android.article.news

