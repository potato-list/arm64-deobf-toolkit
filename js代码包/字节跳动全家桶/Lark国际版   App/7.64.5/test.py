import zipfile
import xml.etree.ElementTree as ET

def get_apk_version(apk_path):
    with zipfile.ZipFile(apk_path, 'r') as zf:
        manifest = zf.read('AndroidManifest.xml')
    # 简单解析获取版本（极简可用版）
    import re
    versionCode = re.search(b'versionCode="(.*?)"', manifest)
    versionName = re.search(b'versionName="(.*?)"', manifest)
    vc = versionCode.group(1).decode() if versionCode else "未知"
    vn = versionName.group(1).decode() if versionName else "未知"
    print(f"versionCode: {vc}")
    print(f"versionName: {vn}")

if __name__ == "__main__":
    get_apk_version(r"D:\edge下载目录\com.tiktokshop.seller1041.apk")
