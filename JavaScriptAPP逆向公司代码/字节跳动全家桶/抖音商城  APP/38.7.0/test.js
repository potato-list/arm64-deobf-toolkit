const soName = "libsscronet.so";
const targetOffset = 0x12d544;

const hooked = {};

function isValidPtr(p, module) {

    try {

        return (
            p.compare(module.base) > 0 &&
            p.compare(module.base.add(module.size)) < 0
        );

    } catch (e) {

        return false;
    }
}

function safeReadCString(p) {

    try {

        if (p.isNull())
            return null;

        return p.readCString();

    } catch (e) {

        return null;
    }
}

function hookDynamic(ptrValue, tag) {

    const key = ptrValue.toString();

    if (hooked[key])
        return;

    hooked[key] = true;

    console.log("\n[+] dynamic hook =>", ptrValue, tag);

    try {

        Interceptor.attach(ptrValue, {

            onEnter(args) {

                console.log(`\n==== dynamic enter ${tag} ====`);

                for (let i = 0; i < 6; i++) {

                    try {

                        console.log("arg" + i, args[i]);

                        const s = safeReadCString(args[i]);

                        if (s)
                            console.log("str =>", s);

                    } catch (e) {}
                }
            },

            onLeave(ret) {

                console.log("ret =>", ret);

                try {

                    const s = safeReadCString(ret);

                    if (s)
                        console.log("ret str =>", s);

                } catch (e) {}
            }
        });

    } catch (e) {

        console.log("hook fail:", e);
    }
}

function mainHook(module) {

    const target = module.base.add(targetOffset);

    console.log("[+] hook target =>", target);

    Interceptor.attach(target, {

        onEnter(args) {

            console.log("\n========== target enter ==========");

            /*
             * 观察常见 BLR 寄存器
             */

            const regs = [
                this.context.x8,
                this.context.x9,
                this.context.x10,
                this.context.x11,
                this.context.x12
            ];

            regs.forEach((r, idx) => {

                try {

                    if (isValidPtr(r, module)) {

                        console.log(
                            `[+] possible fn ptr x${idx + 8} =>`,
                            r
                        );

                        console.log(
                            DebugSymbol.fromAddress(r)
                        );

                        hookDynamic(
                            r,
                            "x" + (idx + 8)
                        );
                    }

                } catch (e) {}
            });

            /*
             * backtrace
             */

            console.log(
                Thread.backtrace(
                    this.context,
                    Backtracer.ACCURATE
                )
                .map(DebugSymbol.fromAddress)
                .join("\n")
            );
        }
    });
}

function wait() {

    const timer = setInterval(() => {

        const module = Process.findModuleByName(soName);

        if (module) {

            clearInterval(timer);

            console.log("[*] loaded");
            console.log("[*] base:", module.base);

            mainHook(module);
        }

    }, 1000);
}

wait();