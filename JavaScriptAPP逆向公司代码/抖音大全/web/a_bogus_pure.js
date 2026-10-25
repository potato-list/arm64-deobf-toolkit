/**
 * Dual Bogus Signature Pure JavaScript Implementation
 * Supports both:
 * 1. Short Signature: X-Bogus (16 chars, extracted from bdms-sdk.1140eeff.js)
 * 2. Long Signature: a_bogus (160-180 chars, extracted from webmssdk / a_bogus164.js)
 */

const BASE64_TABLES = {
    "s0": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=",
    "s1": "Dkdpgh4ZKsQB80/Mfvw36XI1R25+WUAlEi7NLboqYTOPuzmFjJnryx9HVGcaStCe=",
    "s2": "Dkdpgh4ZKsQB80/Mfvw36XI1R25-WUAlEi7NLboqYTOPuzmFjJnryx9HVGcaStCe=",
    "s3": "ckdp1h4ZKsUB80/Mfvw36XIgR25+WQAlEi7NLboqYTOPuzmFjJnryx9HVGDaStCe",
    "s4": "Dkdpgh2ZmsQB80/MfvV36XI1R45-WUAlEixNLwoqYTOPuzKFjJnry79HbGcaStCe"
};

function le(e, r) {
    return (e << (r %= 32) | e >>> 32 - r) >>> 0;
}

function de(e) {
    return 0 <= e && e < 16 ? 2043430169 : 16 <= e && e < 64 ? 2055708042 : 0;
}

function pe(e, r, t, n) {
    return 0 <= e && e < 16 ? (r ^ t ^ n) >>> 0 : 16 <= e && e < 64 ? (r & t | r & n | t & n) >>> 0 : 0;
}

function he(e, r, t, n) {
    return 0 <= e && e < 16 ? (r ^ t ^ n) >>> 0 : 16 <= e && e < 64 ? (r & t | ~r & n) >>> 0 : 0;
}

class SM3 {
    constructor() {
        this.reg = [];
        this.chunk = [];
        this.size = 0;
        this.reset();
    }

    reset() {
        this.reg[0] = 1937774191;
        this.reg[1] = 1226093241;
        this.reg[2] = 388252375;
        this.reg[3] = 3666478592;
        this.reg[4] = 2842636476;
        this.reg[5] = 372324522;
        this.reg[6] = 3817729613;
        this.reg[7] = 2969243214;
        this.chunk = [];
        this.size = 0;
    }

    write(e) {
        let a = typeof e === "string" ? (function(s) {
            let n = encodeURIComponent(s).replace(/%([0-9A-F]{2})/g, (match, r) => String.fromCharCode("0x" + r));
            let arr = new Array(n.length);
            for (let i = 0; i < n.length; i++) arr[i] = n.charCodeAt(i);
            return arr;
        })(e) : e;

        this.size += a.length;
        let f = 64 - this.chunk.length;
        if (a.length < f) {
            this.chunk = this.chunk.concat(a);
        } else {
            for (this.chunk = this.chunk.concat(a.slice(0, f)); this.chunk.length >= 64;) {
                this._compress(this.chunk);
                f < a.length ? this.chunk = a.slice(f, Math.min(f + 64, a.length)) : this.chunk = [];
                f += 64;
            }
        }
    }

    sum(e) {
        if (e) {
            this.reset();
            this.write(e);
        }
        this._fill();
        for (let f = 0; f < this.chunk.length; f += 64) {
            this._compress(this.chunk.slice(f, f + 64));
        }
        let i = new Array(32);
        for (let f = 0; f < 8; f++) {
            let c = this.reg[f];
            i[4 * f + 3] = (255 & c) >>> 0;
            c >>>= 8;
            i[4 * f + 2] = (255 & c) >>> 0;
            c >>>= 8;
            i[4 * f + 1] = (255 & c) >>> 0;
            c >>>= 8;
            i[4 * f] = (255 & c) >>> 0;
        }
        this.reset();
        return i;
    }

