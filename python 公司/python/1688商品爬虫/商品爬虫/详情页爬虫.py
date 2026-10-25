import requests
import csv
from concurrent.futures import ThreadPoolExecutor
import re


def csv_data(pyth):
    info = []
    with open(pyth, mode='', encoding='', newline='') as f:
        csv_i = csv.reader(f)
        for row in csv_i:
            info.append(row[0])
    return info
def data_result(info):
    headers = {
        "": "tet/html,application/xhtml+xmlapplicton/l;q0.9,image/avif,mae/webp,image/apng,*/q=0.8,aplication/signed-ehange;v=b3;q07",
        "t": "",
        "": "",
        "": "",
        "": "p/s.6",
        "": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Microsoft Edge\";v=\"140\"",
        "ml": "",
        "ca": "\"Windows\"",
        "-": "",
        "tc": "",
        "ces": "",
        "su": "",
        "rade--rquess": "",
        "": "Mozilla/5.0 WindowNT 100 Win64;x64) AppeWebKit/537.36 (KHTML, lik Gecko)Chrome/14.0.0.0 Saari/37.36 Edg/140.0.00"
    }
    cookies = {
        "": "{\"amug_biz\":\"comad\",\"amug_fl_src\":\"sem_ing\",\"creative_r\":\"https%3A%2F%2Fwww.688.com%2Fzw%2Fhamle.html%3Fscene%3D6%2cosite%3Dbngjj_pz%2\",\"creative_tim\":17580064458}",
        "": "17545607467ea86d40417",
        "M": "",
        "mtppaide": "",
        "": "8b49c3317c92cdf720fc3c717529715",
        "": "c953e4a41ca22ba61e",
        "": "",
        "plgihoe_ddo": "%%B8%8%E8B%E6%9%E4%BB%B",
        "Tp": "",
        "Hit": "ap7E6%898%9C",
        "_sr_vlseidaa": "{\"user_line_rack\":true,\"usesion_id\":\"z3fgmzzc7\",\"lst_pag_id\":\"detai168.om%2Fju9ivsxl\"}",
        "": "7",
        "": "fX-lbWc_6WAdrFZXFhUZkshK-2kPfCEO6YMWPaaM-vz-BqujG4P2",
        "": "g4oYR2neuoSgiLWq6052-9AzHxV4gIhJLKp2F0xkbJuHdVwfnnXxeLePEKJ2xhYEdO_iUnbh9UQoE8jPqNfOrLWKTy2jzDZ-pYHn-WwGMOQOW7NSRqWOBNeSW2kSRv7K8i3qXlICcOQOW7-2WxfcBy3sZxcE6euE4D72xGpzXyE4KlqhXGeUX8PiSkjUlrYeoqgXh9zvyE8sVqhXuaJoPiSkjT2kEMTRrQyrUu9P9AyN_B84mZ0DaiTe-lYtqAPSneaobbSQ7kD8ekMEQ3gi7Bk5S378RcTeZ8uIWP_Ym4H3ODQoSzzYS9lgVV0DlnumT8nHzhnb2oDTePmoxwgPV7wnjZ4wkz7EBYENzUtxAicTeiKuPnab8AC1SurTJi_JOTSUWP_5l3GrdGu050c43-2b2lwRj5LuHtIjGmBEcOJ4wDuPfisx_A0ljsACciHtI4jGmBsfDf9irGfDO.",
        "": "52a662e03bec80a84"
    }
    url = f"tps/detl18co/oe/{info}"
    params = {
        "": "a26352.37262.ofer6.525cbcjTPf",
        "": "",
        "": "",
        "": "",
        "": info,
        "": "ca027d70fa832e4e6aef3"
    }
    response = requests.get(url, headers=headers, cookies=cookies, params=params)
    try:
        name = re.search(r'"paname\s*\s*([)', response.text).group(0)
        price = re.search(r'"e\s*\s*()', response.text).group(0)
        print(price)
        print(name)
    except AttributeError:
        print('')




def main():
    i = csv_data('\\爬核代码包（版）\\pyth包\\188品虫\\商品爬\\168爬.csv')
    with ThreadPoolExecutor(max_workers=0) as executor:
        for page in i:
            executor.submit(data_result, page)


if __name__ == '':
    main()




