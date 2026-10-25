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
                0x46F589,
0x46F590,
0x46F598,
0x46F5A0,
0x46F5A8,
0x46F5A9,
0x46F5AA,
0x46F5AB,
0x46F5AC,
0x46F5AD,
0x46F5AE,
0x46F5AF,
0x46F5B0,
0x46F5B8,
0x46F5C0,
0x46F5C8,
0x46F5D0,
0x46F5D8,
0x46F5E0,
0x46F5E8,
0x46F5F0,
0x46F5F8,
0x46F5F9,
0x46F5FA,
0x46F5FB,
0x46F5FC,
0x46F5FD,
0x46F5FE,
0x46F5FF,
0x46F600,
0x46F608,
0x46F610,
0x46F618,
0x46F620,
0x46F628,
0x46F630,
0x46F638,
0x46F640,
0x46F648,
0x46F650,
0x46F658,
0x46F660,
0x46F668,
0x46F670,
0x46F671,
0x46F672,
0x46F673,
0x46F674,
0x46F675,
0x46F676,
0x46F677,
0x46F678,
0x46F679,
0x46F67A,
0x46F67B,
0x46F67C,
0x46F67D,
0x46F67E,
0x46F67F,
0x46F680,
0x46F688,
0x46F690,
0x46F698,
0x46F69C,
0x46F6A0,
0x46F6A8,
0x46F6B0,
0x46F6B8,
0x46F6C0,
0x46F6C8,
0x46F6D0,
0x46F6D8,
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


// frida -Uf com.f100.android -l 上一层调用堆栈.js
// frida -Uf com.f100.android -l 不能动核心代码.js
// 幸福里找房           com.f100.android

