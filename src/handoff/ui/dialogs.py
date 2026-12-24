def _shorten_repr(value):
    """Return a shortened representation of the value if it's too long."""
    value_str = repr(value)
    if len(str(value)) < 400:
        return value_str
    else:
        return f"{value_str[:199]}... ({len(str(value))} characters total) ...{value_str[-200:]}"

def confirm(name: str, args: dict, preview: str = None) -> bool:
    if preview is not None:
        print(preview)
    else:
        print(f"Tool {name} is risky and requires confirmation.")
        print(f"Arguments: {"\n".join(f"{k}: {_shorten_repr(v)}" for k, v in args.items())}")
    
    answer = input("Do you want to proceed? [yes(y)/no]: ").strip().lower()
    return answer in ["yes", "y"]