    _compress(t) {
        if (t.length >= 64) {
            let f = (function(e) {
                let r = new Array(132);
                for (let t = 0; t < 16; t++) {
                    r[t] = e[4 * t] << 24 | e[4 * t + 1] << 16 | e[4 * t + 2] << 8 | e[4 * t + 3];
                    r[t] >>>= 0;
                }
                for (let n = 16; n < 68; n++) {
                    let a = r[n - 16] ^ r[n - 9] ^ le(r[n - 3], 15);
                    a = a ^ le(a, 15) ^ le(a, 23);
                    r[n] = (a ^ le(r[n - 13], 7) ^ r[n - 6]) >>> 0;
                }
                for (let n = 0; n < 64; n++) {
                    r[n + 68] = (r[n] ^ r[n + 4]) >>> 0;
                }
                return r;
            })(t);

            let i = this.reg.slice(0);
            for (let c = 0; c < 64; c++) {
                let o = le(i[0], 12) + i[4] + le(de(c), c);
                let s = ((o = (4294967295 & o) >>> 0) >>> 7 ^ le(i[0], 12)) >>> 0;
                let u = pe(c, i[0], i[1], i[2]);
                u = (4294967295 & (u + i[3] + s + f[c + 68])) >>> 0;
                let b = he(c, i[4], i[5], i[6]);
                b = (4294967295 & (b + i[7] + o + f[c])) >>> 0;

                i[3] = i[2];
                i[2] = le(i[1], 9);
                i[1] = i[0];
                i[0] = u;
                i[7] = i[6];
                i[6] = le(i[5], 19);
                i[5] = i[4];
                i[4] = (b ^ le(b, 9) ^ le(b, 17)) >>> 0;
            }
            for (let l = 0; l < 8; l++) {
                this.reg[l] = (this.reg[l] ^ i[l]) >>> 0;
            }
        }
    }

    _fill() {
        let a = 8 * this.size;
        let f = this.chunk.push(128) % 64;
        if (64 - f < 8) f -= 64;
        for (; f < 56; f++) this.chunk.push(0);
        for (let i = 0; i < 4; i++) {
            let c = Math.floor(a / 4294967296);
            this.chunk.push(c >>> 8 * (3 - i) & 255);
        }
        for (let i = 0; i < 4; i++) {
            this.chunk.push(a >>> 8 * (3 - i) & 255);
        }
    }
}

function rc4_encrypt(plaintext, key) {
    let s = [];
    for (let i = 0; i < 256; i++) s[i] = i;
    let j = 0;
    for (let i = 0; i < 256; i++) {
        j = (j + s[i] + key.charCodeAt(i % key.length)) % 256;
        let temp = s[i];
        s[i] = s[j];
        s[j] = temp;
    }

    let i = 0;
    j = 0;
    let cipher = [];
    for (let k = 0; k < plaintext.length; k++) {
        i = (i + 1) % 256;
        j = (j + s[i]) % 256;
        let temp = s[i];
        s[i] = s[j];
        s[j] = temp;
        let t = (s[i] + s[j]) % 256;
        cipher.push(String.fromCharCode(s[t] ^ plaintext.charCodeAt(k)));
    }
    return cipher.join('');
}

function customBase64Encode(long_str, tableKey = "s2") {
    let constant = {
        "0": 16515072,
        "1": 258048,
        "2": 4032,
        "str": BASE64_TABLES[tableKey]
    };

    let result = "";
    let lound = 0;
    let long_int = get_long_int(lound, long_str);
    for (let i = 0; i < (long_str.length / 3) * 4; i++) {
        if (Math.floor(i / 4) !== lound) {
            lound += 1;
            long_int = get_long_int(lound, long_str);
        }
        let key = i % 4;
        let temp_int = 0;
        switch (key) {
            case 0:
                temp_int = (long_int & constant["0"]) >> 18;
                result += constant["str"].charAt(temp_int);
                break;
            case 1:
                temp_int = (long_int & constant["1"]) >> 12;
                result += constant["str"].charAt(temp_int);
                break;
            case 2:
                temp_int = (long_int & constant["2"]) >> 6;
                result += constant["str"].charAt(temp_int);
                break;
            case 3:
                temp_int = long_int & 63;
                result += constant["str"].charAt(temp_int);
                break;
        }
    }
    return result;
}

