const soName = "libmetasec_ml.so";

function hookCallerOfStub() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.log("[-] 未找到模块");
        return;
    }
    const base = module.base;
    const targetFunc = base.add(0x2c6858);

    console.log("[+] 已挂钩目标函数 0x2c6858");
    console.log("[+] 重点：只打印【上一层是谁调用的它】\n");

    Interceptor.attach(targetFunc, {
        onEnter: function(args) {
            console.log("\n==================================================");
            console.log("🔥 🔥 🔥 目标函数被调用！");
            console.log("==================================================");

            // --------------------------
            // 【核心】获取 上一层调用者地址
            // --------------------------
            const caller = this.returnAddress;
            console.log("[📞 直接上一层调用者地址] =>", caller);
            console.log("[📞 调用者相对偏移] =>", caller.sub(module.base));

            // --------------------------
            // 【可选】打印调用栈（最顶部 = 直接调用者）
            // --------------------------
            console.log("\n[🧾 完整调用栈（从上到下：最近 → 最远）]");
            const bt = Thread.backtrace(this.context, Backtracer.ACCURATE)
                .map(DebugSymbol.fromAddress)
                .join("\n");
            console.log(bt);

            // --------------------------
            // 打印传入的参数（就是上层传进来的）
            // --------------------------
            console.log("\n[📥 上层传进来的参数（你要的来源）]");
            for (let i = 0; i < 20; i++) {
                console.log(`args[${i}] =`, args[i]);
            }

            console.log("\n[✅ 以上就是：谁调用它 + 传了什么进来]\n");
        }
    });
}

setTimeout(hookCallerOfStub, 3000);





