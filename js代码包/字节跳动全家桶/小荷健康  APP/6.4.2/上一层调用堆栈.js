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
                0x36A9E8,
                0x36A9F0,
                0x36A9F8,
                0x36AA00,
                0x36AA08,
                0x36AA10,
                0x36AA18,
                0x36AA20,
                0x36AA28,
                0x36AA30,
                0x36AA38,
                0x36AA40,
                0x36AA48,
                0x36AA50,
                0x36AA58,
                0x36AA60,
                0x36AA68,
                0x36AA70,
                0x36AA78,
                0x36AA80,
                0x36AA88,
                0x36AA90,
                0x36AA98,
                0x36AAA0,
                0x36AAA8,
                0x36AAB0,
                0x36AAB8,
                0x36AAC0,
                0x36AAC8,
                0x36AAD0,
                0x36AAD8,
                0x36AAE0,
                0x36AAE8,
                0x36AAF0,
                0x36AAF8,
                0x36AB00,
                0x36AB01,
                0x36AB02,
                0x36AB03,
                0x36AB04,
                0x36AB05,
                0x36AB06,
                0x36AB07,
                0x36AB08,
                0x36AB10,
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

                        console.log("\n[✅ 成功定位 " + item.name + " 对应的加密函数]");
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