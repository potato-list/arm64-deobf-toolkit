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
        if (a !== null && a.toString() === "newSign") {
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



