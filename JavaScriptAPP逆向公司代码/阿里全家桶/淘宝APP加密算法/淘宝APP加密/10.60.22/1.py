import requests

headers = {
    'User-Agent': 'Mozilla/5.0 (Linux; Android 10; SM-G780G Build/QP1A.190711.020) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Mobile Safari/537.36 MTOP/2.0',
    'Content-Type': 'application/json;charset=UTF-8',
    'x-appkey': '21646297',
    'x-app-ver': '10.60.22',
    'x-features': '27',
    'x-t': '1779705502000',
    'x-utdid': 'ahQZPqUYPrMDABxWmWLUH4OH',
    'Cookie': '[NEED_DYNAMIC_COOKIE]',
    'x-mini-wua': 'azYBCM007xAArFZZLIwNIw4XNWVmzFZcUl3HGvHCmXUOyqZPGYjlly66ZnWzsi+A6s7ucLlqhJKl5lIY9Q5yGAfoAMxWVI8sZkxWXF',
    'x-sign': 'JBMlpnkNX7uAQRnt1QDrwaYUlhGeEoUWlxaRFoUchQaXEpEckRWTEZ8dhRWWFZYVlhWWFZYVlhWWFZYGngaWBpYVhRWWFZYGlgaXBpcGlwaXBpcGlwaWBpYGlgaWBpYGlgaWBpYGlgaWBoUXhRWFFYUVlhWWFZYGlhWWFZYGlgaTHJIGlgaFFoUUhRaFFYUV7kfjBpYGhgWGEoYFhhWFFflkwVblZ/dk4mTkEedt0WSbep96lwiWCPlE+QiXA5YDkxL5R/kUkRKLFIsVixWLFYsTixeAFIAVgBSAFIsVixSREp8SlheWHZcDlgOWesJ6kU6fSPYX3nSeU+oR+UP5FosVixGSHIsWlAiXE5Z6lxf5FYsVixSUF/kUlXrnQudk52TnZOdk52TnZOdk52TnZOdk52TnZOdk+RSQepZ6l0f5FYsV+RTFepcSkQOWA5QdgEeWFYBHl0eAEZEdgAiXFpUDlgOeHYAVgBX5FMJ6kheTA5d6l0D5FpQIlRf5F5Z6lgiSepQW+RSREoAIlwuWFZYVgBWAFYAVgBWAFYAVgBWAFYAV+ReSepcIlgiVFosVixSSCJYIlgiWCJQcixX5FpV6lnqUHflkkVLtcJNKm3qUHPlk9GrOYOt10FHob9VzwmSbepUU+WTFdfZk3B3nTfFKm3qVF/lv8Qr1ROpgyWnoUfBvwRibeg==',
    'x-sign-ext-14': 'iW8BNP1LPLeOYwKeXuedy8krgs7zbSzv',
    'x-sgext': 'aWgQf0zD2tXFfnqkqGslvMzLpYTKZumhwP0M5k9b8t49DtEHyHDm2kc04kKexvNBDx9Zsw1BIa65tsYQG9rWgWTaGjUiguAtRZRqvxW2dflZ3Y82EQukGNEIfpwHEKuckdDes4zpBS9GuKOtAp4+a7I+xhcdpq/jKqbfeq7S1+D/eoHkw2AA0WL1JRoFj3E1paQXZ+NiDp5jobjUTEkG8V7nxbF2r+/zXOh65KuOk8t1qnFMRjoYp6Xcz+88P7ebZ0R4ulnhhZ1AkMA==',
    'x-sign-ext-16': 'e.location',
    'x-umt': 'FKr2_QIx6aJIfIVlF26/JT72K+kNLod7OvD80CIaQJGsLGrGIxCH6voX0wJn6W1sc2OYfMlFpZVqUr5FBC9IfCrZklngtpbjvU8BjAL0t72N6K6eP0odB7oDbsie5Vv11/GoN0Lcsa9ykYvxT/mR0XN1uXro3ywrjYqkY3ZGGKWmCq1esUYR/aqJTWSV/M0kKNqKrwP/XsYE2ww3iEyKTTQnjjSAmWG0UyjXjPSpCqnSM0dD/CVPHyGlcGSjbPmPijf2z',
    # 'x-umt': 'FKr2_QIx6aJIfIVlF26/JT72K+kNLod7OvD80CIaQJGsLGrGIxCH6voX0wJn6W1sc2OYfMlFpZVqUr5FBC9IfCrZklngtpbjvU8BjAL0t72N6K6eP0odB7oDbsie5Vv11/GoN0Lcsa9ykYvxT/mR0XN1uXro3ywrjYqkY3ZGGKWmCq1esUYR/aqJTWSV/M0kKNqKrwP/XsYE2ww3iEyKTTQnjjSAmWG0UyjXjPSpCqnSM0dD/CVPHyGlcGSjbPmPijf2z',
}

params = {
    'api': 'mtop.taobao.wireless.home.location',
    'v': '1.0',
    'type': 'original',
    'ttid': '600000@taobao_android_10.60.22',
    'm-pv': '2.0',
    't': '1779705502',
    'deviceId': 'ahQZPqUYPrMDABxWmWLUH4OH',
}

json_data = {
    'source': 'coldStart',
}

response = requests.post(
    'https://guide-acs.m.taobao.com/gw/mtop.taobao.wireless.home.location/1.0',
    params=params,
    headers=headers,
    json=json_data,
)

# Note: json_data will not be serialized by requests
# exactly as it was in the original request.
#data = '{"source":"coldStart"}'
#response = requests.post(
#    'https://guide-acs.m.taobao.com/gw/mtop.taobao.wireless.home.location/1.0',
#    params=params,
#    headers=headers,
#    data=data,
#)
print(response.text)
print(response)