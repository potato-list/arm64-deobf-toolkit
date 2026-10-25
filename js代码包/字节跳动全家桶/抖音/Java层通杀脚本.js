const CONFIG = {
    showStack: true, // 是否显示调用栈
    colorsEnabled: true, // 是否启用颜色输出
    logLevel: "INFO", // 日志级别: DEBUG, INFO, WARNING, ERROR, SUCCESS
    hookClasses: {
        'javax.crypto.spec.SecretKeySpec': true, // 支持对称加密算法，如 AES、DES、HMAC 等
        'javax.crypto.spec.DESKeySpec': true, // 专门用于 DES (Data Encryption Standard) 对称加密算法
        'javax.crypto.Mac': true, // 支持消息认证码 (MAC) 算法，如 HMAC-MD5、HMAC-SHA1、HMAC-SHA256 等
        'java.security.MessageDigest': true, // 支持消息摘要算法，如 MD5、SHA-1、SHA-256 等
        'javax.crypto.spec.IvParameterSpec': true, // 支持需要 IV（初始化向量）的加密模式，如 AES/CBC、DES/CBC 等
        'javax.crypto.Cipher': true, // 支持各种加密/解密转换模式，如 AES/CBC/PKCS5Padding、RSA/ECB/PKCS1Padding 等
        'java.security.spec.X509EncodedKeySpec': true, // 支持 X.509 编码的公钥，常用于 RSA、DSA 等非对称加密算法
        'java.security.spec.RSAPublicKeySpec': true, // 专门用于 RSA (Rivest–Shamir–Adleman) 非对称加密算法的公钥规范
        'java.security.KeyPairGenerator': true // 支持生成密钥对的算法，如 RSA、DSA、EC (Elliptic Curve) 等
    }
};

const Colors = {
    Reset: "\x1b[0m",
    Bright: "\x1b[1m",
    Dim: "\x1b[2m",
    Underscore: "\x1b[4m",
    Blink: "\x1b[5m",
    Reverse: "\x1b[7m",
    Hidden: "\x1b[8m",

    FgBlack: "\x1b[30m",
    FgRed: "\x1b[31m",
    FgGreen: "\x1b[32m",
    FgYellow: "\x1b[33m",
    FgBlue: "\x1b[34m",
    FgMagenta: "\x1b[35m",
    FgCyan: "\x1b[36m",
    FgWhite: "\x1b[37m",

    BgBlack: "\x1b[40m",
    BgRed: "\x1b[41m",
    BgGreen: "\x1b[42m",
    BgYellow: "\x1b[43m",
    BgBlue: "\x1b[44m",
    BgMagenta: "\x1b[45m",
    BgCyan: "\x1b[46m",
    BgWhite: "\x1b[47m",
};

function log(type, message) {
    if (!CONFIG.colorsEnabled) {
        console.log(`[${type}] ${message}`);
        return;
    }

    let coloredMessage = "";
    switch (type) {
        case "DEBUG":
            coloredMessage = `${Colors.FgCyan}[DEBUG]${Colors.Reset} ${message}`;
            break;
        case "INFO":
            coloredMessage = `${Colors.FgGreen}[INFO]${Colors.Reset} ${message}`;
            break;
        case "WARNING":
            coloredMessage = `${Colors.FgYellow}[WARNING]${Colors.Reset} ${message}`;
            break;
        case "ERROR":
            coloredMessage = `${Colors.FgRed}[ERROR]${Colors.Reset} ${message}`;
            break;
        case "SUCCESS":
            coloredMessage = `${Colors.FgMagenta}[SUCCESS]${Colors.Reset} ${message}`;
            break;
        default:
            coloredMessage = `[${type}] ${message}`;
    }

    // 控制日志级别
    const levels = ["DEBUG", "INFO", "WARNING", "ERROR", "SUCCESS"];
    if (levels.indexOf(type) >= levels.indexOf(CONFIG.logLevel)) {
        console.log(coloredMessage);
    }
}

