// Frida Hook 脚本（ARM64）- 终极完整版（安卓适配）
const TARGET_MODULE = "libsscronet.so";
const FUNC_OFFSET = 0x38FBDC;

// 工具函数：安全读取指针（恢复空指针判断 + 容错）
function safeReadPointer(ptrAddr) {
    // if (ptrAddr.isNull() || !ptrAddr.isValid()) return "NULL/Invalid";
    try {
        return ptrAddr.readPointer();
    } catch (e) {
        return `[ReadErr] ${e.message}`;
    }
}

// 工具函数：安全读取UInt32
function safeReadUInt32(ptrAddr) {
    if (ptrAddr.isNull() || !ptrAddr.isValid()) return "NULL/Invalid";
    try {
        return ptrAddr.readUInt32();
    } catch (e) {
        return `[ReadErr] ${e.message}`;
    }
}

// 工具函数：安全读取U8
function safeReadU8(ptrAddr) {
    // if (ptrAddr.isNull() || !ptrAddr.isValid()) return "NULL/Invalid";
    try {
        return ptrAddr.readU8();
    } catch (e) {
        return `[ReadErr] ${e.message}`;
    }
}

// 工具函数：安全读取U128
function safeReadU128(ptrAddr) {
    if (ptrAddr.isNull() || !ptrAddr.isValid()) return "NULL/Invalid";
    try {
        return ptrAddr.readU128();
    } catch (e) {
        return `[ReadErr] ${e.message}`;
    }
}

// 工具函数：安卓适配的字符串读取（仅UTF8 + 二进制十六进制）
function tryReadString(ptrAddr, maxLen = 512) {
    // if (ptrAddr.isNull() || !ptrAddr.isValid()) return "NULL/Invalid";
    try {
        // 优先读UTF8字符串
        const str = ptrAddr.readUtf8String(maxLen);
        if (str.length > 0) {
            // 过滤不可见字符，只保留可打印字符
            const printableStr = str.replace(/[\x00-\x1F\x7F-\xFF]/g, ".");
            return printableStr.length > 0 ? printableStr : `[Binary] 0x${ptrAddr.toString(16)}`;
        }
    } catch (e) {}

    try {
        // 读取二进制数据（前32字节）转十六进制
        const buf = ptrAddr.readByteArray(32);
        if (buf) {
            const hex = buf.toString("hex").match(/.{1,2}/g)?.join(" ") || "";
            return `[Hex] ${hex} (0x${ptrAddr.toString(16)})`;
        }
    } catch (e) {}

    return `[Unreadable] 0x${ptrAddr.toString(16)}`;
}

// 工具函数：读取a1结构体（全try/catch，单个偏移出错不影响整体）
function readA1Struct(a1) {
    // if (a1.isNull() || !a1.isValid()) return "a1 is NULL/Invalid";
    
    const structData = {};
    const offsets = [
        { off: 0, type: "ptr", desc: "off_5D8138 (vtable)" },
        { off: 8, type: "ptr", desc: "off_5D8230 (vtable)" },
        { off: 16, type: "ptr", desc: "赋值为a2" },
        { off: 24, type: "ptr", desc: "赋值为a4" },
        { off: 32, type: "ptr", desc: "赋值为a5" },
        { off: 40, type: "ptr", desc: "赋值为0" },
        { off: 48, type: "ptr", desc: "赋值为a3" },
        { off: 56, type: "u8", desc: "赋值为a7 (char)" },
        { off: 57, type: "u8", desc: "赋值为a8 (char)" },
        { off: 58, type: "u8", desc: "赋值为a9 (char)" },
        { off: 59, type: "u8", desc: "赋值为a10 (char)" },
        { off: 64, type: "u128", desc: "赋值为0 (OWORD)" },
        { off: 80, type: "u128", desc: "赋值为0 (OWORD)" },
        { off: 184, type: "u8", desc: "赋值为0 (char)" },
        { off: 176, type: "ptr", desc: "赋值为0" },
        { off: 188, type: "u32", desc: "赋值为0 (DWORD)" },
        { off: 191, type: "u32", desc: "赋值为0 (DWORD)" },
        { off: 200, type: "ptr", desc: "赋值为0" },
        { off: 224, type: "u8", desc: "赋值为0 (char)" },
        { off: 225, type: "u8", desc: "赋值为a11 (char)" },
        { off: 256, type: "ptr", desc: "赋值为0" },
        { off: 232, type: "ptr", desc: "赋值为0" },
        { off: 240, type: "ptr", desc: "赋值为0" },
        { off: 248, type: "u32", desc: "赋值为0 (DWORD)" },
        { off: 1880, type: "u32", desc: "赋值为1 (DWORD)" },
        { off: 1944, type: "u8", desc: "赋值为0 (char)" },
        { off: 1952, type: "ptr", desc: "赋值为0" },
        { off: 1904, type: "ptr", desc: "v19 = *(_QWORD *)(a1 + 1904) (原函数关键偏移)" }
    ];

    offsets.forEach(item => {
        try {
            let val;
            const addr = a1.add(item.off);
            switch (item.type) {
                case "ptr": val = safeReadPointer(addr); break;
                case "u8": val = safeReadU8(addr); break;
                case "u32": val = safeReadUInt32(addr); break;
                case "u128": val = safeReadU128(addr); break;
                default: val = "Unsupported type";
            }
            structData[`a1 + ${item.off}`] = { val, desc: item.desc };
        } catch (e) {
            structData[`a1 + ${item.off}`] = { val: `[Err] ${e.message}`, desc: item.desc };
        }
    });
    return structData;
}

