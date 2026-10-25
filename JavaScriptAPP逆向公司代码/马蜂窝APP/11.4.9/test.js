"use strict";

const TARGET_KEYS = {
    version: true,
    os: true,
    start_time: true,
    resume_time: true,
    channel: true,
    model: true,
    dzt: true,
    loc_per: true,
    uniqid: true,
    oaid: true,
    oaid_honor: true,
    did: true,
    tinker_id: true,
    is_bg_req: true,
    network: true,
    operator: true,
    abi: true,
    version_flag: true
};

const STACK_KEYS = {
    model: true,
    uniqid: true,
    oaid: true,
    oaid_honor: true,
    did: true,
    tinker_id: true,
    version_flag: true
};

function safeString(value) {
    try {
        return value === null || value === undefined ? "null" : String(value);
    } catch (e) {
        return "<toString failed: " + e + ">";
    }
}

function isClientInfoJson(text) {
    return text.indexOf('"model"') !== -1 &&
        text.indexOf('"uniqid"') !== -1 &&
        text.indexOf('"did"') !== -1 &&
        (text.indexOf('"version_flag"') !== -1 || text.indexOf('"oaid"') !== -1);
}

function installHooks() {
    Java.perform(function () {
        const Log = Java.use("android.util.Log");
        const Exception = Java.use("java.lang.Exception");

        function formatStack() {
            try {
                return Log.getStackTraceString(Exception.$new());
            } catch (e) {
                return "<stack failed: " + e + ">";
            }
        }

        function printClientInfo(source, input, output) {
            console.log("\n========== " + source + " ==========");
            if (input !== undefined) {
                console.log("input=" + safeString(input));
            }
            if (output !== undefined) {
                console.log("output=" + safeString(output));
            }
            console.log(formatStack());
            console.log("========== END ==========");
        }

        try {
            const JSONObject = Java.use("org.json.JSONObject");
            const toString0 = JSONObject.toString.overload();

            toString0.implementation = function () {
                const result = toString0.call(this);
                const text = safeString(result);
                if (isClientInfoJson(text)) {
                    printClientInfo("JSONObject.toString", undefined, text);
                }
                return result;
            };

            const putObject = JSONObject.put.overload(
                "java.lang.String",
                "java.lang.Object"
            );

            putObject.implementation = function (key, value) {
                const result = putObject.call(this, key, value);
                const keyText = safeString(key);

                if (TARGET_KEYS[keyText]) {
                    console.log(
                        "\n[JSONObject.put] key=" + keyText +
                        " value=" + safeString(value)
                    );
                    if (STACK_KEYS[keyText]) {
                        console.log(formatStack());
                    }
                }
                return result;
            };

            console.log("[+] JSONObject.toString/put hooks installed");
        } catch (e) {
            console.log("[-] JSONObject hooks failed: " + e);
        }

        try {
            const URLEncoder = Java.use("java.net.URLEncoder");
            const encodeString = URLEncoder.encode.overload(
                "java.lang.String",
                "java.lang.String"
            );

            encodeString.implementation = function (input, charset) {
                const result = encodeString.call(this, input, charset);
                const text = safeString(input);
                if (isClientInfoJson(text)) {
                    printClientInfo(
                        "URLEncoder.encode(String, String), charset=" + safeString(charset),
                        text,
                        result
                    );
                }
                return result;
            };

            try {
                const encodeCharset = URLEncoder.encode.overload(
                    "java.lang.String",
                    "java.nio.charset.Charset"
                );
                encodeCharset.implementation = function (input, charset) {
                    const result = encodeCharset.call(this, input, charset);
                    const text = safeString(input);
                    if (isClientInfoJson(text)) {
                        printClientInfo(
                            "URLEncoder.encode(String, Charset), charset=" + safeString(charset),
                            text,
                            result
                        );
                    }
                    return result;
                };
            } catch (e) {
                console.log("[-] Charset overload unavailable: " + e);
            }

            console.log("[+] URLEncoder.encode hooks installed");
        } catch (e) {
            console.log("[-] URLEncoder hooks failed: " + e);
        }

        try {
            const Gson = Java.use("com.google.gson.Gson");
            Gson.toJson.overloads.forEach(function (overload) {
                overload.implementation = function () {
                    const args = Array.prototype.slice.call(arguments);
                    const result = overload.call.apply(overload, [this].concat(args));
                    const text = safeString(result);
                    if (isClientInfoJson(text)) {
                        printClientInfo("Gson.toJson " + overload.argumentTypes.map(function (t) {
                            return t.className;
                        }).join(", "), safeString(args[0]), text);
                    }
                    return result;
                };
            });
            console.log("[+] Gson.toJson hooks installed");
        } catch (e) {
            console.log("[-] Gson unavailable or hook failed: " + e);
        }

        function hookMapPut(className) {
            try {
                const MapClass = Java.use(className);
                const put = MapClass.put.overload(
                    "java.lang.Object",
                    "java.lang.Object"
                );

                put.implementation = function (key, value) {
                    const result = put.call(this, key, value);
                    const keyText = safeString(key);
                    if (TARGET_KEYS[keyText]) {
                        console.log(
                            "\n[" + className + ".put] key=" + keyText +
                            " value=" + safeString(value)
                        );
                        if (STACK_KEYS[keyText]) {
                            console.log(formatStack());
                        }
                    }
                    return result;
                };
                console.log("[+] " + className + ".put hook installed");
            } catch (e) {
                console.log("[-] " + className + ".put hook failed: " + e);
            }
        }

        hookMapPut("java.util.HashMap");
        hookMapPut("java.util.LinkedHashMap");
        hookMapPut("android.util.ArrayMap");

        try {
            const DexClassLoader = Java.use("dalvik.system.DexClassLoader");
            const init = DexClassLoader.$init.overload(
                "java.lang.String",
                "java.lang.String",
                "java.lang.String",
                "java.lang.ClassLoader"
            );

            init.implementation = function (
                dexPath,
                optimizedDirectory,
                librarySearchPath,
                parent
            ) {
                console.log(
                    "\n[DexClassLoader]" +
                    "\ndexPath=" + safeString(dexPath) +
                    "\noptimizedDirectory=" + safeString(optimizedDirectory) +
                    "\nlibrarySearchPath=" + safeString(librarySearchPath)
                );
                console.log(formatStack());
                return init.call(
                    this,
                    dexPath,
                    optimizedDirectory,
                    librarySearchPath,
                    parent
                );
            };
        } catch (e) {
            console.log("[-] DexClassLoader hook failed: " + e);
        }

        try {
            const BaseDexClassLoader = Java.use("dalvik.system.BaseDexClassLoader");
            const addDexPath = BaseDexClassLoader.addDexPath.overload(
                "java.lang.String"
            );

            addDexPath.implementation = function (dexPath) {
                console.log("\n[BaseDexClassLoader.addDexPath] " + safeString(dexPath));
                console.log(formatStack());
                return addDexPath.call(this, dexPath);
            };
        } catch (e) {
            console.log("[-] addDexPath hook unavailable: " + e);
        }

        console.log("[+] Dynamic dex hooks installed");
        console.log("[+] All client_info tracing hooks installed");
    });
}

setImmediate(installHooks);