class CryptoUtils {
    // Base64编码字符集
    static base64EncodeChars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';

    // Base64解码字符集
    static base64DecodeChars = [
        -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, // 0-9
        -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, // 10-19
        -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, // 20-29
        -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, // 30-39
        -1, -1, 62, -1, -1, -1, 63, 52, 53, 54, // 40-49
        55, 56, 57, 58, 59, 60, 61, -1, -1, -1, // 50-59
        -1, -1, -1, 0, 1, 2, 3, 4, 5, 6,       // 60-69
        7, 8, 9, 10, 11, 12, 13, 14, 15, 16,    // 70-79
        17, 18, 19, 20, 21, 22, 23, 24, 25, -1, // 80-89
        -1, -1, -1, -1, -1, 26, 27, 28, 29, 30, // 90-99
        31, 32, 33, 34, 35, 36, 37, 38, 39, 40, // 100-109
        41, 42, 43, 44, 45, 46, 47, 48, 49, 50, // 110-119
        51, -1, -1, -1, -1, -1 // 120-124
    ];

    /**
     * 将字节数组转换为十六进制字符串
     * @param {Array<number>} arr - 字节数组
     * @returns {string} 十六进制字符串，带颜色
     */
    static bytesToHex(arr) {
        const hex = Array.from(arr, byte => ('0' + (byte & 0xFF).toString(16)).slice(-2)).join('');
        return CONFIG.colorsEnabled ? (Colors.FgBlue + hex + Colors.Reset) : hex;
    }

    /**
     * 将字节数组转换为字符串
     * @param {Array<number>} arr - 字节数组
     * @returns {string} 输出字符串，带颜色
     */
    static bytesToString(arr) {
        const str = String.fromCharCode.apply(null, new Uint8Array(arr));
        return CONFIG.colorsEnabled ? (Colors.FgGreen + str + Colors.Reset) : str;
    }

    /**
     * 将字节数组转换为Base64编码
     * @param {Array<number>} e - 字节数组
     * @returns {string} Base64编码字符串，带颜色
     */
    static bytesToBase64(e) {
        let r, a, c, h, o, t;
        let cLen = e.length;
        let aIndex = 0;
        let result = '';
        while (aIndex < cLen) {
            h = 255 & e[aIndex++];
            if (aIndex === cLen) {
                result += this.base64EncodeChars.charAt(h >> 2);
                result += this.base64EncodeChars.charAt((3 & h) << 4);
                result += '==';
                break;
            }
            o = e[aIndex++];
            if (aIndex === cLen) {
                result += this.base64EncodeChars.charAt(h >> 2);
                result += this.base64EncodeChars.charAt(((3 & h) << 4) | ((240 & o) >> 4));
                result += this.base64EncodeChars.charAt((15 & o) << 2);
                result += '=';
                break;
            }
            t = e[aIndex++];
            result += this.base64EncodeChars.charAt(h >> 2);
            result += this.base64EncodeChars.charAt(((3 & h) << 4) | ((240 & o) >> 4));
            result += this.base64EncodeChars.charAt(((15 & o) << 2) | ((192 & t) >> 6));
            result += this.base64EncodeChars.charAt(63 & t);
        }
        return CONFIG.colorsEnabled ? (Colors.FgMagenta + result + Colors.Reset) : result;
    }

    /**
     * 将字节数组转换为十六进制字符串
     * @param {Array<number>} arr - 字节数组
     * @returns {string} 十六进制字符串，带颜色
     */
    static bytesToHex(arr) {
        let str = '';
        for (let i = 0; i < arr.length; i++) {
            let j = arr[i];
            if (j < 0) {
                j = j + 256;
            }
            if (j < 16) {
                str += "0";
            }
            str += j.toString(16);
        }
        return CONFIG.colorsEnabled ? (Colors.FgBlue + str + Colors.Reset) : str;
    }