// 工具函数：读取a4内存（分步try/catch）
function readA4Memory(a4) {
    // if (a4.isNull() || !a4.isValid()) return ["a4 is NULL/Invalid"];
    const a4Data = [];
    for (let i = 0; i < 10; i++) {
        try {
            const offset = i * 8;
            const addr = a4.add(offset);
            const val = safeReadPointer(addr);
            a4Data.push(`a4 + ${offset}: ${val} (0x${val ? val.toString(16) : "NULL"}) → ${tryReadString(val)}`);
        } catch (e) {
            a4Data.push(`a4 + ${i*8}: [Err] ${e.message}`);
        }
    }
    return a4Data;
}

// 工具函数：读取a6内存（分步try/catch，避免单偏移出错中断）
function readA6Memory(a6) {
    // if (a6.isNull() || !a6.isValid()) return ["a6 is NULL/Invalid"];
    const a6Data = [];
    // 先读关键偏移608
    try {
        const a6_608 = safeReadUInt32(a6.add(608));
        a6Data.push(`a6 + 608 (DWORD): ${a6_608} (0x${a6_608.toString(16)})`);
    } catch (e) {
        a6Data.push(`a6 + 608: [Err] ${e.message}`);
    }
    // 读前20个QWORD（分步try/catch）
    a6Data.push("a6 前20个QWORD:");
    for (let i = 0; i < 20; i++) {
        try {
            const offset = i * 8;
            const addr = a6.add(offset);
            const val = safeReadPointer(addr);
            a6Data.push(`  a6 + ${offset}: ${val} (0x${val ? val.toString(16) : "NULL"}) → ${tryReadString(val)}`);
        } catch (e) {
            a6Data.push(`  a6 + ${i*8}: [Err] ${e.message}`);
        }
    }
    return a6Data;
}

