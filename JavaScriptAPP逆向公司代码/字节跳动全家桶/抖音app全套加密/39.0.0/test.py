import requests

# 🌟【关键动作】：路径对准 /api/v1/boost/stats，使用 POST
res = requests.post(
    'http://127.0.0.1:5000/api/v1/boost/stats',
    json={"item_id": "7644935096830720633"}
)
print(res.json())