    /**
     * 将字符串转换为字节数组
     * @param {string} str - 输入字符串
     * @returns {Array<number>} 字节数组
     */
    static stringToBytes(str) {
        let re = [];
        for (let i = 0; i < str.length; i++) {
            let ch = str.charCodeAt(i);
            let st = [];
            do {
                st.push(ch & 0xFF);
                ch = ch >> 8;
            } while (ch);
            re = re.concat(st.reverse());
        }
        return re;
    }

    /**
     * 将十六进制字符串转换为字节数组
     * @param {string} str - 十六进制字符串
     * @returns {Array<number>} 字节数组
     */
    static hexToBytes(str) {
        let pos = 0;
        let len = str.length;
        if (len % 2 !== 0) {
            return null;
        }
        len /= 2;
        let hexA = [];
        for (let i = 0; i < len; i++) {
            let s = str.substr(pos, 2);
            let v = parseInt(s, 16);
            hexA.push(v);
            pos += 2;
        }
        return hexA;
    }
    /**
     * 将Base64编码转换为字节数组
     * @param {string} e - Base64编码字符串
     * @returns {Array<number>} 字节数组
     */
    static base64ToBytes(e) {
        let r, a, c, h, o, t, d;
        let tLen = e.length;
        let oIndex = 0;
        let dArr = [];
        while (oIndex < tLen) {
            do {
                r = this.base64DecodeChars[255 & e.charCodeAt(oIndex++)];
            } while (oIndex < tLen && r == -1);
            if (r == -1) break;

            do {
                a = this.base64DecodeChars[255 & e.charCodeAt(oIndex++)];
            } while (oIndex < tLen && a == -1);
            if (a == -1) break;

            dArr.push((r << 2) | ((48 & a) >> 4));

            do {
                c = 255 & e.charCodeAt(oIndex++);
                if (c == 61) return dArr;
                c = this.base64DecodeChars[c];
            } while (oIndex < tLen && c == -1);
            if (c == -1) break;

            dArr.push(((15 & a) << 4) | ((60 & c) >> 2));

            do {
                h = 255 & e.charCodeAt(oIndex++);
                if (h == 61) return dArr;
                h = this.base64DecodeChars[h];
            } while (oIndex < tLen && h == -1);
            if (h == -1) break;

            dArr.push(((3 & c) << 6) | h);
        }
        return dArr;
    }

    /**
     * 将字节数组转换为字符串
     * @param {Array<number>} arr - 字节数组
     * @returns {string} 输出字符串，带颜色
     */
    static bytesToString(arr) {
        let str = '';
        let uintArr = new Uint8Array(arr);
        for (let i = 0; i < uintArr.length; i++) {
            str += String.fromCharCode(uintArr[i]);
        }
        return CONFIG.colorsEnabled ? (Colors.FgGreen + str + Colors.Reset) : str;
    }

    /**
     * 将Base64编码转换为字符串
     * @param {string} e - Base64编码字符串
     * @returns {string} 解码后的字符串
     */
    static base64ToString(e) {
        let r, a, c, h, o, t, d;
        let tLen = e.length;
        let oIndex = 0;
        let dStr = '';
        while (oIndex < tLen) {
            do {
                r = this.base64DecodeChars[255 & e.charCodeAt(oIndex++)];
            } while (oIndex < tLen && r == -1);
            if (r == -1) break;

            do {
                a = this.base64DecodeChars[255 & e.charCodeAt(oIndex++)];
            } while (oIndex < tLen && a == -1);
            if (a == -1) break;

            dStr += String.fromCharCode((r << 2) | ((48 & a) >> 4));

            do {
                c = 255 & e.charCodeAt(oIndex++);
                if (c == 61) return dStr;
                c = this.base64DecodeChars[c];
            } while (oIndex < tLen && c == -1);
            if (c == -1) break;

            dStr += String.fromCharCode(((15 & a) << 4) | ((60 & c) >> 2));

            do {
                h = 255 & e.charCodeAt(oIndex++);
                if (h == 61) return dStr;
                h = this.base64DecodeChars[h];
            } while (oIndex < tLen && h == -1);
            if (h == -1) break;

            dStr += String.fromCharCode(((3 & c) << 6) | h);
        }
        return dStr;
    }

