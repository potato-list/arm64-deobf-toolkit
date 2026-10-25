const soName = "libsscronet.so";
const targetFuncAddrs = [0x38FBDC]; // ← 在这里添加你要 hook 的所有偏移

function hookMultipleFunctions() {
    const baseAddr = Process.findModuleByName(soName).base;

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);
            Interceptor.attach(funcPtr, {
                onEnter: function (args) {
                for (let i = 0; i < 10; i++) {
                    const arg_ptr = args[i];
                    let arg_real_data = "NULL/非法指针";
                    if (arg_ptr && arg_ptr != 0xffffffffffffffe0 && arg_ptr != 0xffffffffffffffff) {
                        try {
                            arg_real_data = arg_ptr.readCString();
                        } catch (e) {
                            arg_real_data = "非字符串类型";
                        }
                    }
                    const argIndex = i + 1;
                    console.log(`[+] [0x${offset.toString(16)}] 入参${argIndex}: ${arg_ptr} | 内容: ${arg_real_data}`);
                }
                const ret_val = this.returnValue;
                let ret_content = "NULL/非法返回值";
                if (ret_val && ret_val != 0xffffffffffffffe0 && ret_val != 0xffffffffffffffff) {
                    ret_content = ret_val;
                }
                console.log(`[+] [0x${offset.toString(16)}] 返回值: ${ret_content}`);
                console.log(`[+] [0x${offset.toString(16)}] 入参2: ${args[1]}`); // __int128* a2
                // console.log(`[+] [0x${offset.toString(16)}] 入参3: ${args[2]}`); // __int64* p_s
                // console.log(`[+] [0x${offset.toString(16)}] 入参4: ${args[3]}`); // __int64* size
                // console.log(`[+] [0x${offset.toString(16)}] 入参5: ${args[4]}`); // _WORD* a5
                // console.log(`[+] [0x${offset.toString(16)}] 入参6: ${args[5]}`); // _WORD* a5
                // console.log(`[+] [0x${offset.toString(16)}] 入参7: ${args[6]}`);
                // console.log(`[+] [0x${offset.toString(16)}] 入参8: ${args[7]}`);
                // console.log(`[+] [0x${offset.toString(16)}] 入参9: ${args[8]}`);
            },

            onLeave: function () {
                const realRetValue = this.context.x0;
                console.log(`[+] [0x${offset.toString(16)}] 返回值: 0x${realRetValue.toString(16)}`);
            }
        });
    });

    console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
}

setTimeout(hookMultipleFunctions, 1000);


// frida -Uf com.ss.android.ugc.aweme  -l 最终结果.js


// com.Qunar