function get_long_int(round, long_str) {
    round = round * 3;
    return (long_str.charCodeAt(round) << 16) | (long_str.charCodeAt(round + 1) << 8) | (long_str.charCodeAt(round + 2));
}

function gener_random(randomVal, option) {
    return [
        (randomVal & 255 & 170) | option[0] & 85,
        (randomVal & 255 & 85) | option[0] & 170,
        (randomVal >> 8 & 255 & 170) | option[1] & 85,
        (randomVal >> 8 & 255 & 85) | option[1] & 170
    ];
}

class DualBogusSigner {
    constructor(envcode = 0x0401, ubcode = 0) {
        this.bogusIndex = 0;
        this.envcode = envcode;
        this.ubcode = ubcode;
    }

    sign_x_bogus(query, body = "", modeI = 0) {
        if (!body) body = "00000000000000000000000000000000";

        let sm3 = new SM3();
        let qH2 = sm3.sum(sm3.sum(query));
        let bH2 = sm3.sum(sm3.sum(body));

        this.bogusIndex++;
        let lIdx = 63 & this.bogusIndex;

        let payload = new Uint8Array(9);
        payload[0] = (modeI << 6) | lIdx;
        payload[1] = (this.envcode >> 8) & 255;
        payload[2] = 255 & this.envcode;
        payload[3] = 255 & this.ubcode;
        payload[4] = qH2[14];
        payload[5] = qH2[15];
        payload[6] = bH2[14];
        payload[7] = bH2[15];
        payload[8] = 255 & Math.floor(255 * Math.random());

        let checksum = 0;
        for (let b of payload) checksum ^= b;
        
        let fullPayload = new Uint8Array(10);
        fullPayload.set(payload, 0);
        fullPayload[9] = checksum;

        let randKey = 255 & Math.floor(255 * Math.random());
        let payloadStr = String.fromCharCode.apply(null, fullPayload);
        let sBox = new Array(256);
        for (let i = 0; i < 256; i++) sBox[i] = i;
        let j = 0;
        for (let i = 0; i < 256; i++) {
            j = (j + sBox[i] + randKey) % 256;
            let temp = sBox[i]; sBox[i] = sBox[j]; sBox[j] = temp;
        }
        let ci = 0, cj = 0, cipher = [];
        for (let k = 0; k < payloadStr.length; k++) {
            ci = (ci + 1) % 256; cj = (cj + sBox[ci]) % 256;
            let temp = sBox[ci]; sBox[ci] = sBox[cj]; sBox[cj] = temp;
            cipher.push(String.fromCharCode(sBox[(sBox[ci] + sBox[cj]) % 256] ^ payloadStr.charCodeAt(k)));
        }

        let modeS = 0;
        let finalStr = String.fromCharCode(modeS) + String.fromCharCode(randKey) + cipher.join("");
        return customBase64Encode(finalStr, "s2");
    }

    sign_a_bogus(query, userAgent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)") {
        let window_env_str = "1536|747|1536|834|0|30|0|0|1536|834|1536|864|1525|747|24|24|Win32";
        let rand_str_list = [];
        rand_str_list = rand_str_list.concat(gener_random(Math.random() * 10000, [3, 45]));
        rand_str_list = rand_str_list.concat(gener_random(Math.random() * 10000, [1, 0]));
        rand_str_list = rand_str_list.concat(gener_random(Math.random() * 10000, [1, 5]));
        let randPrefix = String.fromCharCode.apply(null, rand_str_list);

        let sm3 = new SM3();
        let startTime = Date.now();
        let url_params_list = sm3.sum(sm3.sum(query + "cus"));
        let cus = sm3.sum(sm3.sum("cus"));
        let ua = sm3.sum(customBase64Encode(rc4_encrypt(userAgent, String.fromCharCode(0, 1, 14)), "s3"));
        let endTime = Date.now();