    /**
     * 将十六进制字符串转换为Base64编码
     * @param {string} str - 十六进制字符串
     * @returns {string} Base64编码字符串，带颜色
     */
    static hexToBase64(str) {
        let bytes = this.hexToBytes(str.replace(/\r|\n/g, "").replace(/([\da-fA-F]{2}) ?/g, "0x$1 ").replace(/ +$/, "").split(" "));
        let binaryStr = String.fromCharCode.apply(null, bytes);
        return this.stringToBase64(binaryStr);
    }

    /**
     * 将Base64编码转换为十六进制字符串
     * @param {string} str - Base64编码字符串
     * @returns {string} 十六进制字符串，带颜色
     */
    static base64ToHex(str) {
        let bin = this.base64ToString(str.replace(/[ \r\n]+$/, ""));
        let hex = [];
        for (let i = 0; i < bin.length; ++i) {
            let tmp = bin.charCodeAt(i).toString(16);
            if (tmp.length === 1) tmp = "0" + tmp;
            hex.push(tmp);
        }
        return CONFIG.colorsEnabled ? (Colors.FgBlue + hex.join("") + Colors.Reset) : hex.join("");
    }
}

function showStacks() {
    if (!CONFIG.showStack) return;

    var Exception = Java.use("java.lang.Exception");
    var ins = Exception.$new("Exception");
    var straces = ins.getStackTrace();

    if (straces === undefined || straces === null) {
        return;
    }

    const stackStart = CONFIG.colorsEnabled ? `${Colors.FgCyan}${Colors.Bright}============================= Stack Start =======================${Colors.Reset}` : "============================= Stack Start =======================";
    const stackEnd = CONFIG.colorsEnabled ? `${Colors.FgCyan}${Colors.Bright}============================= Stack End =========================${Colors.Reset}\n` : "============================= Stack End =========================\n";

    console.log(stackStart);
    console.log("");

    for (var i = 0; i < straces.length; i++) {
        let str = CONFIG.colorsEnabled ? `   ${Colors.FgYellow}${straces[i].toString()}${Colors.Reset}` : `   ${straces[i].toString()}`;
        console.log(str);
    }

    console.log("");
    console.log(stackEnd);
    Exception.$dispose();
}

