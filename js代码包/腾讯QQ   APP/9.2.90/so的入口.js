/**
 * 腾讯图灵盾与设备指纹明文全量剥离审计扩展
 */
function runFingerprintExtractor() {
    Java.perform(function () {
        console.log("[*] 正在启动底层指纹原材料无损剥离系统...");

        var MessageDigest = Java.use("java.security.MessageDigest");

        // 🎯 精准拦截：吃进所有流经 MD5/SHA 引擎的指纹明文
        MessageDigest.update.overload('[B').implementation = function (input) {
            if (input && input.length > 0) {

                // 💡 针对长度为 294 的大数块（ASN.1 结构或公钥特征）单独进行深度审计
                if (input.length === 294 || (input[0] === 0x30 && input[1] === 0x82)) {
                    console.log(`\n================ [⚡ 捕获到 294 字节核心硬件/证书大数块] ================`);
                    console.log(`[+] 原始十六进制数据 (Hex Dump):`);

                    // 强制在 Java 层拉出完美的 Hex 视图
                    var hexString = "";
                    var asciiString = "";
                    for (var i = 0; i < input.length; i++) {
                        var b = input[i] & 0xFF;
                        hexString += b.toString(16).padStart(2, '0') + " ";
                        asciiString += (b >= 32 && b <= 126) ? String.fromCharCode(b) : ".";

                        // 每 16 个字节换一行，模拟 hexdump 效果
                        if ((i + 1) % 16 === 0 || i === input.length - 1) {
                            console.log(`    ${hexString.padEnd(48, ' ')} | ${asciiString}`);
                            hexString = "";
                            asciiString = "";
                        }
                    }
                    console.log("========================================================================\n");
                }
                // 💡 针对普通的设备参数（如 Android ID、序列号文本等）
                else {
                    var isPureText = true;
                    var plainText = "";
                    var rawHex = "";

                    for (var j = 0; i < input.length; j++) {
                        var val = input[j] & 0xFF;
                        rawHex += val.toString(16).padStart(2, '0');
                        if (val >= 32 && val <= 126) {
                            plainText += String.fromCharCode(val);
                        } else {
                            isPureText = false;
                            plainText += ".";
                        }
                    }

                    // 如果长度在 10-50 之间，且包含不可读字符，这大概率就是被隐藏的 Android ID 或硬件序列号的原始 Hex 形式
                    if (input.length > 5 && input.length < 100) {
                        console.log(`[📥 拦截到指纹原材料] 长度: ${input.length} | Hex: ${rawHex} | 文本预览: "${plainText}"`);
                    }
                }
            }
            return this.update(input);
        };
    });
}

// 挂载执行
setTimeout(runFingerprintExtractor, 4000);

// frida -Uf com.tencent.mobileqq -l so的入口.js > QQ.txt