Java.perform(function () {
    // 定位目标类
    const ApiDeviceAuthRepository = Java.use('com.wallet.crypto.trustapp.repository.api.ApiDeviceAuthRepository');
    
    // ------------------------------
    // 1. Hook 签名生成方法 generateRequestSignature
    // 作用：拦截签名输入参数，修改签名结果
    // ------------------------------
    if (ApiDeviceAuthRepository.generateRequestSignature) {
        ApiDeviceAuthRepository.generateRequestSignature.implementation = function (deviceID, url, method, nonce, date, token) {
            console.log('[+] 拦截 generateRequestSignature');
            console.log('    deviceID: ' + deviceID);
            console.log('    url: ' + url);
            console.log('    method: ' + method);
            console.log('    nonce: ' + nonce);
            console.log('    date: ' + date);
            console.log('    token: ' + token);

            // 调用原始方法获取默认签名
            const originalSignature = this.generateRequestSignature(deviceID, url, method, nonce, date, token);
            console.log('    原始签名: ' + originalSignature);

            // 可选：修改签名结果（例如返回固定值）
            // const modifiedSignature = "HMAC-SHA256 Signature=modified_signature_here";
            // return modifiedSignature;

            return originalSignature; // 保持原始签名
        };
    }

    // ------------------------------
    // 2. Hook 设备 ID 获取方法 getDeviceID
    // 作用：拦截设备 ID，返回自定义值
    // ------------------------------
    if (ApiDeviceAuthRepository.getDeviceID) {
        ApiDeviceAuthRepository.getDeviceID.implementation = function (continuation) {
            console.log('[+] 拦截 getDeviceID');
            
            // 调用原始方法获取默认设备 ID
            const originalDeviceID = this.getDeviceID(continuation);
            
            // 可选：替换设备 ID（注意：需符合方法返回类型，这里假设返回 String）
            // const fakeDeviceID = "fake_device_id_123456";
            // return fakeDeviceID;

            return originalDeviceID; // 保持原始设备 ID
        };
    }

    // ------------------------------
    // 3. Hook 令牌获取方法 getToken
    // 作用：拦截令牌，返回自定义令牌
    // ------------------------------
    if (ApiDeviceAuthRepository.getToken) {
        ApiDeviceAuthRepository.getToken.implementation = function (continuation) {
            console.log('[+] 拦截 getToken');
            
            // 调用原始方法获取默认令牌
            const originalToken = this.getToken(continuation);
            console.log('    原始令牌: ' + originalToken);

            // 可选：替换令牌
            // const fakeToken = "fake_token_abcdef";
            // return fakeToken;

            return originalToken; // 保持原始令牌
        };
    }

    // ------------------------------
    // 4. Hook 令牌更新方法 updateToken
    // 作用：拦截令牌更新，修改输入的令牌
    // ------------------------------
    if (ApiDeviceAuthRepository.updateToken) {
        // 注意：updateToken 有重载方法，需指定参数类型匹配（String, Continuation）
        ApiDeviceAuthRepository.updateToken.overload('java.lang.String', 'kotlin.coroutines.Continuation').implementation = function (newToken, continuation) {
            console.log('[+] 拦截 updateToken');
            console.log('    原始新令牌: ' + newToken);

            // 可选：修改待更新的令牌
            // const modifiedToken = "modified_token_xyz";
            // return this.updateToken(modifiedToken, continuation);

            return this.updateToken(newToken, continuation); // 保持原始更新
        };
    }

    // ------------------------------
    // 5. 其他辅助方法（如设备指纹、注册设备等）
    // ------------------------------
    if (ApiDeviceAuthRepository.getDeviceFingerprint) {
        ApiDeviceAuthRepository.getDeviceFingerprint.implementation = function (continuation) {
            console.log('[+] 拦截 getDeviceFingerprint');
            const originalFingerprint = this.getDeviceFingerprint(continuation);
            console.log('    原始设备指纹: ' + originalFingerprint);
            return originalFingerprint;
        };
    }

    console.log('[*] Hook 初始化完成');
});

// frida -U -f com.wallet.crypto.trustapp -l ceshi.js























