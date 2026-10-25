function hookJava(){
    Java.perform(function(){
        var WeicoSecurityUtils = Java.use("com.sina.weibo.security.WeicoSecurityUtils");
        WeicoSecurityUtils.generateS.implementation = function(a,b,c,d,e){
        var result = this.generateS(a,b,c,d,e);
        console.log("WeicoSecurityUtils",b,c,d,e,"\nresult",result);
        return result;
    };
    });
}

function callGenerateS(){
    Java.perform(function(){
        var WeicoSecurityUtils = Java.use("com.sina.weibo.security.WeicoSecurityUtils");
        //得到context
        var currentApplication = Java.use('android.app.ActivityThread').currentApplication();
        var context = currentApplication.getApplicationContext();
        var result = WeicoSecurityUtils.generateS(context,"13123232323123123","g4c8CKKdwh3LE1mRX7uxyx7AafXUkJsh","2599295010","902784192");
        console.log("WeicoSecurityUtils-result",result);
        return result;

    });
}

function main(){
    //hookJava();
}

setImmediate(main);

// frida -Uf com.sina.weibo  -l java代码测试.js
// frida -Un 微博  -l java代码测试.js