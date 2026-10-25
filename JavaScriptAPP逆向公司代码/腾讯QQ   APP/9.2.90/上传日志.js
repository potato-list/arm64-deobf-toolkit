/**
 * 终极网络与隐私监控脚本 (纯二进制包自动保存本地版)
 */

var binCounter = 0; // 用于给导出的二进制包编号

function bytesToHex(byteArray, maxLen) {
    if (!byteArray) return "null";
    var hexStr = '';
    var len = maxLen ? Math.min(byteArray.length, maxLen) : byteArray.length;
    for (var i = 0; i < len; i++) {
        var b = byteArray[i] & 0xFF;
        var h = b.toString(16);
        hexStr += (h.length === 1 ? '0' + h : h) + ' ';
    }
    return hexStr.trim() + (byteArray.length > len ? " ..." : "");
}

// 安全裁剪 Java byte 数组的兼容函数
function safeSlice(javaByteArray, offset, length) {
    var result = [];
    try {
        var end = Math.min(javaByteArray.length, offset + length);
        for (var i = offset; i < end; i++) {
            result.push(javaByteArray[i]);
        }
    } catch(e) {
        console.log("[-] 裁剪数组时出现异常: " + e);
    }
    return result;
}

// 💡 将纯二进制大礼包自动保存到手机本地
function saveBytesToFile(byteArray) {
    try {
        binCounter++;
        // 获取QQ的私有文件目录路径
        var currentContext = Java.use("android.app.ActivityThread").currentApplication().getApplicationContext();
        var filesDir = currentContext.getFilesDir().getAbsolutePath();
        var fileName = filesDir + "/dump_sec_packet_" + binCounter + ".bin";

        // 调用 Java 底层流写入文件
        var FileOutputStream = Java.use("java.io.FileOutputStream");
        var fos = FileOutputStream.$new(fileName);

        // 转换为 Java 能够识别的 byte[] 数组并写入
        var buffer = Java.array('byte', byteArray);
        fos.write(buffer);
        fos.close();

        return "【💾 纯二进制流已自动导出至手机】: " + fileName;
    } catch (e) {
        return "【❌ 导出二进制文件失败】: " + e;
    }
}

// 深度榨取结构化二进制里的可见明文串
function bytesToReadableString(byteArray) {
    if (!byteArray || byteArray.length === 0) return "null";
    try {
        var outString = "";
        var currentChunk = "";

        for (var i = 0; i < byteArray.length; i++) {
            var b = byteArray[i] & 0xFF;

            if ((b >= 32 && b <= 126) || b === 10 || b === 13) {
                currentChunk += String.fromCharCode(b);
            } else {
                if (currentChunk.trim().length >= 4) {
                    outString += "[ " + currentChunk.trim() + " ] ";
                }
                currentChunk = "";
            }
        }
        if (currentChunk.trim().length >= 4) {
            outString += "[ " + currentChunk.trim() + " ]";
        }

        // 💡 关键核心分支：如果整段数据里提取不出任何文本，说明是真正的设备环境大礼包或加密流
        if (outString.trim().length === 0) {
            // 触发自动保存本地
            var saveResult = saveBytesToFile(byteArray);
            return "[纯纯的二进制加密/混淆流] -> " + saveResult;
        }

        return outString.trim();
    } catch (e) {
        return "[解析深度明文异常]: " + e;
    }
}

Java.perform(function () {
    console.log("[*] 正在布下全局监控网 (本地裁剪+二进制自动保存版)...");

    // 1. 绕过崩溃检查
    try {
        var CheckCore = Java.use("com.tencent.mobileqq.unusedcodecheck.CheckCore");
        CheckCore.checkClassLoadedResult.implementation = function () { return; };
    } catch(e){}

    // 2. 监控 Java 层底层 Socket 数据发送
    try {
        var SocketOutputStream = Java.use("java.net.SocketOutputStream");
        SocketOutputStream.write.overload('[B', 'int', 'int').implementation = function (bArr, off, len) {
            console.log("\n[>>> 拦截到网络 Socket 发送数据 <<<]");
            console.log("[+] 发送长度: " + len);

            var sliceData = safeSlice(bArr, off, Math.min(len, 32));
            console.log("[+] 发送数据前缀 (Hex): " + bytesToHex(sliceData));

            return this.write(bArr, off, len);
        };
    } catch (e) {}

    // 3. 监控全局哈希/加密函数
    try {
        var MessageDigest = Java.use("java.security.MessageDigest");

        // 版本 A: update(byte[])
        MessageDigest.update.overload('[B').implementation = function (input) {
            // console.log("\n[哈希计算 update (byte[])] ==================================");
            console.log("[+] 原始输入前缀 (Hex): " + bytesToHex(input, 32)); // 缩短前缀打印防刷屏
            console.log("[➔] 分析结果: " + bytesToReadableString(input));
            this.update(input);
        };

        // 版本 B: update(byte[], int, int)
        MessageDigest.update.overload('[B', 'int', 'int').implementation = function (input, offset, len) {
            // console.log("\n[哈希计算 update (byte[], offset, len)] ======================");

            var sliceData = safeSlice(input, offset, len);
            console.log("[+] 实际参与计算前缀 (Hex): " + bytesToHex(sliceData, 32));
            console.log("[➔] 分析结果: " + bytesToReadableString(sliceData));

            this.update(input, offset, len);
        };

        // 结果输出
        MessageDigest.digest.overload().implementation = function () {
            var res = this.digest();
            console.log("[*] 哈希计算完成 (Result Hex): " + bytesToHex(res));
            return res;
        };
    } catch(e){
        console.log("[-] 接管 MessageDigest 失败: " + e);
    }
});


// frida -Uf com.tencent.mobileqq -l 上传日志.js    > QQ.txt
