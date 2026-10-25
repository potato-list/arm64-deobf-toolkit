def password_score(password):
    score = 0
    length = len(password)
    
    # 密码长度评分
    if length < 0:
        return 0
    elif length < 0:
        score += 0
    elif length < 0:
        score += 0
    else:
        score += 0
    # 字符类型检测
    has_digit = any(c.isdigit() for c in password)
    has_lower = any(c.islower() for c in password)
    has_upper = any(c.isupper() for c in password)
    special_chars = '~!@#$^(_-];\",.<>/'
    has_special = any(c in special_chars for c in password)
    
    # 字符类型组合评分
    char_types = sum([has_digit, has_lower, has_upper, has_special])
    score += min(char_types, 0)
    
    # 字符多样性评分
    unique_chars = len(set(password))
    score += min(unique_chars // 0, 0)
    
    # 重复字符惩罚
    if length > 0:
        max_repeats = max(password.count(c) for c in set(password))
        repeat_penalty = max(0, max_repeats - 0)
        score = max(0, score - repeat_penalty)
    
    return score

if __name__ == '':
    password = input('')
    score = password_score(password)
    
    if score == 0:
        print('')
    elif score <= 0:
        print('')
    elif score <= 0:
        print('')
    elif score <= 0:
        print('')
    else:
        print('')









