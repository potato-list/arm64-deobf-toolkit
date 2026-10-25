function watch(obj, name) {
    var console_log = console.log
    return new Proxy(obj, {
        get(target, p, receiver) {
            // 过滤没用的信息，不进行打印
            if (p === "Math" || p === "isNaN" || p === "encodeURI" || p === "Uint8Array" || p.toString().indexOf("Symbol(Symbol.") != -1) {
                let val = Reflect.get(...arguments);
                return val
            } else {
                let val = Reflect.get(...arguments);
                list_evn = ['navigator', 'location', 'performance', 'childNodes', 'top', 'self', 'document', 'pqs666']  // 可以过滤比较长的值，手动添加方法名

                console_log(`取值:`, name, '.', p, ` =>`, list_evn.includes(p) ? p + '值过长省略....' : val);
                return val
            }
        },
        set(target, p, value, receiver) {
            let val = Reflect.get(...arguments);
            console_log(`设置值:${name}.${p}, ${val} => ${value}`);
            return Reflect.set(...arguments)
        },
        has(target, key) {
            // debugger;
            console_log(`in => ${key} in ${target}`)
            return key in target
        },
        deleteProperty: function (target, prop) {
            console.log("delete => " + prop);
            return true;
        },
    })
}
navigator = {}
history = {}
document = {}
location = {}
screen = {}
localStorage = {}
canvas = {}
window = watch(global, 'window');
window = watch(window, 'window');
navigator = watch(navigator, "navigator");
history = watch(history, "history");
document = watch(document, "document");
screen = watch(screen, "screen");
location = watch(location, "location");
localStorage = watch(localStorage, "localStorage");
canvas = watch(canvas, "canvas");
e = {
    "callFrom": "web",
    "carryDeviceInfo": false,
    "includes": [
        "xiaohongshu.com"
    ],
    "process461Response": true,
    "captchaInCurrent": true,
    "isHidden": "visible",
    "platform": "Windows",
    "xsIgnore": [],
    "configInit": true,
    "autoReload": false,
    "disableMns": false,
    "loadTimeout": 4000,
    "appId": "xhs-pc-web"
}
function encodeUtf8(e) {
    for (var r = encodeURIComponent(e), i = [], a = 0; a < r.length; a++) {
        var s = r.charAt(a);
        if ("%" === s) {
            var u = parseInt(r.charAt(a + 1) + r.charAt(a + 2), 16);
            i.push(u),
                a += 2
        } else
            i.push(s.charCodeAt(0))
    }
    return i
}
P = [
    "Z",
    "m",
    "s",
    "e",
    "r",
    "b",
    "B",
    "o",
    "H",
    "Q",
    "t",
    "N",
    "P",
    "+",
    "w",
    "O",
    "c",
    "z",
    "a",
    "/",
    "L",
    "p",
    "n",
    "g",
    "G",
    "8",
    "y",
    "J",
    "q",
    "4",
    "2",
    "K",
    "W",
    "Y",
    "j",
    "0",
    "D",
    "S",
    "f",
    "d",
    "i",
    "k",
    "x",
    "3",
    "V",
    "T",
    "1",
    "6",
    "I",
    "l",
    "U",
    "A",
    "F",
    "M",
    "9",
    "7",
    "h",
    "E",
    "C",
    "v",
    "u",
    "R",
    "X",
    "5"
]
function encodeChunk(e, r, i) {
    for (var a, s = [], u = r; u < i; u += 3)
        a = (e[u] << 16 & 0xff0000) + (e[u + 1] << 8 & 65280) + (255 & e[u + 2]),
            s.push(tripletToBase64(a));
    return s.join("")
}
function tripletToBase64(e) {
    return P[e >> 18 & 63] + P[e >> 12 & 63] + P[e >> 6 & 63] + P[63 & e]
}
function b64Encode(e) {
    for (var r, i = e.length, a = i % 3, s = [], u = 0, c = i - a; u < c; u += 16383)
        s.push(encodeChunk(e, u, u + 16383 > c ? c : u + 16383));
    return 1 === a ? (r = e[i - 1],
        s.push(P[r >> 2] + P[r << 4 & 63] + "==")) : 2 === a && (r = (e[i - 2] << 8) + e[i - 1],
        s.push(P[r >> 10] + P[r >> 4 & 63] + P[r << 2 & 63] + "=")),
        s.join("")
}
m = {
    "s0": 5,
    "s1": "",
    "x0": "1",
    "x1": "4.1.0",
    "x2": "Windows",
    "x3": "xhs-pc-web",
    "x4": "4.61.1",
    "x5": "19487682e56qxbpn3niummuk9z88t6wwfrs3hq8ce50000360054",
    "x6": 1743055847105,
    "x7": "XYW_eyJzaWduU3ZuIjoiNTYiLCJzaWduVHlwZSI6IngyIiwiYXBwSWQiOiJ4aHMtcGMtd2ViIiwic2lnblZlcnNpb24iOiIxIiwicGF5bG9hZCI6ImFmODk4YmMzNWI2MTUxNDA4MTQ2ZmVjZGUxOTM2NjBmNDE1ZWQ5OTkzMzRhNWMxM2U3Zjc3NGFkZmMxNDE5NWU2N2FmYjhlZGZhZmVhOTlkNGU0MzBlMzk5YjViM2Q4ZmFmZTlkOWYxZmNmYzZmMGNkMzRhNzI1OTZmYmQ3MDRmMjRlODk5NDYxMTA2MzhlMjBhYTBiYTlmZjljZTc1NTBhMjBhM2MwMDgxNjllMWVmMTYwNzhlYzEyNzFiODgyNDAxMTM1OGU3OTRkNmRkM2U2NDQ3NmExZmZlMDViNjI3YTlhYzE1OTk3ZjhlYzM5ODUxNzFlZjEzY2MxODQxNzAxM2JjMzdlZDY2MDhjMGI3MzdkZjExMzQ5NzViZTcxNWJlY2NiY2Q4YWFjMGNjN2E0MjU2Y2M0OTkxYzQ5Yjg5NGYyZTdlN2VmNDU1YmFjMTg3N2Q0YjhlNjYxMWQ0NTQ2OTIzMTAwMzYzYjgzZmZmNTM5MDRiYTEyNTU2MzM2ZTE1MGQ3YmMyZTE1MmQ1MjA4YTMxNDk4OTY3YWEwNGIwIn0=",
    "x8": "I38rHdgsjopgIvesdVwgIC+oIELmBZ5e3VwXLgFTIxS3bqwErFeexd0ekncAzMFYnqthIhJeSfMDKutRI3KsYorWHPtGrbV0P9WfIi/eWc6eYqtyQApPI37ekmR6QL+5Ii6sdneeSfqYHqwl2qt5B0DBIx+PGDi/sVtkIxdsxuwr4qtiIhuaIE3e3LV0I3VTIC7e0utl2ADmsLveDSKsSPw5IEvsiVtJOqw8BuwfPpdeTFWOIx4TIiu6ZPwrPut5IvlaLbgs3qtxIxes1VwHIkumIkIyejgsY/WTge7eSqte/D7sDcpipedeYrDtIC6eDVw2IENsSqtlnlSuNjVtIx5e1qt3bmAeVn8LIESaIER+wn4iI3Yq8lEgIkLxoqwkICqV2d3ejIgs1uwRIvge00dejAuPIi5sxbmDyuwuIiKeTf0sxm/e1Vt4LsJeYqwRIvRpz0oefuwRpB7sfPwgIxQrIvkkoVwGzVw+ag4QPW/edngeTVwoIEosjBAsxLrvIE0s0L3s6fGdIhNs3uwvIEmWtuwpOqwCI3JeTVtFIk3siqwVIEosdqtFtqwJsqwXIvHXIxG/87HW2ZNexVtIIhh4IiNeDqwcBlQ2/U6sYazTIice4PtbmqwuIvNexVtktF/eTm3sVDleIhoskdgsiPt8nVwNIC0ejqwRIiOeT/FeIveedfNeSVt7Ix5s1Pwu2fWBIEcnICgsVM6s6eesSI3eDVtQIvzzIxcEaqwpI3+CIk3s6FD3GUOsjutaIEM2butW2L0sDSAeSuw+oPwZIvEDIhh+LPwtyPtbIiJsSmde6VwBpPtmICk/bPtMIxqZrfpbIhesf7JsDg/eVqwKQutpIkMOIv5e3qwCIiosjWI9IxLrabhPIxlnI3ge3PwhcPtnQqt0IiuIIh0s6aveVPw3sIEEIx+mQutbsVtoIxqXIxkLIimRIk7sVY/eiZGVyVteI3mirVtNautIIhJsi7G5IihAn75eiPtIbqtpZmc/pjzkIikF/VwNIi5s1c8GIkFmzPtjIhhP8uwdaPwJIiY9IxuDI3Q2LPwiIkPzIE0s3VwkOWlCIhLZICgsd00e1qtfI34lIEPCnWhuIvQT/pYAIx0efWvsDutqIi3e6uwwIkbOI3/ejuwQI3b8mqwuICOsklulcVtC+qteIv7edqwGIk5edzIWIhJsdrvs6Ptzw0AsduwNcmAekPwrIvveTFJsxVw2IiQvIEhL/uwe4z4zIx6eDVwwZm6eizSVmqtsIxZbIEOefIYHI3vefVtzICZHIE7eYZFfIiSLIEEy+lZyI3OsdDbuIkY5ICuuIvJsWjmHwPtR/utwez6eSDeeDPwuIxesWrOe6uw/Zqt2I3pHcPtkbqtpGVw6OutVJPwYq9Ne1mAekfJexZJsVPtgIEEQIkFuIEh6IC7s1A3sxgSD2VwHIkzaZqtnP/3eTqtPI36efmgsdni8Ix3eSVtZ8cL1I3/sDPt1IvOe6uw6GVwGICNsWaTopPwge0JsfrGSIE5sSPtQZuwEa95sxVwkeVtPputeIvZKIkERoFesdY3sTutxIxAe1qwqrVtLK/7ekpEWcdSPNMGVbuwLautrIxQxI3hrI3SIqcvsT0FQIvTmI3HpbqwtI3zSJqwwIkveVZi0BVt1Iiz9Lqww",
    "x9": -1065425090,
    "x10": 46
}
console.log(b64Encode(encodeUtf8(JSON.stringify(m))).length)
console.log(b64Encode(encodeUtf8(JSON.stringify(m))))












