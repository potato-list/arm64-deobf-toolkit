from .error_code import ErrorCode

def reply(code: ErrorCode = ErrorCode.OK, msg: str = "", data: dict = None):
    return {
        "": code.value,
        "": msg,
        "": data
    }