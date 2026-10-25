const fs = require('fs');
const deasync = require('deasync');
const wasmBuffer = fs.readFileSync('program.wasm');

async function initWasm() {
    const memory = new WebAssembly.Memory({ initial: 256 });

    const imports = {
        a: {
            b: () => 1,
            c: () => Date.now(),
            d: () => {
            },
            a: () => {
            }
        },
        e: { memory } // 确保内存对象正确传递
    };

    const { instance } = await WebAssembly.instantiate(wasmBuffer, imports);
    return instance.exports;
}

function callH(pp) {
    let result;
    var s = Date.now()
        , u = pp
        , l = u.l
        , f = u.i
        , g = u.q
        , h = u.t
        , m = u.f
        , _ = u.k
        , w = u.enc
        , y = u.mt
        , v = void 0 === y ? 3e3 : y
    initWasm().then(exports => {
        i = new Uint8Array(exports.e.buffer);

        function s(e) {
            return exports.g(e)
        }

        function k(e) {
            var t = function (e) {
                for (var t = 0, n = 0; n < e.length; ++n) {
                    var a = e.charCodeAt(n);
                    a <= 127 ? t++ : a <= 2047 ? t += 2 : a >= 55296 && a <= 57343 ? (t += 4,
                        ++n) : t += 3
                }
                return t
            }(e) + 1
                , n = s(t);
            return n && function (e, t, n) {
                (function (e, t, n, a) {
                    if (!(a > 0))
                        return 0;
                    for (var i = n, r = n + a - 1, o = 0; o < e.length; ++o) {
                        var c = e.charCodeAt(o);
                        if (c >= 55296 && c <= 57343)
                            c = 65536 + ((1023 & c) << 10) | 1023 & e.charCodeAt(++o);
                        if (c <= 127) {
                            if (n >= r)
                                break;
                            t[n++] = c
                        } else if (c <= 2047) {
                            if (n + 1 >= r)
                                break;
                            t[n++] = 192 | c >> 6,
                                t[n++] = 128 | 63 & c
                        } else if (c <= 65535) {
                            if (n + 2 >= r)
                                break;
                            t[n++] = 224 | c >> 12,
                                t[n++] = 128 | c >> 6 & 63,
                                t[n++] = 128 | 63 & c
                        } else {
                            if (n + 3 >= r)
                                break;
                            t[n++] = 240 | c >> 18,
                                t[n++] = 128 | c >> 12 & 63,
                                t[n++] = 128 | c >> 6 & 63,
                                t[n++] = 128 | 63 & c
                        }
                    }
                    t[n] = 0
                }
                )(e, i, t, n)
            }(e, n, t),
                n
        }

        result = exports.h(0, 0, k(g), k(h), k(m), k(_), k(w), k('1'), k('1'), k(''), v);
    });
    // 简单轮询等待结果（仅适用于 execjs 环境）
    require('deasync').sleep(100);
    return result;
}

function x(e, t) {
    var o = "undefined" != typeof TextDecoder ? new TextDecoder("utf8") : void 0;
    return e ? function (e, t, n) {
        for (var a = t + n, i = t; e[i] && !(i >= a);)
            ++i;
        if (i - t > 16 && e.buffer && o)
            return o.decode(e.subarray(t, i));
        for (var r = ""; t < i;) {
            var c = e[t++];
            if (128 & c) {
                var s = 63 & e[t++];
                if (192 != (224 & c)) {
                    var d = 63 & e[t++];
                    if ((c = 224 == (240 & c) ? (15 & c) << 12 | s << 6 | d : (7 & c) << 18 | s << 12 | d << 6 | 63 & e[t++]) < 65536)
                        r += String.fromCharCode(c);
                    else {
                        var p = c - 65536;
                        r += String.fromCharCode(55296 | p >> 10, 56320 | 1023 & p)
                    }
                } else
                    r += String.fromCharCode((31 & c) << 6 | s)
            } else
                r += String.fromCharCode(c)
        }
        return r
    }(i, e, t) : ""
}

function get_bx_pp(pp) {
    S = callH(pp)
    bx_pp = x(S)
    debugger
    console.log(bx_pp)
    return bx_pp
}
// npm install deasync
// get_bx_pp({ "enc": "189a84a496f6c8250e05c3042810542bc1bd45765005e19adf9ff8b9803fbd29981bde8c480867ca1c6f6647e8ee679b", "f": "md5", "i": 0, "k": "qweasdzxcg", "l": 0, "mt": 3000, "q": "a", "t": "1743134691854" })
get_bx_pp({ "enc": "189a84a496f6c8250e05c3042810542bc1bd45765005e19adf9ff8b9803fbd29981bde8c480867ca1c6f6647e8ee679b", "f": "md5", "i": 0, "k": "qweasdzxcg", "l": 0, "mt": 3000, "q": "a", "t": "1743134691854" })


