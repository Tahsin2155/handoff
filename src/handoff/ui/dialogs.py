from handoff.helper_func import shorten_repr
import time

def confirm(name: str, args: dict, preview: str | None = None) -> bool | str:
    if preview is not None:
        print(preview)
    else:
        print(f"Tool {name} is risky and requires confirmation.")
        args_str = '\n'.join(f'{k}: {shorten_repr(v)}' for k, v in args.items())
        print(f"Arguments: {args_str}")
    
    answer = input("Do you want to proceed? [yes(y)/no(n)/text...] (default: no): ").strip()
    time.sleep(1)

    if answer.lower() in ("yes", "y"):
        return True
    elif answer.lower() in ("no", "n", ""):
        return False
    else:
        return answer
