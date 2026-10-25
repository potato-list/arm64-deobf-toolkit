Java.perform(function(){
    var Headers = Java.use("okhttp3.Headers");
    Headers.newBuilder.implementation = function(){
        console.log("Headers" + this.size());
        for(var i=0; i<this.size(); i++){
            var headerName = this.name(i); 
            var headerValue = this.value(i);
            console.log("" + headerName + " -> " + headerValue);
        }
        var builderObj = this.newBuilder();
        return builderObj;
    }
});
// frida -Uf com.xingin.xhs -l Java层还原.js




