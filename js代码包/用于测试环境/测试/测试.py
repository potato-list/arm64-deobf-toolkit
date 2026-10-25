import requests
import json
import re
import subprocess
import time
import random
import string
from functools import partial
while True:
    subprocess.Popen = partial(subprocess.Popen,
                               encoding="utf-8",
                               errors="ignore")

    result = subprocess.run(["node", 'D:\\爬虫核心代码包（新版）\\js代码包\\用于测试环境\\测试\\env.js'], capture_output=True, text=True)
    match = re.search(r'###(.*?)###', result.stdout).group(1)
    headers = {
        "accept": "*/*",
        "accept-language": "zh-CN,zh;q=0.9",
        "bx-pp": "78623a35346439343964356639616230313135353839383435356638393038343738353a307c307c617c313735393032373932363731347c6d64357c7177656173647a7863677c317c317c317c6756566542676377716b446f454e4e537c303a6756566542676377716b446f454e4e533a303a6562623833383766336535663062636531663335346366386365636634303836636336663636656533666233663836323335656632346531346236623535643238356632653737613632653930373638353638346662613634393564333536623a307c5557684c4457314f51416764564655475131644b48564a5941455245513173575430784f4a77416e516e554e45327057416e59425130564341416f6543696f476252524446776f72554551595541746357536b414141414a525567505546734b476b354b44556f4663514d4a516b4a6642787061436c4e6b5a316762554555595a514e2b4142314e546b4d46546d4978533346585567564e4d42517747674e45483035665451596953467858435542574642496442464e5a424578464131464d534230424830674153314253536c4a484456417a41513845525539504145745144516835556b744c4356424b5a52316a52553964435842585a774646486c645a7c6e756c6c",
        "bx_et": 'gtptfFXGW20GnwvOxhlnn-5GJAihWvxwJF-7nZbgGeLpzUembCYD99sRfr1j7OvvJeTkiCfcCytCDG_b1tw_Rys5msTcohmYbpL8nR0Z_nwAntgorYDkbhWVh4xG8-RL_GSmnis1GOWQjxRbJYDkbhrGf0xIKK0oYK_TG-Tf1JwC8iq1htTfR6s5qP6XlENIdiI4l-wfG9id0w_fhtTXADIcRZGWQfQLfMev1R_fV6yg6EqHd84lPh_6jhvBtzboUwebhNIO65x1J-wXpIeerJbsakbVIN-dXEkzQO1vGdXBC2MfFQ8pH_6-ic56DBLVIpib1aOMS996wowXvOQdiGC3W2QWQH9Pd6DS2H9eShJpmoMfxUbBbd6xF0WOCN6dYK0UCZdBGdfN3PgAupKBCIIzBLv8byaPyiVtvDF4g1sU9wyXnz8f5gjdrcITgS5fYMQovDF4g1sFvamTWSPVGM5..',
        "priority": "u=1, i",
        "referer": "https://login.taobao.com//havanaone/loginLegacy/password/login.do/_____tmd_____/punish?x5secdata=xg2c451baf75a32295ja2384a93a9d74278e1c26c7332f69ad7c1759027926a-717315356a-176373921abaac3dk4189137745jcappuzzle33b997a8daadb27e066f24a96529a8a7327__bx__login.taobao.com:443/havanaone/loginLegacy/password/login.do&x5step=2&action=captchacappuzzle&pureCaptcha=true",
        "sec-ch-ua": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Microsoft Edge\";v=\"140\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36 Edg/140.0.0.0"
    }
    cookies = {
        "thw": "cn",
        "arms_uid": "b71585b6-f0e3-49e4-9eb9-f3b582e69fea",
        "wk_cookie2": "12b6dc5d1055a8599d30f1d5fc95545d",
        "wk_unb": "Vy0bQrl09E4jhQ%3D%3D",
        "mt": "ci=0_0",
        "aui": "4189137745",
        "cookie2": "11772e1ca939ab2ed6265b95dfed1677",
        "t": "f00ae654e73faa653e7957ad49d122a7",
        "_tb_token_": "5ee853a1583ba",
        "xlly_s": "1",
        "mtop_partitioned_detect": "1",
        "_m_h5_tk": "aaf9f3830770e47310fd725208f95a08_1759030540961",
        "_m_h5_tk_enc": "b0b31c4d0ca339401c0a7c2d191b0ea2",
        "sca": "2d401059",
        "XSRF-TOKEN": "e6e6fd71-b4ad-4642-99d9-565ba148bed5",
        "_samesite_flag_": "true",
        "sgcookie": "E100R60uSiDUhcaCkA3hT0dFzUVAB1tU8ubeAkFVvgj4%2FRB%2Fi5%2Bz6dG16O0i5wQ4909ez14IQTSm1lbHub1thvtoRYZMzGqWw0vmdqYQI%2F3X0Jo%3D",
        "havana_sdkSilent": "1759051796355",
        "sdkSilent": "1759051817269",
        "tracknick": "",
        "isg": "BJKSSCLVLvVa0FKW9geGXCU841h0o5Y9lxjq71zrB8UwbzNpRDGPT84c3cvTHw7V",
        "3PcFlag": "1759027913539",
        "tfstk": "gbbs7c9Z5AD1fpTxGhVEA_NKbTLX1WzzkjOAZs3ZMFLTGt6RCn-v3lXXctWHDN8N_96CIti4ssrGhi6yKEJN7GSbtTWusNowWsLfMsDwQnycdS6dE1-VM-cGxT5-7NrMuqTMoEezUzzzs1YDktwDQjmipQfpMcpTYeB1FhygUzzPsldMu6ePu4AWRddvkCKvBXFBGCTxkhBvpHdJaALAHtppvCASHmn9MvUpKILvHtLYOepHGEpxgtzBTSJ117QFgGjE0W6pdq3ARBeDe1imuB_61h9R6NgxkIA6fLC9dRBHZTxdin_miqtR6gXDwOHThKbC9NIReJowBgOfai1TW2LNS1IJDaemDTT1h3Q9Aj3Rs1pwRBQ8g0vFRdWA5HFrPn8dz3LOYk2w0FO5HNXsGqBRT_7MxZwSpKjwZedfo7nXhnIz34J7FJojO30vOLPQOmmcrrIQBUhKxrt9tBkzOWM6JhdHOKQ4Om3XXBAUTWNICM1.."
    }
    url = "https://login.taobao.com/havanaone/loginLegacy/password/login.do/_____tmd_____/puzzleCaptchaValidate"
    params = {
        "token": "2384a93a9d74278e1c26c7332f69ad7c",
        "appKey": "X82Y__c85884c8686522c71975eedae506f8f0",
        "ua": match,
        "umidToken": "T2gAS6fiFGbNa2Rcw19R1V6Qb9g6O25Y8d1XP8VCCCytd2_OgL99XUPwkSCfwBzXP_c=",
        "encryptToken": "ba924bb8288ff6ff55c7627ca5f2d48e28f8570e12099648c62aaa3dcda7120ef21419aa71e096b53aee00dbc535bb3cb87790a9f29e3b5f8887b55f4721e5f57e2acacdd6c597f628b8c7302be11aba1a1bfd20828cf76280bd857e7496432f25947d7c1ec6082b0db8d214b360affb47c3fa4bd0b51462963fe2c36f5c7987b2b9b02312789a9139b2336b1ce75205da247d07a80e3deae8a4174c1d371270074e0f17e7c47d495566b0bcdf7a268aff6d839ee9a152078ed63547cadb4cbb3eb2d86b6b1938c87ac75fc0e5ca5cb73f221fd54f7f2837d8cf75238a883a64d056b67015e33bd4d7bb8c7d44f72ce224d8f7c5ed531052265b506eb5f2e6529467e4da1a06b653f0b13bb2617e7cd042578779ea25b5618e939ca15636897e37b05e1878ccd9bed619ff605d16e785d28affe29f7c68069727f3848e255d8d927168954cc81dc6a13500cd53b4175bce95c34b6273ebb0f6c28d47b3bf59a501afa1f7b1ffbbc970486f2384b9719f1b4a1f9e3593096a9c5d824aa96a9cca049c036d44b9b06512639774de2df8b94105bc1f9245deade667e9ee22b8154cfd5e67afd36ec61a557bea4db12df34ec",
        "x5secdata": "xg2c451baf75a32295ja2384a93a9d74278e1c26c7332f69ad7c1759027926a-717315356a-176373921abaac3dk4189137745jcappuzzle33b997a8daadb27e066f24a96529a8a7327__bx__login.taobao.com:443/havanaone/loginLegacy/password/login.do",
        "time": "252",
        "width": "272.0075492858887",
        "per": "0.886",
        "ppt": "1",
        "_rand": "E58IEGnrvXpHAFL0VXlJwCOsxf3St7WfvaB3DcEMta7qNFat5k7uPhRBx-EFRr4Z-gjXW_UYbK-3RHLpOGHS45NLLJ94OPZz-9P8ShonOf5dm4RL",
        "v": "04388057304200913"
    }
    response = requests.get(url, headers=headers, cookies=cookies, params=params)

    print(response.text)
    print(response)
















