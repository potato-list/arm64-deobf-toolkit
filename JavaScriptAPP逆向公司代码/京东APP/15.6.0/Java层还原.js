Java.perform(function() {
    var BitmapkitUtils = Java.use("com.jingdong.common.utils.BitmapkitUtils");
    BitmapkitUtils.getSignFromJni.implementation = function(context, str, str2, str3, str4, str5) {
        console.log(": " + context);
        console.log(": " + str);
        console.log(": " + str2);
        console.log(": " + str3);
        console.log(": " + str4);
        console.log(": " + str5);
        var result = this.getSignFromJni(context, str, str2, str3, str4, str5);
        console.log(result);
        return result;
    };
});
// Java层还原.js
// frida -Uf com.jingdong.app.mall -l Java层还原.js


// frida -Un 京东 -l Java层还原.js





