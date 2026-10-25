window = globalThis;

Te = [
    {
        "locale": "zh_CN",
        "lang": "zh_CN",
        "regExp": {},
        "cookieRegion": "CN",
        "name": "中文 (简体)",
        "cn": true,
        "intl": false,
        "hreflang": "zh-CN"
    },
    {
        "locale": "zh_TW",
        "lang": "zh_TW",
        "regExp": {},
        "cookieRegion": "TW",
        "name": "中文 (繁體)",
        "cn": false,
        "intl": true,
        "hreflang": "zh-TW"
    },
    {
        "locale": "en",
        "lang": "en_US",
        "regExp": {},
        "cookieRegion": "US",
        "name": "English",
        "cn": true,
        "intl": true,
        "hreflang": "en-US"
    },
    {
        "locale": "ja",
        "lang": "ja_JP",
        "regExp": {},
        "cookieRegion": "JP",
        "name": "日本語",
        "cn": false,
        "intl": true,
        "hreflang": "ja-JP"
    },
    {
        "locale": "ko",
        "lang": "ko_KR",
        "regExp": {},
        "cookieRegion": "KR",
        "name": "한국어",
        "cn": false,
        "intl": true,
        "hreflang": "ko-KR"
    },
    {
        "locale": "th",
        "lang": "th_TH",
        "regExp": {},
        "cookieRegion": "TH",
        "name": "ภาษาไทย",
        "cn": false,
        "intl": true,
        "hreflang": "th-TH"
    },
    {
        "locale": "id",
        "lang": "id_ID",
        "regExp": {},
        "cookieRegion": "ID",
        "name": "Bahasa Indonesia",
        "cn": false,
        "intl": true,
        "hreflang": "id-ID"
    }
]
function ae(e = !1) {
    const r = e ? "en" : "zh_CN";
    return Te.find(t => t.locale === r)
}
function xt(e) {
    var r;
    return (r = ae(e)) == null ? void 0 : r.lang
}
e = {
    "projectName": "Web",
    "version": "1",
    "userId": null,
    "custom": {
        "CH": "seo-bing_index"
    }
}
h = "name"
m = "version"
xe = "object"
function Ct(e, r) {
    let t = 0, o, a, n, i, l, s;
    for (; t < r.length && !l;) {
        let c = r[t]
            , p = r[t + 1];
        for (o = a = 0; o < c.length && !l;)
            if (l = {},
                l)
                for (n = 0; n < p.length; n++)
                    s = l[++a],
                        i = p[n],
                        typeof i === xe && i.length > 0 ? i.length === 2 ? typeof i[1] == se ? this[i[0]] = i[1].call(this, s) : this[i[0]] = i[1] : i.length === 3 ? typeof i[1] === se && !(i[1].exec && i[1].test) ? this[i[0]] = s ? i[1].call(this, s, i[2]) : void 0 : this[i[0]] = s ? s.replace(i[1], i[2]) : void 0 : i.length === 4 && (this[i[0]] = s ? i[3].call(this, s.replace(i[1], i[2])) : void 0) : this[i] = s || void 0;
        t += 2
    }
}
Bt = [
    [
        {}
    ],
    [
        "name",
        "version"
    ],
    [
        {},
        {},
        {}
    ],
    [
        "name",
        [
            "version",
            null,
            {
                "7": "NT 6.1",
                "8": "NT 6.2",
                "10": [
                    "NT 6.4",
                    "NT 10.0"
                ],
                "2000": "NT 5.0",
                "ME": "4.90",
                "NT 3.11": "NT3.51",
                "NT 4.0": "NT4.0",
                "XP": [
                    "NT 5.1",
                    "NT 5.2"
                ],
                "Vista": "NT 6.0",
                "8.1": "NT 6.3",
                "RT": "ARM"
            }
        ]
    ],
    [
        {}
    ],
    [
        [
            "name",
            "Windows"
        ],
        [
            "version",
            null,
            {
                "7": "NT 6.1",
                "8": "NT 6.2",
                "10": [
                    "NT 6.4",
                    "NT 10.0"
                ],
                "2000": "NT 5.0",
                "ME": "4.90",
                "NT 3.11": "NT3.51",
                "NT 4.0": "NT4.0",
                "XP": [
                    "NT 5.1",
                    "NT 5.2"
                ],
                "Vista": "NT 6.0",
                "8.1": "NT 6.3",
                "RT": "ARM"
            }
        ]
    ],
    [
        {},
        {}
    ],
    [
        [
            "version",
            {},
            "."
        ],
        [
            "name",
            "iOS"
        ]
    ],
    [
        {},
        {}
    ],
    [
        [
            "name",
            "Mac OS"
        ],
        [
            "version",
            {},
            "."
        ]
    ],
    [
        {}
    ],
    [
        "version",
        "name"
    ],
    [
        {},
        {},
        {},
        {}
    ],
    [
        "name",
        "version"
    ],
    [
        {}
    ],
    [
        "version",
        [
            "name",
            "BlackBerry"
        ]
    ],
    [
        {}
    ],
    [
        "version",
        [
            "name",
            "Symbian"
        ]
    ],
    [
        {}
    ],
    [
        "version",
        [
            "name",
            "Firefox OS"
        ]
    ],
    [
        {},
        {}
    ],
    [
        "version",
        [
            "name",
            "webOS"
        ]
    ],
    [
        {}
    ],
    [
        "version",
        [
            "name",
            "Chromecast"
        ]
    ],
    [
        {}
    ],
    [
        [
            "name",
            "Chromium OS"
        ],
        "version"
    ],
    [
        {},
        {},
        {},
        {},
        {},
        {},
        {},
        {},
        {},
        {}
    ],
    [
        "name",
        "version"
    ],
    [
        {}
    ],
    [
        [
            "name",
            "Solaris"
        ],
        "version"
    ],
    [
        {},
        {},
        {},
        {}
    ],
    [
        "name",
        "version"
    ]
]
function Ot(e) {
    const r = {
        [h]: void 0,
        [m]: void 0
    };
    return Ct.call(r, e, Bt),
        r
}
G = e => {
    if (e && typeof e == "string")
        return U(e) ? "Android" : I(e) ? "iOS" : "web";
    if (!e && typeof window < "u" && typeof navigator < "u") {
        if (typeof navigator.userAgentData < "u" && navigator.userAgentData && navigator.userAgentData.platform) {
            const {platform: r} = navigator.userAgentData;
            return G(r)
        } else if (navigator.userAgent && typeof navigator.userAgent == "string")
            return G(navigator.userAgent)
    }
    return "web"
}
var Pe = Object.prototype.hasOwnProperty
var W = Object.getOwnPropertySymbols;
var Q = (e, r, t) => r in e ? Ue(e, r, {
    enumerable: !0,
    configurable: !0,
    writable: !0,
    value: t
}) : e[r] = t
    , b = (e, r) => {
    for (var t in r || (r = {}))
        Pe.call(r, t) && Q(e, t, r[t]);
    if (W)
        for (var t of W(r))
            He.call(r, t) && Q(e, t, r[t]);
    return e
}
b = (e, r) => {
    for (var t in r || (r = {}))
        Pe.call(r, t) && Q(e, t, r[t]);
    if (W)
        for (var t of W(r))
            He.call(r, t) && Q(e, t, r[t]);
    return e
}
v = (e, r) => e.test(r)
function Et(e) {
    return v(/(bot(\b|\d)|spider|googlebot|yahoo|bingbot|baiduspider|yandex|yeti|yodaobot|gigabot|ia_archiver|facebookexternalhit|twitterbot|developers\.google\.com)/i, e)
}
function At(e, r = {}) {
    const {addQueryPrefix: t = !1} = r;
    if (typeof e == "string")
        return t && e[0] !== "?" && (e = "?" + e),
            e;
    try {
        const a = new URLSearchParams(e).toString();
        return t ? "?" + a : a
    } catch (o) {
        console.error(o)
    }
    return ""
}
function Jo(e) {
    let r = e.userAgent || ""
        , t = e.dataSource || ""
        , o = e.userId
        , a = e.uuid || ""
        , n = xt(!0) || "";
    typeof navigator < "u" && (r || (r = navigator.userAgent),
    t || (t = ke()),
    o || (o = Gt()),
    a || (a = Qt()));
    const {name: i, version: l} = Ot(r);
    let s = G(r);
    s === "web" && (s = "PC");
    const c = b({
        V: "1",
        PN: e.projectName,
        LANG: n,
        VN_CODE: e.version,
        LOC: "CN",
        PLT: s,
        DS: t,
        UID: a
    }, e.custom);
    return i && (c.OS = i,
    l && (c.OSV = l)),
    o && (c.VID = o),
    s === "PC" && (c.DT = "PC"),
    Et(r) && (c.BOT = "bot"),
        At(c)
}
console.log(Jo(e))

