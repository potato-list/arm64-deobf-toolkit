import json,urllib.request,ssl,sys,time
sys.stdout.reconfigure(encoding='utf-8')
payload=json.load(open("enter_payload.json"))
url=payload["url_ok"]; hdr=payload["headers"]
# 新号44bc 的 cookie 双写
tok="44bcfcb3aa31a2c99a2b1c976895f865"
H={
  "Host":"webcast3-normal-c-lf.amemv.com",
  "User-Agent":"com.ss.android.ugc.aweme/380501 (Linux; U; Android 11; zh_CN; Redmi Note 8 Pro; Build/RP1A.200720.011; Cronet/TTNetVersion:ee90cd95 2025-11-03 QuicVersion:7345799a 2025-10-21)",
  "Content-Type":"application/json; charset=utf-8",
  "Accept-Encoding":"gzip",
  "Cookie":"sessionid="+tok+"; sessionid_ss="+tok,
  "X-Tt-Token":tok,
}
# 放七神签名头
for k,v in hdr.items():
    H[k]=v
body=json.dumps({"room_id":"7681557748110347043"}).encode()
print("=== 打入场 POST (带七神签名头+新号44bc) ===")
print("URL:", url[:110]+"...")
print("七神头:", list(hdr.keys()))
req=urllib.request.Request(url, data=body, headers=H, method="POST")
ctx=ssl.create_default_context()
try:
    resp=urllib.request.urlopen(req, timeout=15, context=ctx)
    raw=resp.read().decode("utf-8","ignore")
    print("HTTP", resp.status)
    print("返回:", raw[:800])
except urllib.error.HTTPError as e:
    print("HTTPError", e.code)
    print("返回:", e.read().decode("utf-8","ignore")[:800])
except Exception as e:
    print("异常:", type(e).__name__, e)
