def shorten_repr(content, n:int = 200):
    """Return a shortened representation of the value if it's too long."""
    value_str = repr(content)
    if len(str(content)) < n*2:
        return value_str
    else:
        return f"{value_str[:n-1]}... ({len(str(content))} characters total) ...{value_str[-n:]}"