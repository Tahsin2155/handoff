def shorten_repr(content):
    """Return a shortened representation of the value if it's too long."""
    value_str = repr(content)
    if len(str(content)) < 400:
        return value_str
    else:
        return f"{value_str[:199]}... ({len(str(content))} characters total) ...{value_str[-200:]}"