Java.perform(function () {
    // 显示调用栈的函数
    function showStacks() {
        var Exception = Java.use("java.lang.Exception");
        var ins = Exception.$new("Exception");
        var straces = ins.getStackTrace();

        if (straces === undefined || straces === null) {
            return;
        }

        console.log(Colors.FgCyan + Colors.Bright + "============================= Stack Start =======================" + Colors.Reset);
        console.log("");

        for (var i = 0; i < straces.length; i++) {
            var str = "   " + Colors.FgYellow + straces[i].toString() + Colors.Reset;
            console.log(str);
        }

        console.log("");
        console.log(Colors.FgCyan + Colors.Bright + "============================= Stack End =========================" + Colors.Reset + "\n");
        Exception.$dispose();
    }

    // 常量定义
    const N_ENCRYPT_MODE = 1;
    const N_DECRYPT_MODE = 2;

    // Hook `javax.crypto.spec.SecretKeySpec`
    try {
        var SecretKeySpec = Java.use('javax.crypto.spec.SecretKeySpec');
        SecretKeySpec.$init.overload('[B', 'java.lang.String').implementation = function (key, algorithm) {
            showStacks();
            var result = this.$init(key, algorithm);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log(
                Colors.FgYellow + "算法名：" + Colors.FgGreen + algorithm + Colors.Reset +
                " | str密钥: " + CryptoUtils.bytesToString(key)
            );
            console.log(
                "算法名：" + Colors.FgGreen + algorithm + Colors.Reset +
                " | Hex密钥: " + CryptoUtils.bytesToHex(key)
            );
            return result;
        };
    } catch (e) {
        logError("Error hooking SecretKeySpec: " + e);
    }

    // Hook `javax.crypto.spec.DESKeySpec`
    try {
        var DESKeySpec = Java.use('javax.crypto.spec.DESKeySpec');

        // Hook `DESKeySpec(byte[] key)`
        DESKeySpec.$init.overload('[B').implementation = function (key) {
            showStacks();
            var result = this.$init(key);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            var desKey = this.getKey();
            console.log("des密钥 | str: " + CryptoUtils.bytesToString(desKey));
            console.log("des密钥 | hex: " + CryptoUtils.bytesToHex(desKey));
            return result;
        };

        // Hook `DESKeySpec(byte[] key, int offset)`
        DESKeySpec.$init.overload('[B', 'int').implementation = function (key, offset) {
            showStacks();
            var result = this.$init(key, offset);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            var desKey = this.getKey();
            console.log("des密钥 | str: " + CryptoUtils.bytesToString(desKey));
            console.log("des密钥 | hex: " + CryptoUtils.bytesToHex(desKey));
            return result;
        };
    } catch (e) {
        logError("Error hooking DESKeySpec: " + e);
    }

    // Hook `javax.crypto.Mac`
    try {
        var Mac = Java.use('javax.crypto.Mac');

        // Hook `getInstance(String algorithm)`
        Mac.getInstance.overload('java.lang.String').implementation = function (algorithm) {
            showStacks();
            var result = this.getInstance(algorithm);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("算法名：" + Colors.FgGreen + algorithm + Colors.Reset);
            return result;
        };

        // Hook `update(byte[] input)`
        Mac.update.overload('[B').implementation = function (input) {
            this.update(input);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("update: " + CryptoUtils.bytesToString(input));
            return;
        };

        // Hook `update(byte[] input, int offset, int len)`
        Mac.update.overload('[B', 'int', 'int').implementation = function (input, offset, len) {
            this.update(input, offset, len);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("update: " + CryptoUtils.bytesToString(input) + " | offset: " + offset + " | len: " + len);
            return;
        };

        // Hook `doFinal()`
        Mac.doFinal.overload().implementation = function () {
            var result = this.doFinal();
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("doFinal结果 | str: " + CryptoUtils.bytesToString(result));
            console.log("doFinal结果 | hex: " + CryptoUtils.bytesToHex(result));
            console.log("doFinal结果 | base64: " + CryptoUtils.bytesToBase64(result));
            return result;
        };

        // Hook `doFinal(byte[] input)`
        Mac.doFinal.overload('[B').implementation = function (input) {
            var result = this.doFinal(input);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("doFinal参数 | str: " + CryptoUtils.bytesToString(input));
            console.log("doFinal参数 | hex: " + CryptoUtils.bytesToHex(input));
            console.log("doFinal结果 | str: " + CryptoUtils.bytesToString(result));
            console.log("doFinal结果 | hex: " + CryptoUtils.bytesToHex(result));
            console.log("doFinal结果 | base64: " + CryptoUtils.bytesToBase64(result));
            return result;
        };
    } catch (e) {
        logError("Error hooking Mac: " + e);
    }

    // Hook `java.security.MessageDigest`
    try {
        var MessageDigest = Java.use('java.security.MessageDigest');

        // Hook `getInstance(String algorithm, String provider)`
        MessageDigest.getInstance.overload('java.lang.String', 'java.lang.String').implementation = function (algorithm, provider) {
            showStacks();
            var result = this.getInstance(algorithm, provider);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("算法名：" + Colors.FgGreen + algorithm + Colors.Reset + " | 提供者：" + Colors.FgGreen + provider + Colors.Reset);
            return result;
        };

        // Hook `getInstance(String algorithm)`
        MessageDigest.getInstance.overload('java.lang.String').implementation = function (algorithm) {
            showStacks();
            var result = this.getInstance(algorithm);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("算法名：" + Colors.FgGreen + algorithm + Colors.Reset);
            return result;
        };

        // Hook `update(byte[] input)`
        MessageDigest.update.overload('[B').implementation = function (input) {
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("update: " + CryptoUtils.bytesToString(input));
            return this.update(input);
        };

        // Hook `update(byte[] input, int offset, int len)`
        MessageDigest.update.overload('[B', 'int', 'int').implementation = function (input, offset, len) {
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("update: " + CryptoUtils.bytesToString(input) + " | offset: " + offset + " | len: " + len);
            return this.update(input, offset, len);
        };

        // Hook `digest()`
        MessageDigest.digest.overload().implementation = function () {
            var result = this.digest();
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("digest结果 | hex: " + CryptoUtils.bytesToHex(result));
            console.log("digest结果 | base64: " + CryptoUtils.bytesToBase64(result));
            return result;
        };

        // Hook `digest(byte[] input)`
        MessageDigest.digest.overload('[B').implementation = function (input) {
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("digest参数 | str: " + CryptoUtils.bytesToString(input));
            console.log("digest参数 | hex: " + CryptoUtils.bytesToHex(input));
            var result = this.digest(input);
            console.log("digest结果 | hex: " + CryptoUtils.bytesToHex(result));
            console.log("digest结果 | base64: " + CryptoUtils.bytesToBase64(result));
            return result;
        };
    } catch (e) {
        logError("Error hooking MessageDigest: " + e);
    }

    // Hook `javax.crypto.spec.IvParameterSpec`
    try {
        var IvParameterSpec = Java.use('javax.crypto.spec.IvParameterSpec');

        // Hook `IvParameterSpec(byte[] iv)`
        IvParameterSpec.$init.overload('[B').implementation = function (iv) {
            showStacks();
            var result = this.$init(iv);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("IV向量 | str: " + CryptoUtils.bytesToString(iv));
            console.log("IV向量 | hex: " + CryptoUtils.bytesToHex(iv));
            return result;
        };
    } catch (e) {
        logError("Error hooking IvParameterSpec: " + e);
    }

    // Hook `javax.crypto.Cipher`
    try {
        var Cipher = Java.use('javax.crypto.Cipher');

        // Hook `getInstance(String transformation)`
        Cipher.getInstance.overload('java.lang.String').implementation = function (transformation) {
            showStacks();
            var result = this.getInstance(transformation);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("模式填充: " + Colors.FgGreen + transformation + Colors.Reset);
            return result;
        };

        // Hook `init(int opmode, Key key)`
        Cipher.init.overload('int', 'java.security.Key').implementation = function (opmode, key) {
            showStacks();
            var result = this.init(opmode, key);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            if (opmode === N_ENCRYPT_MODE) {
                console.log("init | 加密模式");
            } else if (opmode === N_DECRYPT_MODE) {
                console.log("init | 解密模式");
            }
            var keyBytes = key.getEncoded();
            console.log("init key | str密钥: " + CryptoUtils.bytesToString(keyBytes));
            console.log("init key | Hex密钥: " + CryptoUtils.bytesToHex(keyBytes));
            return result;
        };

        // Hook `init(int opmode, Certificate certificate)`
        Cipher.init.overload('int', 'java.security.cert.Certificate').implementation = function (opmode, certificate) {
            showStacks();
            var result = this.init(opmode, certificate);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            if (opmode === N_ENCRYPT_MODE) {
                console.log("init | 加密模式");
            } else if (opmode === N_DECRYPT_MODE) {
                console.log("init | 解密模式");
            }
            return result;
        };

        // Hook `init(int opmode, Key key, AlgorithmParameterSpec params)`
        Cipher.init.overload('int', 'java.security.Key', 'java.security.spec.AlgorithmParameterSpec').implementation = function (opmode, key, params) {
            showStacks();
            var result = this.init(opmode, key, params);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            if (opmode === N_ENCRYPT_MODE) {
                console.log("init | 加密模式");
            } else if (opmode === N_DECRYPT_MODE) {
                console.log("init | 解密模式");
            }
            var keyBytes = key.getEncoded();
            console.log("init key | str密钥: " + CryptoUtils.bytesToString(keyBytes));
            console.log("init key | Hex密钥: " + CryptoUtils.bytesToHex(keyBytes));
            return result;
        };

        // Hook `init(int opmode, Key key, SecureRandom random)`
        Cipher.init.overload('int', 'java.security.Key', 'java.security.SecureRandom').implementation = function (opmode, key, random) {
            showStacks();
            var result = this.init(opmode, key, random);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            if (opmode === N_ENCRYPT_MODE) {
                console.log("init | 加密模式");
            } else if (opmode === N_DECRYPT_MODE) {
                console.log("init | 解密模式");
            }
            var keyBytes = key.getEncoded();
            console.log("init key | str密钥: " + CryptoUtils.bytesToString(keyBytes));
            console.log("init key | Hex密钥: " + CryptoUtils.bytesToHex(keyBytes));
            return result;
        };

        // Hook `init(int opmode, Key key, AlgorithmParameters params)`
        Cipher.init.overload('int', 'java.security.Key', 'java.security.AlgorithmParameters').implementation = function (opmode, key, params) {
            showStacks();
            var result = this.init(opmode, key, params);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            if (opmode === N_ENCRYPT_MODE) {
                console.log("init | 加密模式");
            } else if (opmode === N_DECRYPT_MODE) {
                console.log("init | 解密模式");
            }
            var keyBytes = key.getEncoded();
            console.log("init key | str密钥: " + CryptoUtils.bytesToString(keyBytes));
            console.log("init key | Hex密钥: " + CryptoUtils.bytesToHex(keyBytes));
            return result;
        };

        // Hook `init(int opmode, Key key, AlgorithmParameters params, SecureRandom random)`
        Cipher.init.overload('int', 'java.security.Key', 'java.security.AlgorithmParameters', 'java.security.SecureRandom').implementation = function (opmode, key, params, random) {
            showStacks();
            var result = this.init(opmode, key, params, random);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            if (opmode === N_ENCRYPT_MODE) {
                console.log("init | 加密模式");
            } else if (opmode === N_DECRYPT_MODE) {
                console.log("init | 解密模式");
            }
            var keyBytes = key.getEncoded();
            console.log("init key | str密钥: " + CryptoUtils.bytesToString(keyBytes));
            console.log("init key | Hex密钥: " + CryptoUtils.bytesToHex(keyBytes));
            return result;
        };

        // Hook `init(int opmode, Key key, Spec spec, SecureRandom random)`
        Cipher.init.overload('int', 'java.security.Key', 'java.security.spec.AlgorithmParameterSpec', 'java.security.SecureRandom').implementation = function (opmode, key, spec, random) {
            showStacks();
            var result = this.init(opmode, key, spec, random);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            if (opmode === N_ENCRYPT_MODE) {
                console.log("init | 加密模式");
            } else if (opmode === N_DECRYPT_MODE) {
                console.log("init | 解密模式");
            }
            var keyBytes = key.getEncoded();
            console.log("init key | str密钥: " + CryptoUtils.bytesToString(keyBytes));
            console.log("init key | Hex密钥: " + CryptoUtils.bytesToHex(keyBytes));
            return result;
        };

        // Hook `update(byte[] input)`
        Cipher.update.overload('[B').implementation = function (input) {
            var result = this.update(input);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("update: " + CryptoUtils.bytesToString(input));
            return result;
        };

        // Hook `update(byte[] input, int inputOffset, int inputLen)`
        Cipher.update.overload('[B', 'int', 'int').implementation = function (input, inputOffset, inputLen) {
            var result = this.update(input, inputOffset, inputLen);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("update: " + CryptoUtils.bytesToString(input) + " | inputOffset: " + inputOffset + " | inputLen: " + inputLen);
            return result;
        };

        Cipher.doFinal.overload().implementation = function () {
            var result = this.doFinal();
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("doFinal结果 | str: " + CryptoUtils.bytesToString(result));
            console.log("doFinal结果 | hex: " + CryptoUtils.bytesToHex(result));
            console.log("doFinal结果 | base64: " + CryptoUtils.bytesToBase64(result));
            return result;
        };

        // Hook `doFinal(byte[] input)`
        Cipher.doFinal.overload('[B').implementation = function (input) {
            var result = this.doFinal(input);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("doFinal参数 | str: " + CryptoUtils.bytesToString(input));
            console.log("doFinal参数 | hex: " + CryptoUtils.bytesToHex(input));
            console.log("doFinal结果 | str: " + CryptoUtils.bytesToString(result));
            console.log("doFinal结果 | hex: " + CryptoUtils.bytesToHex(result));
            console.log("doFinal结果 | base64: " + CryptoUtils.bytesToBase64(result));
            return result;
        };
    } catch (e) {
        logError("Error hooking Cipher: " + e);
    }

    // Hook `java.security.spec.X509EncodedKeySpec`
    try {
        var X509EncodedKeySpec = Java.use('java.security.spec.X509EncodedKeySpec');

        // Hook `X509EncodedKeySpec(byte[] key)`
        X509EncodedKeySpec.$init.overload('[B').implementation = function (key) {
            showStacks();
            var result = this.$init(key);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("RSA密钥 | base64: " + CryptoUtils.bytesToBase64(key));
            return result;
        };
    } catch (e) {
        logError("Error hooking X509EncodedKeySpec: " + e);
    }

    // Hook `java.security.spec.RSAPublicKeySpec`
    try {
        var RSAPublicKeySpec = Java.use('java.security.spec.RSAPublicKeySpec');

        // Hook `RSAPublicKeySpec(BigInteger modulus, BigInteger publicExponent)`
        RSAPublicKeySpec.$init.overload('java.math.BigInteger', 'java.math.BigInteger').implementation = function (modulus, publicExponent) {
            showStacks();
            var result = this.$init(modulus, publicExponent);
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);
            console.log("RSA密钥N: " + Colors.FgGreen + modulus.toString(16) + Colors.Reset);
            console.log("RSA密钥E: " + Colors.FgGreen + publicExponent.toString(16) + Colors.Reset);
            return result;
        };
    } catch (e) {
        logError("Error hooking RSAPublicKeySpec: " + e);
    }

    // Hook `java.security.KeyPairGenerator`
    try {
        var KeyPairGenerator = Java.use('java.security.KeyPairGenerator');

        // Hook `generateKeyPair()`
        KeyPairGenerator.generateKeyPair.implementation = function () {
            showStacks();
            var result = this.generateKeyPair();
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);

            var privateKey = result.getPrivate().getEncoded();
            var publicKey = result.getPublic().getEncoded();

            console.log("公钥 | hex: " + CryptoUtils.bytesToHex(publicKey));
            console.log("私钥 | hex: " + CryptoUtils.bytesToHex(privateKey));

            return result;
        };

        // Hook `genKeyPair()`
        KeyPairGenerator.genKeyPair.implementation = function () {
            showStacks();
            var result = this.genKeyPair();
            console.log(Colors.FgCyan + Colors.Bright + "======================================" + Colors.Reset);

            var privateKey = result.getPrivate().getEncoded();
            var publicKey = result.getPublic().getEncoded();

            console.log("公钥 | hex: " + CryptoUtils.bytesToHex(publicKey));
            console.log("私钥 | hex: " + CryptoUtils.bytesToHex(privateKey));

            return result;
        };
    } catch (e) {
        logError("Error hooking KeyPairGenerator: " + e);
    }
});


// frida -U -f com.xingin.xhs -l Java层通杀脚本.js









































