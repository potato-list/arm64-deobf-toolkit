const soName = "libnative-lib.so";
const targetFuncAddrs = [0x17CC];

function hookMultipleFunctions() {
    try {
        // 查找模块，增加异常处理
        const module = Process.findModuleByName(soName);
        if (!module) {
            console.log(`[-] 未找到模块: ${soName}`);
            return;
        }
        const baseAddr = module.base;
        console.log(`[*] 找到模块 ${soName}，基地址: ${baseAddr}`);

        targetFuncAddrs.forEach(offset => {
            const funcPtr = baseAddr.add(offset);
            console.log(`[*] 准备 Hook 函数地址: ${funcPtr} (偏移 0x${offset.toString(16)})`);
            
            Interceptor.attach(funcPtr, {
                onEnter: function(args) {
                    // 保存上下文，方便在onLeave中使用
                    this.resultPtr = args[0];  // 第一个参数：result指针
                    this.a2 = args[1];         // 第二个参数：a2值
                    
                    // 打印函数入参（针对ARM64的前2个参数）
                    console.log(`[+] 函数调用 - 入参:`);
                    console.log(`    result指针: 0x${this.resultPtr.toString(16)}`);
                    console.log(`    a2参数值:   0x${this.a2.toString(16)} (十进制: ${this.a2})`);
                    
                    // 可选：读取result指针指向的前4个QWORD值（函数会操作这4个值）
                    try {
                        console.log(`[+] result指针初始值:`);
                        for (let i = 0; i < 4; i++) {
                            const val = this.resultPtr.add(i * 8).readU64();
                            console.log(`    result[${i}]: 0x${val.toString(16)}`);
                        }
                    } catch (e) {
                        console.log(`[-] 无法读取result指针内容: ${e.message}`);
                    }
                    
                    // 可选：读取a2指向的内存（如果是有效指针）
                    try {
                        if (!this.a2.isNull()) {
                            console.log(`[+] a2指针指向的前16字节:`);
                            const buf = this.a2.readByteArray(16);
                            if (buf) {
                                console.log(`    ${hexdump(buf, { offset: 0, length: 16, header: false, ansi: true })}`);
                            }
                        }
                    } catch (e) {
                        console.log(`[-] 无法读取a2指针内容: ${e.message}`);
                    }
                },
                onLeave: function(retVal) {
                    // 打印返回值（函数返回的是result指针）
                    console.log(`[+] 函数返回 - 返回值:`);
                    console.log(`    返回指针: 0x${retVal.toString(16)}`);
                    
                    // 打印函数执行后result指针的内容变化
                    try {
                        console.log(`[+] result指针最终值:`);
                        for (let i = 0; i < 4; i++) {
                            const val = this.resultPtr.add(i * 8).readU64();
                            console.log(`    result[${i}]: 0x${val.toString(16)}`);
                        }
                    } catch (e) {
                        console.log(`[-] 无法读取执行后result指针内容: ${e.message}`);
                    }
                    
                    // 分隔线，方便阅读
                    console.log("--------------------------------------------------");
                }
            });
        });
        console.log(`[*] 成功 Hook ${targetFuncAddrs.length} 个函数 from ${soName}`);
    } catch (e) {
        console.log(`[-] Hook过程出错: ${e.message}`);
    }
}
setTimeout(hookMultipleFunctions, 3000);




// frida -Uf com.codoon.gps  -l test.js
