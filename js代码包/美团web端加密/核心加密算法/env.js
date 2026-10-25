window = globalThis;
// 输出重要信息
function proxy(obj, name) {
    const console_log = console.log;
    const filteredProps = ['Math', 'isNaN', 'encodeURI', 'Uint8Array'];
    const longValueProps = ['navigator', 'location', 'performance', 'childNodes', 'top', 'self', 'document', 'pqs666'];

    return new Proxy(obj, {
        get(target, p, receiver) {
            // 过滤内置属性和Symbol属性
            if (filteredProps.includes(p) || String(p).startsWith('Symbol(Symbol.')) {
                return Reflect.get(target, p, receiver);
            }

            const val = Reflect.get(target, p, receiver);
            console_log(`【取值为】: ${name}.${p} =>`, longValueProps.includes(p) ? `${p}值过长省略....` : val);

            // 对函数进行二次代理，捕获调用过程中的异常
            if (typeof val === 'function') {
                return new Proxy(val, {
                    apply(funcTarget, thisArg, args) {
                        try {
                            console_log(`调用函数: ${name}.${p}(${args.map(a => JSON.stringify(a)).join(', ')})`);
                            const result = Reflect.apply(funcTarget, thisArg, args);
                            console_log(`函数返回: ${name}.${p} =>`, result);
                            return result;
                        } catch (e) {
                            console_log(`函数异常: ${name}.${p} =>`, e);
                            throw e; // 重新抛出异常，保持原有行为
                        }
                    },
                    construct(funcTarget, args, newTarget) {
                        try {
                            console_log(`构造函数: new ${name}.${p}(${args.map(a => JSON.stringify(a)).join(', ')})`);
                            const instance = Reflect.construct(funcTarget, args, newTarget);
                            console_log(`构造成功: new ${name}.${p} =>`, instance);
                            return instance;
                        } catch (e) {
                            console_log(`构造异常: new ${name}.${p} =>`, e);
                            throw e;
                        }
                    }
                });
            }

            return val;
        },

        set(target, p, value, receiver) {
            const oldValue = Reflect.get(target, p, receiver);
            console_log(`设置值: ${name}.${p} ${oldValue} => ${value}`);
            return Reflect.set(target, p, value, receiver);
        },

        has(target, key) {
            console_log(`in => ${key} in ${name}`);
            return key in target;
        },

        deleteProperty(target, prop) {
            console_log(`delete => ${name}.${prop}`);
            return Reflect.deleteProperty(target, prop);
        }
    });
}
navigator = {
    userAgent:'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Mobile Safari/537.36 Edg/144.0.0.0'
}
history = {}
document = {}
location = {
    href:'https://h5.waimai.meituan.com/waimai/mindex/home'
}
screen = {}
localStorage = {
    getItem:function (ele){
        console.log("localStorage.getItem", ele)
    }
}
canvas = {}
window.onerror = function (ele){
    console.log('window.onerror', ele)
}
window.Owl = {
    "errManager": {
        "cfgManager": {
            "_config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "baseQuery": {
                "v": 1,
                "sdk": "1.13.1"
            },
            "apiPaths": {
                "log": "/api/log",
                "error": "/api/logts",
                "page": "/api/speedts",
                "resource_pbbatch": "/pbbatchts",
                "resource": "/batchts",
                "metric": "/rapi/metricjts",
                "pv": "/api/pvts",
                "fstInfo": "/raptorapi/fstSpeed",
                "fstLog": "/raptorapi/fstLog"
            },
            "userConfig": {
                "pageId": "J2LX32",
                "ignoreList": {
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                }
            },
            "config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "extensions": {
                "network": "4g",
                "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
            },
            "filters": [],
            "url": "https://catfront.dianping.com",
            "rSample": {}
        },
        "cache": [],
        "cacheSending": {},
        "comboTimeout": 0,
        "timeLimit": 1770344577715,
        "errorCount": 0,
        "isTimeLimit": false
    },
    "pageManager": {
        "cfgManager": {
            "_config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "baseQuery": {
                "v": 1,
                "sdk": "1.13.1"
            },
            "apiPaths": {
                "log": "/api/log",
                "error": "/api/logts",
                "page": "/api/speedts",
                "resource_pbbatch": "/pbbatchts",
                "resource": "/batchts",
                "metric": "/rapi/metricjts",
                "pv": "/api/pvts",
                "fstInfo": "/raptorapi/fstSpeed",
                "fstLog": "/raptorapi/fstLog"
            },
            "userConfig": {
                "pageId": "J2LX32",
                "ignoreList": {
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                }
            },
            "config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "extensions": {
                "network": "4g",
                "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
            },
            "filters": [],
            "url": "https://catfront.dianping.com",
            "rSample": {}
        },
        "errManager": {
            "cfgManager": {
                "_config": {
                    "devMode": false,
                    "project": "",
                    "pageUrl": "",
                    "webVersion": "",
                    "autoCatch": {
                        "page": true,
                        "ajax": true,
                        "fetch": false,
                        "resource": true,
                        "js": true,
                        "console": false,
                        "pv": true
                    },
                    "page": {
                        "sample": 0.5,
                        "auto": true,
                        "sensoryIndex": true,
                        "disableSensoryImageIndex": true,
                        "interactToStopObserver": true,
                        "noCheckOuterMutaCount": false,
                        "fstPerfSample": 0.5,
                        "fstPerfAnalysis": false,
                        "logSlowView": false,
                        "delay": 0,
                        "logFirstScreen": false,
                        "ignoreIframe": true,
                        "mainResourceNumber": 5,
                        "timeThreshold": 5
                    },
                    "SPA": {
                        "autoPV": false,
                        "getFST": false,
                        "history": true,
                        "hash": true
                    },
                    "resource": {
                        "sample": 0.1,
                        "sampleApi": 0.1,
                        "combo": true,
                        "delay": 2000,
                        "catchAbort": true,
                        "catchTimeout": false,
                        "enableStatusCheck": false,
                        "ignoreMTSIForbidRequest": true
                    },
                    "resourceReg": {},
                    "enableLogTrace": false,
                    "ajax": {
                        "invalid": true,
                        "flag": false,
                        "duration": 2000,
                        "autoBusinessCode": false
                    },
                    "invalid": {
                        "ajax": true
                    },
                    "image": {
                        "flag": false,
                        "duration": 5000,
                        "fileSize": 100,
                        "filter": false
                    },
                    "error": {
                        "sample": 1,
                        "delay": 1000,
                        "combo": false,
                        "maxSize": 10240,
                        "maxNum": 100,
                        "maxTime": 60000,
                        "formatUnhandledRejection": false
                    },
                    "useSendBeacon": false,
                    "disableCache": true,
                    "noScriptError": true,
                    "metric": {
                        "sample": 0.5,
                        "combo": true,
                        "delay": 1500
                    },
                    "logan": {
                        "enable": false
                    },
                    "ignoreList": {
                        "js": [
                            "Illegal invocation"
                        ],
                        "ajax": [
                            "https?://report.meituan.com/",
                            "https?://logan.sankuai.com/"
                        ],
                        "resource": [
                            "https?://hls.dianping.com/",
                            "https?://frep.meituan.net/",
                            "https?://p0.meituan.net/",
                            "https?://p1.meituan.net/",
                            "https?://p10.meituan.net/",
                            "https?://s0.meituan.com/",
                            "https?://s0.meituan.net/",
                            "https?://s1.meituan.net/",
                            "https?://s1.meituan.com/"
                        ]
                    },
                    "setCustomTags": null,
                    "disabledFilters": [],
                    "pageId": "J2LX32",
                    "perf": {
                        "project": "",
                        "version": "",
                        "pathPath": "",
                        "common": {
                            "dev": false,
                            "delay": 1000
                        },
                        "fsp2": {
                            "disable": false,
                            "sampleRate": 100,
                            "customTags": {},
                            "debug": false,
                            "useIgnore": false,
                            "defer": true,
                            "fspClsEnable": true
                        },
                        "shr": {
                            "disable": false,
                            "sampleRate": 5
                        },
                        "ird": {
                            "disable": false,
                            "sampleRate": 5
                        },
                        "cache": {
                            "disable": false,
                            "sampleRate": 100,
                            "useSendBeacon": true
                        }
                    },
                    "bridge": {
                        "MSI": null
                    }
                },
                "baseQuery": {
                    "v": 1,
                    "sdk": "1.13.1"
                },
                "apiPaths": {
                    "log": "/api/log",
                    "error": "/api/logts",
                    "page": "/api/speedts",
                    "resource_pbbatch": "/pbbatchts",
                    "resource": "/batchts",
                    "metric": "/rapi/metricjts",
                    "pv": "/api/pvts",
                    "fstInfo": "/raptorapi/fstSpeed",
                    "fstLog": "/raptorapi/fstLog"
                },
                "userConfig": {
                    "pageId": "J2LX32",
                    "ignoreList": {
                        "resource": [
                            "https?://hls.dianping.com/",
                            "https?://frep.meituan.net/",
                            "https?://p0.meituan.net/",
                            "https?://p1.meituan.net/",
                            "https?://p10.meituan.net/",
                            "https?://s0.meituan.com/",
                            "https?://s0.meituan.net/",
                            "https?://s1.meituan.net/",
                            "https?://s1.meituan.com/"
                        ]
                    }
                },
                "config": {
                    "devMode": false,
                    "project": "",
                    "pageUrl": "",
                    "webVersion": "",
                    "autoCatch": {
                        "page": true,
                        "ajax": true,
                        "fetch": false,
                        "resource": true,
                        "js": true,
                        "console": false,
                        "pv": true
                    },
                    "page": {
                        "sample": 0.5,
                        "auto": true,
                        "sensoryIndex": true,
                        "disableSensoryImageIndex": true,
                        "interactToStopObserver": true,
                        "noCheckOuterMutaCount": false,
                        "fstPerfSample": 0.5,
                        "fstPerfAnalysis": false,
                        "logSlowView": false,
                        "delay": 0,
                        "logFirstScreen": false,
                        "ignoreIframe": true,
                        "mainResourceNumber": 5,
                        "timeThreshold": 5
                    },
                    "SPA": {
                        "autoPV": false,
                        "getFST": false,
                        "history": true,
                        "hash": true
                    },
                    "resource": {
                        "sample": 0.1,
                        "sampleApi": 0.1,
                        "combo": true,
                        "delay": 2000,
                        "catchAbort": true,
                        "catchTimeout": false,
                        "enableStatusCheck": false,
                        "ignoreMTSIForbidRequest": true
                    },
                    "resourceReg": {},
                    "enableLogTrace": false,
                    "ajax": {
                        "invalid": true,
                        "flag": false,
                        "duration": 2000,
                        "autoBusinessCode": false
                    },
                    "invalid": {
                        "ajax": true
                    },
                    "image": {
                        "flag": false,
                        "duration": 5000,
                        "fileSize": 100,
                        "filter": false
                    },
                    "error": {
                        "sample": 1,
                        "delay": 1000,
                        "combo": false,
                        "maxSize": 10240,
                        "maxNum": 100,
                        "maxTime": 60000,
                        "formatUnhandledRejection": false
                    },
                    "useSendBeacon": false,
                    "disableCache": true,
                    "noScriptError": true,
                    "metric": {
                        "sample": 0.5,
                        "combo": true,
                        "delay": 1500
                    },
                    "logan": {
                        "enable": false
                    },
                    "ignoreList": {
                        "js": [
                            "Illegal invocation"
                        ],
                        "ajax": [
                            "https?://report.meituan.com/",
                            "https?://logan.sankuai.com/"
                        ],
                        "resource": [
                            "https?://hls.dianping.com/",
                            "https?://frep.meituan.net/",
                            "https?://p0.meituan.net/",
                            "https?://p1.meituan.net/",
                            "https?://p10.meituan.net/",
                            "https?://s0.meituan.com/",
                            "https?://s0.meituan.net/",
                            "https?://s1.meituan.net/",
                            "https?://s1.meituan.com/"
                        ]
                    },
                    "setCustomTags": null,
                    "disabledFilters": [],
                    "pageId": "J2LX32",
                    "perf": {
                        "project": "",
                        "version": "",
                        "pathPath": "",
                        "common": {
                            "dev": false,
                            "delay": 1000
                        },
                        "fsp2": {
                            "disable": false,
                            "sampleRate": 100,
                            "customTags": {},
                            "debug": false,
                            "useIgnore": false,
                            "defer": true,
                            "fspClsEnable": true
                        },
                        "shr": {
                            "disable": false,
                            "sampleRate": 5
                        },
                        "ird": {
                            "disable": false,
                            "sampleRate": 5
                        },
                        "cache": {
                            "disable": false,
                            "sampleRate": 100,
                            "useSendBeacon": true
                        }
                    },
                    "bridge": {
                        "MSI": null
                    }
                },
                "extensions": {
                    "network": "4g",
                    "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
                },
                "filters": [],
                "url": "https://catfront.dianping.com",
                "rSample": {}
            },
            "cache": [],
            "cacheSending": {},
            "comboTimeout": 0,
            "timeLimit": 1770344577715,
            "errorCount": 0,
            "isTimeLimit": false
        },
        "points": [],
        "pointsCustom": [
            null,
            null,
            null,
            null,
            null,
            null,
            null,
            null,
            null,
            null,
            678
        ],
        "noCache": "false",
        "titansTags": {}
    },
    "resManager": {
        "cfgManager": {
            "_config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "baseQuery": {
                "v": 1,
                "sdk": "1.13.1"
            },
            "apiPaths": {
                "log": "/api/log",
                "error": "/api/logts",
                "page": "/api/speedts",
                "resource_pbbatch": "/pbbatchts",
                "resource": "/batchts",
                "metric": "/rapi/metricjts",
                "pv": "/api/pvts",
                "fstInfo": "/raptorapi/fstSpeed",
                "fstLog": "/raptorapi/fstLog"
            },
            "userConfig": {
                "pageId": "J2LX32",
                "ignoreList": {
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                }
            },
            "config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "extensions": {
                "network": "4g",
                "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
            },
            "filters": [],
            "url": "https://catfront.dianping.com",
            "rSample": {}
        },
        "errManager": {
            "cfgManager": {
                "_config": {
                    "devMode": false,
                    "project": "",
                    "pageUrl": "",
                    "webVersion": "",
                    "autoCatch": {
                        "page": true,
                        "ajax": true,
                        "fetch": false,
                        "resource": true,
                        "js": true,
                        "console": false,
                        "pv": true
                    },
                    "page": {
                        "sample": 0.5,
                        "auto": true,
                        "sensoryIndex": true,
                        "disableSensoryImageIndex": true,
                        "interactToStopObserver": true,
                        "noCheckOuterMutaCount": false,
                        "fstPerfSample": 0.5,
                        "fstPerfAnalysis": false,
                        "logSlowView": false,
                        "delay": 0,
                        "logFirstScreen": false,
                        "ignoreIframe": true,
                        "mainResourceNumber": 5,
                        "timeThreshold": 5
                    },
                    "SPA": {
                        "autoPV": false,
                        "getFST": false,
                        "history": true,
                        "hash": true
                    },
                    "resource": {
                        "sample": 0.1,
                        "sampleApi": 0.1,
                        "combo": true,
                        "delay": 2000,
                        "catchAbort": true,
                        "catchTimeout": false,
                        "enableStatusCheck": false,
                        "ignoreMTSIForbidRequest": true
                    },
                    "resourceReg": {},
                    "enableLogTrace": false,
                    "ajax": {
                        "invalid": true,
                        "flag": false,
                        "duration": 2000,
                        "autoBusinessCode": false
                    },
                    "invalid": {
                        "ajax": true
                    },
                    "image": {
                        "flag": false,
                        "duration": 5000,
                        "fileSize": 100,
                        "filter": false
                    },
                    "error": {
                        "sample": 1,
                        "delay": 1000,
                        "combo": false,
                        "maxSize": 10240,
                        "maxNum": 100,
                        "maxTime": 60000,
                        "formatUnhandledRejection": false
                    },
                    "useSendBeacon": false,
                    "disableCache": true,
                    "noScriptError": true,
                    "metric": {
                        "sample": 0.5,
                        "combo": true,
                        "delay": 1500
                    },
                    "logan": {
                        "enable": false
                    },
                    "ignoreList": {
                        "js": [
                            "Illegal invocation"
                        ],
                        "ajax": [
                            "https?://report.meituan.com/",
                            "https?://logan.sankuai.com/"
                        ],
                        "resource": [
                            "https?://hls.dianping.com/",
                            "https?://frep.meituan.net/",
                            "https?://p0.meituan.net/",
                            "https?://p1.meituan.net/",
                            "https?://p10.meituan.net/",
                            "https?://s0.meituan.com/",
                            "https?://s0.meituan.net/",
                            "https?://s1.meituan.net/",
                            "https?://s1.meituan.com/"
                        ]
                    },
                    "setCustomTags": null,
                    "disabledFilters": [],
                    "pageId": "J2LX32",
                    "perf": {
                        "project": "",
                        "version": "",
                        "pathPath": "",
                        "common": {
                            "dev": false,
                            "delay": 1000
                        },
                        "fsp2": {
                            "disable": false,
                            "sampleRate": 100,
                            "customTags": {},
                            "debug": false,
                            "useIgnore": false,
                            "defer": true,
                            "fspClsEnable": true
                        },
                        "shr": {
                            "disable": false,
                            "sampleRate": 5
                        },
                        "ird": {
                            "disable": false,
                            "sampleRate": 5
                        },
                        "cache": {
                            "disable": false,
                            "sampleRate": 100,
                            "useSendBeacon": true
                        }
                    },
                    "bridge": {
                        "MSI": null
                    }
                },
                "baseQuery": {
                    "v": 1,
                    "sdk": "1.13.1"
                },
                "apiPaths": {
                    "log": "/api/log",
                    "error": "/api/logts",
                    "page": "/api/speedts",
                    "resource_pbbatch": "/pbbatchts",
                    "resource": "/batchts",
                    "metric": "/rapi/metricjts",
                    "pv": "/api/pvts",
                    "fstInfo": "/raptorapi/fstSpeed",
                    "fstLog": "/raptorapi/fstLog"
                },
                "userConfig": {
                    "pageId": "J2LX32",
                    "ignoreList": {
                        "resource": [
                            "https?://hls.dianping.com/",
                            "https?://frep.meituan.net/",
                            "https?://p0.meituan.net/",
                            "https?://p1.meituan.net/",
                            "https?://p10.meituan.net/",
                            "https?://s0.meituan.com/",
                            "https?://s0.meituan.net/",
                            "https?://s1.meituan.net/",
                            "https?://s1.meituan.com/"
                        ]
                    }
                },
                "config": {
                    "devMode": false,
                    "project": "",
                    "pageUrl": "",
                    "webVersion": "",
                    "autoCatch": {
                        "page": true,
                        "ajax": true,
                        "fetch": false,
                        "resource": true,
                        "js": true,
                        "console": false,
                        "pv": true
                    },
                    "page": {
                        "sample": 0.5,
                        "auto": true,
                        "sensoryIndex": true,
                        "disableSensoryImageIndex": true,
                        "interactToStopObserver": true,
                        "noCheckOuterMutaCount": false,
                        "fstPerfSample": 0.5,
                        "fstPerfAnalysis": false,
                        "logSlowView": false,
                        "delay": 0,
                        "logFirstScreen": false,
                        "ignoreIframe": true,
                        "mainResourceNumber": 5,
                        "timeThreshold": 5
                    },
                    "SPA": {
                        "autoPV": false,
                        "getFST": false,
                        "history": true,
                        "hash": true
                    },
                    "resource": {
                        "sample": 0.1,
                        "sampleApi": 0.1,
                        "combo": true,
                        "delay": 2000,
                        "catchAbort": true,
                        "catchTimeout": false,
                        "enableStatusCheck": false,
                        "ignoreMTSIForbidRequest": true
                    },
                    "resourceReg": {},
                    "enableLogTrace": false,
                    "ajax": {
                        "invalid": true,
                        "flag": false,
                        "duration": 2000,
                        "autoBusinessCode": false
                    },
                    "invalid": {
                        "ajax": true
                    },
                    "image": {
                        "flag": false,
                        "duration": 5000,
                        "fileSize": 100,
                        "filter": false
                    },
                    "error": {
                        "sample": 1,
                        "delay": 1000,
                        "combo": false,
                        "maxSize": 10240,
                        "maxNum": 100,
                        "maxTime": 60000,
                        "formatUnhandledRejection": false
                    },
                    "useSendBeacon": false,
                    "disableCache": true,
                    "noScriptError": true,
                    "metric": {
                        "sample": 0.5,
                        "combo": true,
                        "delay": 1500
                    },
                    "logan": {
                        "enable": false
                    },
                    "ignoreList": {
                        "js": [
                            "Illegal invocation"
                        ],
                        "ajax": [
                            "https?://report.meituan.com/",
                            "https?://logan.sankuai.com/"
                        ],
                        "resource": [
                            "https?://hls.dianping.com/",
                            "https?://frep.meituan.net/",
                            "https?://p0.meituan.net/",
                            "https?://p1.meituan.net/",
                            "https?://p10.meituan.net/",
                            "https?://s0.meituan.com/",
                            "https?://s0.meituan.net/",
                            "https?://s1.meituan.net/",
                            "https?://s1.meituan.com/"
                        ]
                    },
                    "setCustomTags": null,
                    "disabledFilters": [],
                    "pageId": "J2LX32",
                    "perf": {
                        "project": "",
                        "version": "",
                        "pathPath": "",
                        "common": {
                            "dev": false,
                            "delay": 1000
                        },
                        "fsp2": {
                            "disable": false,
                            "sampleRate": 100,
                            "customTags": {},
                            "debug": false,
                            "useIgnore": false,
                            "defer": true,
                            "fspClsEnable": true
                        },
                        "shr": {
                            "disable": false,
                            "sampleRate": 5
                        },
                        "ird": {
                            "disable": false,
                            "sampleRate": 5
                        },
                        "cache": {
                            "disable": false,
                            "sampleRate": 100,
                            "useSendBeacon": true
                        }
                    },
                    "bridge": {
                        "MSI": null
                    }
                },
                "extensions": {
                    "network": "4g",
                    "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
                },
                "filters": [],
                "url": "https://catfront.dianping.com",
                "rSample": {}
            },
            "cache": [],
            "cacheSending": {},
            "comboTimeout": 0,
            "timeLimit": 1770344577715,
            "errorCount": 0,
            "isTimeLimit": false
        },
        "cache": [],
        "entryCache": [],
        "comboTimeout": 0,
        "isSupportGetEntries": true
    },
    "metricManager": {
        "cfgManager": {
            "_config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "baseQuery": {
                "v": 1,
                "sdk": "1.13.1"
            },
            "apiPaths": {
                "log": "/api/log",
                "error": "/api/logts",
                "page": "/api/speedts",
                "resource_pbbatch": "/pbbatchts",
                "resource": "/batchts",
                "metric": "/rapi/metricjts",
                "pv": "/api/pvts",
                "fstInfo": "/raptorapi/fstSpeed",
                "fstLog": "/raptorapi/fstLog"
            },
            "userConfig": {
                "pageId": "J2LX32",
                "ignoreList": {
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                }
            },
            "config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "extensions": {
                "network": "4g",
                "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
            },
            "filters": [],
            "url": "https://catfront.dianping.com",
            "rSample": {}
        },
        "tags": {
            "tryCount": 1,
            "finalResult": "succ"
        },
        "kvs": {},
        "extraData": "",
        "timeout": 127
    },
    "pvManager": {
        "cfgManager": {
            "_config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "baseQuery": {
                "v": 1,
                "sdk": "1.13.1"
            },
            "apiPaths": {
                "log": "/api/log",
                "error": "/api/logts",
                "page": "/api/speedts",
                "resource_pbbatch": "/pbbatchts",
                "resource": "/batchts",
                "metric": "/rapi/metricjts",
                "pv": "/api/pvts",
                "fstInfo": "/raptorapi/fstSpeed",
                "fstLog": "/raptorapi/fstLog"
            },
            "userConfig": {
                "pageId": "J2LX32",
                "ignoreList": {
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                }
            },
            "config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "extensions": {
                "network": "4g",
                "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
            },
            "filters": [],
            "url": "https://catfront.dianping.com",
            "rSample": {}
        }
    },
    "logManager": {
        "cfgManager": {
            "_config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "baseQuery": {
                "v": 1,
                "sdk": "1.13.1"
            },
            "apiPaths": {
                "log": "/api/log",
                "error": "/api/logts",
                "page": "/api/speedts",
                "resource_pbbatch": "/pbbatchts",
                "resource": "/batchts",
                "metric": "/rapi/metricjts",
                "pv": "/api/pvts",
                "fstInfo": "/raptorapi/fstSpeed",
                "fstLog": "/raptorapi/fstLog"
            },
            "userConfig": {
                "pageId": "J2LX32",
                "ignoreList": {
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                }
            },
            "config": {
                "devMode": false,
                "project": "",
                "pageUrl": "",
                "webVersion": "",
                "autoCatch": {
                    "page": true,
                    "ajax": true,
                    "fetch": false,
                    "resource": true,
                    "js": true,
                    "console": false,
                    "pv": true
                },
                "page": {
                    "sample": 0.5,
                    "auto": true,
                    "sensoryIndex": true,
                    "disableSensoryImageIndex": true,
                    "interactToStopObserver": true,
                    "noCheckOuterMutaCount": false,
                    "fstPerfSample": 0.5,
                    "fstPerfAnalysis": false,
                    "logSlowView": false,
                    "delay": 0,
                    "logFirstScreen": false,
                    "ignoreIframe": true,
                    "mainResourceNumber": 5,
                    "timeThreshold": 5
                },
                "SPA": {
                    "autoPV": false,
                    "getFST": false,
                    "history": true,
                    "hash": true
                },
                "resource": {
                    "sample": 0.1,
                    "sampleApi": 0.1,
                    "combo": true,
                    "delay": 2000,
                    "catchAbort": true,
                    "catchTimeout": false,
                    "enableStatusCheck": false,
                    "ignoreMTSIForbidRequest": true
                },
                "resourceReg": {},
                "enableLogTrace": false,
                "ajax": {
                    "invalid": true,
                    "flag": false,
                    "duration": 2000,
                    "autoBusinessCode": false
                },
                "invalid": {
                    "ajax": true
                },
                "image": {
                    "flag": false,
                    "duration": 5000,
                    "fileSize": 100,
                    "filter": false
                },
                "error": {
                    "sample": 1,
                    "delay": 1000,
                    "combo": false,
                    "maxSize": 10240,
                    "maxNum": 100,
                    "maxTime": 60000,
                    "formatUnhandledRejection": false
                },
                "useSendBeacon": false,
                "disableCache": true,
                "noScriptError": true,
                "metric": {
                    "sample": 0.5,
                    "combo": true,
                    "delay": 1500
                },
                "logan": {
                    "enable": false
                },
                "ignoreList": {
                    "js": [
                        "Illegal invocation"
                    ],
                    "ajax": [
                        "https?://report.meituan.com/",
                        "https?://logan.sankuai.com/"
                    ],
                    "resource": [
                        "https?://hls.dianping.com/",
                        "https?://frep.meituan.net/",
                        "https?://p0.meituan.net/",
                        "https?://p1.meituan.net/",
                        "https?://p10.meituan.net/",
                        "https?://s0.meituan.com/",
                        "https?://s0.meituan.net/",
                        "https?://s1.meituan.net/",
                        "https?://s1.meituan.com/"
                    ]
                },
                "setCustomTags": null,
                "disabledFilters": [],
                "pageId": "J2LX32",
                "perf": {
                    "project": "",
                    "version": "",
                    "pathPath": "",
                    "common": {
                        "dev": false,
                        "delay": 1000
                    },
                    "fsp2": {
                        "disable": false,
                        "sampleRate": 100,
                        "customTags": {},
                        "debug": false,
                        "useIgnore": false,
                        "defer": true,
                        "fspClsEnable": true
                    },
                    "shr": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "ird": {
                        "disable": false,
                        "sampleRate": 5
                    },
                    "cache": {
                        "disable": false,
                        "sampleRate": 100,
                        "useSendBeacon": true
                    }
                },
                "bridge": {
                    "MSI": null
                }
            },
            "extensions": {
                "network": "4g",
                "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
            },
            "filters": [],
            "url": "https://catfront.dianping.com",
            "rSample": {}
        }
    },
    "cfgManager": {
        "_config": {
            "devMode": false,
            "project": "",
            "pageUrl": "",
            "webVersion": "",
            "autoCatch": {
                "page": true,
                "ajax": true,
                "fetch": false,
                "resource": true,
                "js": true,
                "console": false,
                "pv": true
            },
            "page": {
                "sample": 0.5,
                "auto": true,
                "sensoryIndex": true,
                "disableSensoryImageIndex": true,
                "interactToStopObserver": true,
                "noCheckOuterMutaCount": false,
                "fstPerfSample": 0.5,
                "fstPerfAnalysis": false,
                "logSlowView": false,
                "delay": 0,
                "logFirstScreen": false,
                "ignoreIframe": true,
                "mainResourceNumber": 5,
                "timeThreshold": 5
            },
            "SPA": {
                "autoPV": false,
                "getFST": false,
                "history": true,
                "hash": true
            },
            "resource": {
                "sample": 0.1,
                "sampleApi": 0.1,
                "combo": true,
                "delay": 2000,
                "catchAbort": true,
                "catchTimeout": false,
                "enableStatusCheck": false,
                "ignoreMTSIForbidRequest": true
            },
            "resourceReg": {},
            "enableLogTrace": false,
            "ajax": {
                "invalid": true,
                "flag": false,
                "duration": 2000,
                "autoBusinessCode": false
            },
            "invalid": {
                "ajax": true
            },
            "image": {
                "flag": false,
                "duration": 5000,
                "fileSize": 100,
                "filter": false
            },
            "error": {
                "sample": 1,
                "delay": 1000,
                "combo": false,
                "maxSize": 10240,
                "maxNum": 100,
                "maxTime": 60000,
                "formatUnhandledRejection": false
            },
            "useSendBeacon": false,
            "disableCache": true,
            "noScriptError": true,
            "metric": {
                "sample": 0.5,
                "combo": true,
                "delay": 1500
            },
            "logan": {
                "enable": false
            },
            "ignoreList": {
                "js": [
                    "Illegal invocation"
                ],
                "ajax": [
                    "https?://report.meituan.com/",
                    "https?://logan.sankuai.com/"
                ],
                "resource": [
                    "https?://hls.dianping.com/",
                    "https?://frep.meituan.net/",
                    "https?://p0.meituan.net/",
                    "https?://p1.meituan.net/",
                    "https?://p10.meituan.net/",
                    "https?://s0.meituan.com/",
                    "https?://s0.meituan.net/",
                    "https?://s1.meituan.net/",
                    "https?://s1.meituan.com/"
                ]
            },
            "setCustomTags": null,
            "disabledFilters": [],
            "pageId": "J2LX32",
            "perf": {
                "project": "",
                "version": "",
                "pathPath": "",
                "common": {
                    "dev": false,
                    "delay": 1000
                },
                "fsp2": {
                    "disable": false,
                    "sampleRate": 100,
                    "customTags": {},
                    "debug": false,
                    "useIgnore": false,
                    "defer": true,
                    "fspClsEnable": true
                },
                "shr": {
                    "disable": false,
                    "sampleRate": 5
                },
                "ird": {
                    "disable": false,
                    "sampleRate": 5
                },
                "cache": {
                    "disable": false,
                    "sampleRate": 100,
                    "useSendBeacon": true
                }
            },
            "bridge": {
                "MSI": null
            }
        },
        "baseQuery": {
            "v": 1,
            "sdk": "1.13.1"
        },
        "apiPaths": {
            "log": "/api/log",
            "error": "/api/logts",
            "page": "/api/speedts",
            "resource_pbbatch": "/pbbatchts",
            "resource": "/batchts",
            "metric": "/rapi/metricjts",
            "pv": "/api/pvts",
            "fstInfo": "/raptorapi/fstSpeed",
            "fstLog": "/raptorapi/fstLog"
        },
        "userConfig": {
            "pageId": "J2LX32",
            "ignoreList": {
                "resource": [
                    "https?://hls.dianping.com/",
                    "https?://frep.meituan.net/",
                    "https?://p0.meituan.net/",
                    "https?://p1.meituan.net/",
                    "https?://p10.meituan.net/",
                    "https?://s0.meituan.com/",
                    "https?://s0.meituan.net/",
                    "https?://s1.meituan.net/",
                    "https?://s1.meituan.com/"
                ]
            }
        },
        "config": {
            "devMode": false,
            "project": "",
            "pageUrl": "",
            "webVersion": "",
            "autoCatch": {
                "page": true,
                "ajax": true,
                "fetch": false,
                "resource": true,
                "js": true,
                "console": false,
                "pv": true
            },
            "page": {
                "sample": 0.5,
                "auto": true,
                "sensoryIndex": true,
                "disableSensoryImageIndex": true,
                "interactToStopObserver": true,
                "noCheckOuterMutaCount": false,
                "fstPerfSample": 0.5,
                "fstPerfAnalysis": false,
                "logSlowView": false,
                "delay": 0,
                "logFirstScreen": false,
                "ignoreIframe": true,
                "mainResourceNumber": 5,
                "timeThreshold": 5
            },
            "SPA": {
                "autoPV": false,
                "getFST": false,
                "history": true,
                "hash": true
            },
            "resource": {
                "sample": 0.1,
                "sampleApi": 0.1,
                "combo": true,
                "delay": 2000,
                "catchAbort": true,
                "catchTimeout": false,
                "enableStatusCheck": false,
                "ignoreMTSIForbidRequest": true
            },
            "resourceReg": {},
            "enableLogTrace": false,
            "ajax": {
                "invalid": true,
                "flag": false,
                "duration": 2000,
                "autoBusinessCode": false
            },
            "invalid": {
                "ajax": true
            },
            "image": {
                "flag": false,
                "duration": 5000,
                "fileSize": 100,
                "filter": false
            },
            "error": {
                "sample": 1,
                "delay": 1000,
                "combo": false,
                "maxSize": 10240,
                "maxNum": 100,
                "maxTime": 60000,
                "formatUnhandledRejection": false
            },
            "useSendBeacon": false,
            "disableCache": true,
            "noScriptError": true,
            "metric": {
                "sample": 0.5,
                "combo": true,
                "delay": 1500
            },
            "logan": {
                "enable": false
            },
            "ignoreList": {
                "js": [
                    "Illegal invocation"
                ],
                "ajax": [
                    "https?://report.meituan.com/",
                    "https?://logan.sankuai.com/"
                ],
                "resource": [
                    "https?://hls.dianping.com/",
                    "https?://frep.meituan.net/",
                    "https?://p0.meituan.net/",
                    "https?://p1.meituan.net/",
                    "https?://p10.meituan.net/",
                    "https?://s0.meituan.com/",
                    "https?://s0.meituan.net/",
                    "https?://s1.meituan.net/",
                    "https?://s1.meituan.com/"
                ]
            },
            "setCustomTags": null,
            "disabledFilters": [],
            "pageId": "J2LX32",
            "perf": {
                "project": "",
                "version": "",
                "pathPath": "",
                "common": {
                    "dev": false,
                    "delay": 1000
                },
                "fsp2": {
                    "disable": false,
                    "sampleRate": 100,
                    "customTags": {},
                    "debug": false,
                    "useIgnore": false,
                    "defer": true,
                    "fspClsEnable": true
                },
                "shr": {
                    "disable": false,
                    "sampleRate": 5
                },
                "ird": {
                    "disable": false,
                    "sampleRate": 5
                },
                "cache": {
                    "disable": false,
                    "sampleRate": 100,
                    "useSendBeacon": true
                }
            },
            "bridge": {
                "MSI": null
            }
        },
        "extensions": {
            "network": "4g",
            "unionId": "E290BCD13C56CE87283C3564954626A4CA93A2AB46E01E771AEA8BC7494A8BDE"
        },
        "filters": [],
        "url": "https://catfront.dianping.com",
        "rSample": {}
    },
    "__version__": "1.13.1"
}
window.knbNativeInvoker = proxy({}, 'window.knbNativeInvoker')
window.knbUrlSetIdManager = {
    "matchedUrlSetId": ""
}
window.H5guard = proxy({
}, 'window.H5guard')
window.knbBridgeInitializer = {
    "currentInitTask": null,
    "isSuccess": false
}
window.knbSessionIdManager = {
    "sessionId": ""
}



window = proxy(window, "window");
navigator = proxy(navigator, "navigator");
history = proxy(history, "history");
document = proxy(document, "document");
screen = proxy(screen, "screen");
location = proxy(location, "location");
localStorage = proxy(localStorage, "localStorage");
canvas = proxy(canvas, "canvas");