function main() {
    let moduleBase;
    try {
        moduleBase = ptr(Process.findModuleByName(TARGET_MODULE).base);
    } catch (e) {
        console.log(`[-] 找不到模块 ${TARGET_MODULE}: ${e.message}`);
        return;
    }
    const funcAddr = moduleBase.add(FUNC_OFFSET);

    console.log(`[+] ====== Hook 初始化完成 ======`);
    console.log(`[+] 模块基址: 0x${moduleBase.toString(16)}`);
    console.log(`[+] Hook地址: 0x${funcAddr.toString(16)}`);
    console.log(`[+] ============================\n`);

    // Hook函数（全流程try/catch）
    Interceptor.attach(funcAddr, {
        onEnter: function (args) {
            try {
                const ctx = this.context;
                console.log(`[+] ====== sub_38FBDC 调用 (${new Date().toLocaleString()}) ======`);

                // 1. 解析所有参数（寄存器+栈）
                const a1 = ctx.x0;
                const a2 = ctx.x1;
                const a3 = ctx.x2;
                const a4 = ctx.x3;
                const a5 = ctx.x4;
                const a6 = ctx.x5;
                const a7 = ctx.w6 & 0xff;
                const a8 = ctx.w7 & 0xff;

                const sp = ctx.sp;
                const a9 = safeReadU8(sp.add(0));
                const a10 = safeReadU8(sp.add(8));
                const a11 = safeReadU8(sp.add(16));
                const a12 = safeReadPointer(sp.add(24));
                const a13 = safeReadPointer(sp.add(32));

                // 2. 打印基础参数（确保执行完成）
                console.log(`\n[1] 基础参数（寄存器+栈）:`);
                console.log(`  a1 (x0)      : 0x${a1.toString(16)} → ${tryReadString(a1)}`);
                console.log(`  a2 (x1)      : 0x${a2.toString(16)} → ${tryReadString(a2)}`);
                console.log(`  a3 (x2)      : 0x${a3.toString(16)} → ${tryReadString(a3)}`);
                console.log(`  a4 (x3)      : 0x${a4.toString(16)} → 指向值: ${safeReadPointer(a4)} → ${tryReadString(safeReadPointer(a4))}`);
                console.log(`  a5 (x4)      : 0x${a5.toString(16)} → ${tryReadString(a5)}`);
                console.log(`  a6 (x5)      : 0x${a6.toString(16)} → ${tryReadString(a6)}`);
                console.log(`  a7 (w6)      : ${a7} (0x${a7.toString(16)}) → ASCII: ${a7 >= 32 && a7 <= 126 ? String.fromCharCode(a7) : "不可见"}`);
                console.log(`  a8 (w7)      : ${a8} (0x${a8.toString(16)}) → ASCII: ${a8 >= 32 && a8 <= 126 ? String.fromCharCode(a8) : "不可见"}`);
                console.log(`  a9 (sp+0)    : ${a9} (0x${a9.toString(16)}) → ASCII: ${a9 >= 32 && a9 <= 126 ? String.fromCharCode(a9) : "不可见"}`);
                console.log(`  a10 (sp+8)   : ${a10} (0x${a10.toString(16)}) → ASCII: ${a10 >= 32 && a10 <= 126 ? String.fromCharCode(a10) : "不可见"}`);
                console.log(`  a11 (sp+16)  : ${a11} (0x${a11.toString(16)}) → ASCII: ${a11 >= 32 && a11 <= 126 ? String.fromCharCode(a11) : "不可见"}`);
                console.log(`  a12 (sp+24)  : 0x${a12 ? a12.toString(16) : "NULL"} → ${tryReadString(a12)}`);
                console.log(`  a13 (sp+32)  : 0x${a13 ? a13.toString(16) : "NULL"} → ${tryReadString(a13)}`);

                // 3. 打印a6数据（分步执行）
                console.log(`\n[2] a6 关键数据:`);
                const a6Mem = readA6Memory(a6);
                a6Mem.forEach(line => console.log(`  ${line}`));

                // 4. 打印a4数据
                console.log(`\n[3] a4 指向的内存（前10个QWORD）:`);
                const a4Mem = readA4Memory(a4);
                a4Mem.forEach(line => console.log(`  ${line}`));

                // 5. 打印a1结构体
                console.log(`\n[4] a1 结构体关键偏移:`);
                const a1Struct = readA1Struct(a1);
                if (typeof a1Struct === "string") {
                    console.log(`  ${a1Struct}`);
                } else {
                    Object.entries(a1Struct).forEach(([offset, data]) => {
                        console.log(`  ${offset}: ${data.val} → ${data.desc}`);
                    });
                }

                // 6. 打印调用栈（容错）
                console.log(`\n[5] 完整调用栈:`);
                try {
                    const backtrace = Thread.backtrace(this.context, Backtracer.ACCURATE);
                    backtrace.forEach((addr, idx) => {
                        try {
                            const symbol = DebugSymbol.fromAddress(addr);
                            const modOffset = addr.sub(moduleBase).toString(16).padStart(8, "0");
                            console.log(`  [${idx}] 0x${addr.toString(16)} → ${symbol.moduleName}!${symbol.name || "unknown"} (模块内偏移: 0x${modOffset})`);
                        } catch (e) {
                            console.log(`  [${idx}] 0x${addr.toString(16)} → [Err] ${e.message}`);
                        }
                    });
                } catch (e) {
                    console.log(`  [Err] 读取调用栈失败: ${e.message}`);
                }

                console.log(`\n[+] ====== 参数打印完成 ======\n`);
            } catch (e) {
                console.log(`[-] onEnter 执行异常: ${e.message}`);
                console.log(e.stack);
            }
        },
        
        
        onLeave: function (retval) {
            try {
                console.log(`[+] sub_38FBDC 返回值: 0x${retval.toString(16)} → ${tryReadString(retval)}`);
                console.log(`[+] ============================\n`);
            } catch (e) {
                console.log(`[-] onLeave 执行异常: ${e.message}`);
            }
        }
    });

    console.log(`[+] Hook 已生效，等待函数调用...\n`);
}

// 全局异常捕获
try {
    setImmediate(main);
} catch (e) {
    console.log(`[-] 脚本初始化失败: ${e.message}`);
    console.log(e.stack);
}

// frida -Uf com.ss.android.ugc.aweme -l 获取参数.js