        let b = {
            8: 3, 10: endTime, 15: { "aid": 6383, "pageId": 6241 }, 16: startTime, 18: 44
        };

        b[20] = (b[16] >> 24) & 255; b[21] = (b[16] >> 16) & 255; b[22] = (b[16] >> 8) & 255; b[23] = b[16] & 255;
        b[24] = (b[16] / 256 / 256 / 256 / 256) >> 0; b[25] = (b[16] / 256 / 256 / 256 / 256 / 256) >> 0;

        let Arguments = [0, 1, 14];
        b[26] = (Arguments[0] >> 24) & 255; b[27] = (Arguments[0] >> 16) & 255; b[28] = (Arguments[0] >> 8) & 255; b[29] = Arguments[0] & 255;
        b[30] = (Arguments[1] / 256) & 255; b[31] = (Arguments[1] % 256) & 255; b[32] = (Arguments[1] >> 24) & 255; b[33] = (Arguments[1] >> 16) & 255;
        b[34] = (Arguments[2] >> 24) & 255; b[35] = (Arguments[2] >> 16) & 255; b[36] = (Arguments[2] >> 8) & 255; b[37] = Arguments[2] & 255;

        b[38] = url_params_list[21]; b[39] = url_params_list[22];
        b[40] = cus[21]; b[41] = cus[22];
        b[42] = ua[23]; b[43] = ua[24];

        b[44] = (b[10] >> 24) & 255; b[45] = (b[10] >> 16) & 255; b[46] = (b[10] >> 8) & 255; b[47] = b[10] & 255;
        b[48] = b[8]; b[49] = (b[10] / 256 / 256 / 256 / 256) >> 0; b[50] = (b[10] / 256 / 256 / 256 / 256 / 256) >> 0;

        b[52] = (b[15]['pageId'] >> 24) & 255; b[53] = (b[15]['pageId'] >> 16) & 255; b[54] = (b[15]['pageId'] >> 8) & 255; b[55] = b[15]['pageId'] & 255;
        b[57] = b[15]['aid'] & 255; b[58] = (b[15]['aid'] >> 8) & 255; b[59] = (b[15]['aid'] >> 16) & 255; b[60] = (b[15]['aid'] >> 24) & 255;

        let window_env_list = [];
        for (let idx = 0; idx < window_env_str.length; idx++) window_env_list.push(window_env_str.charCodeAt(idx));
        b[64] = window_env_list.length; b[65] = b[64] & 255; b[66] = (b[64] >> 8) & 255;
        b[69] = 0; b[70] = b[69] & 255; b[71] = (b[69] >> 8) & 255;

        b[72] = b[18] ^ b[20] ^ b[26] ^ b[30] ^ b[38] ^ b[40] ^ b[42] ^ b[21] ^ b[27] ^ b[31] ^ b[35] ^ b[39] ^ b[41] ^ b[43] ^ b[22] ^
            b[28] ^ b[36] ^ b[23] ^ b[29] ^ b[37] ^ b[44] ^ b[45] ^ b[46] ^ b[47] ^ b[48] ^ b[49] ^ b[50] ^
            b[52] ^ b[53] ^ b[54] ^ b[55] ^ b[57] ^ b[58] ^ b[59] ^ b[60] ^ b[65] ^ b[66] ^ b[70] ^ b[71];

        let bb = [
            b[18], b[20], b[52], b[26], b[30], b[34], b[58], b[38], b[40], b[53], b[42], b[21], b[27], b[54], b[55], b[31],
            b[35], b[57], b[39], b[41], b[43], b[22], b[28], b[60], b[36], b[23], b[29], b[37], b[44], b[45],
            b[59], b[46], b[47], b[48], b[49], b[50], b[65], b[66], b[70], b[71]
        ];
        bb = bb.concat(window_env_list).concat(b[72]);
        let rc4_res = rc4_encrypt(String.fromCharCode.apply(null, bb), String.fromCharCode(121));
        return customBase64Encode(randPrefix + rc4_res, "s4") + "=";
    }
}

if (typeof module !== "undefined" && module.exports) {
    module.exports = { DualBogusSigner, SM3 };
}
