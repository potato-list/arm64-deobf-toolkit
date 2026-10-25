const SO_NAME = "libsgmainso-6.8.260404.so";

function hookDispatcher(module) {
    // 1. Hook 总控函数入口
    const targetAddr = module.base.add(0x1308E4);
    console.log(`[*] 已挂载总控分析点: ${targetAddr}`);

    Interceptor.attach(targetAddr, {
        onEnter(args) {
            console.log("\n========== 进入总控分发 [sub_1308E4] ==========");
        },
        onLeave(retval) {
            // 2. 当函数准备退出时，说明上面的 psub_58740 字符串解密函数已经全部执行完毕！
            console.log("[*] sub_1308E4 执行完毕，开始偷窥解密后的全局变量...");

            const targets = [
                { name: "unk_2EBCC5", offset: 0x2EBCC5 },
                { name: "unk_2EBCD8", offset: 0x2EBCD8 },
                { name: "unk_2EBD14", offset: 0x2EBD14 },
                { name: "unk_2EBD89", offset: 0x2EBD89 },
                { name: "unk_2EBDA3", offset: 0x2EBDA3 }
            ];

            targets.forEach(t => {
                const addr = module.base.add(t.offset);
                try {
                    // 尝试作为字符串读取
                    const strVal = addr.readCString();
                    if (strVal && strVal.length > 0) {
                        console.log(` [★解密成功] ${t.name} -> 字幕明文: ${strVal}`);
                    } else {
                        // 如果不是字符串，打印 Hex 看看是不是 Key 或者明文数组
                        console.log(` [★数据明文] ${t.name} -> 内存十六进制: \n${hexdump(addr, { length: 32, header: false, answers: false })}`);
                    }
                } catch (e) {
                    console.log(` [-] 读取 ${t.name} 失败: ${e.message}`);
                }
            });
            console.log("================================================\n");
        }
    });
}

function main() {
    let module = Process.findModuleByName(SO_NAME);
    if (module) { hookDispatcher(module); }
    else {
        const timer = setInterval(() => {
            module = Process.findModuleByName(SO_NAME);
            if (module) { clearInterval(timer); hookDispatcher(module); }
        }, 100);
    }
}
main();