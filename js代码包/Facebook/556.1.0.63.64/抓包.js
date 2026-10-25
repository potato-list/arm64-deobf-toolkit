function showStacks() {
    Java.perform(function () {
      console.log(Java.use("android.util.Log").getStackTraceString(
        Java.use("java.lang.Throwable").$new()
    ));
	})
}

// HashMap.put 方法
function hook_hashMap(){
    var hashMap = Java.use("java.util.HashMap");
    hashMap.put.implementation = function (a,b){
        if (a === "sign"){
            showStacks()
        }
     console.log('hook_hashMap输出-->',a,b)
     return this.put(a,b)
    }
}
Java.perform(function() {
    hook_hashMap()
});
// frida -U -f com.zhihu.android -l Java层跟栈.js




