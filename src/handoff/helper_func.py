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
        print(txt_len)
        return f"{text[:int(limit*0.7)]}... ({txt_len - limit} characters cut from the middle) ...{text[-int(limit*0.3):]}"
