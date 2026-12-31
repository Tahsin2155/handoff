def shorten_repr(content, n:int = 200):
    """Return a shortened representation of the value if it's too long."""
    value_str = repr(content)
    if len(str(content)) < n*2:
        return value_str
    else:
        return f"{value_str[:n-1]}... ({len(str(content))} characters total) ...{value_str[-n:]}"

def truncate(text:str, limit:int = 8000) -> str:
    """Return a truncated version of the text if it's too long."""
    if (txt_len:=len(text)) <= limit:
        return text
    else:
        return f"{text[:int(limit*0.7)]}... ({txt_len - limit} characters cut from the middle) ...{text[-int(limit*0.3):]}"

def timeout_clamp(timeout: float) -> float:
    timeout = float(timeout)
    if timeout >= 60.0:
        timeout = 60.0
    elif timeout <= 5.0:
        timeout = 5.0
    return timeout

def blocked_message(what: str, answer) -> str:
    message = f"Tool `{what}` was blocked by the user."
    if isinstance(answer, str):
        message += f" User said: {answer}"
    return message
