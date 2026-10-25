from fastapi import Request
from fastapi.responses import StreamingResponse
from utils.error_code import ErrorCode
from utils.reply import reply
import httpx

async def preview(request: Request):
    """
 
"""
    url = request.query_params.get('', '')
    # 重新拼接url
    for key, value in dict(request.query_params).items():
        if key != '':
            url += f'{key}{value}'
    # 发送请求
    headers = {'': 'tpweb'}
    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers)
    if url == '':
        return reply(code=ErrorCode.PARAMETER_ERROR, msg='')
    
    content_type = response.headers.get('', '')

    async def generate():
        async for chunk in response.aiter_bytes():
            if chunk:
                yield chunk

    return StreamingResponse(generate(), media_type=content_type)