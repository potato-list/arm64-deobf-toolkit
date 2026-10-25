function showStacks() {
    Java.perform(function () {
        console.log(Java.use("android.util.Log").getStackTraceString(
            Java.use("java.lang.Throwable").$new()
        ));
    });
}

// HashMap.put 方法
function hook_hashMap() {
    var hashMap = Java.use("java.util.HashMap");
    var originalPut = hashMap.put.overload('java.lang.Object', 'java.lang.Object');

    hashMap.put.implementation = function (a, b) {
        if (a !== null && a.toString() === "sign") {
            console.log(">>> 捕获到 sign: ", b);
            showStacks();
        }
        // 调用原始方法，避免递归
        return originalPut.call(this, a, b);
    };
}

Java.perform(function () {
    hook_hashMap();
});
// t947LxlTHuw7X8Uu6fYhoNWgVCPkXM6gLCVqHRCYDag=

// frida -Uf com.jingdong.app.mall -l 跟栈.js
// frida -Un 京东 -l 跟栈.js
// f7bc8b1dceb8b98af5851da604a87cd83c771d3999f9ac5047b62d428b6d6bd0
// 5969d771d07af94edd8d1633a1f932d3