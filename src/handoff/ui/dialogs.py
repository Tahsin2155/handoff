from handoff.helper_func import shorten_repr
import time

def confirm(name: str, args: dict, preview: str | None = None) -> bool:
    if preview is not None:
        print(preview)
    else:
        print(f"Tool {name} is risky and requires confirmation.")
        args_str = '\n'.join(f'{k}: {shorten_repr(v)}' for k, v in args.items())
        print(f"Arguments: {args_str}")
    
    answer = input("Do you want to proceed? [yes(y)/no]: ").strip().lower()
    time.sleep(1)
    return answer in ["yes", "y"]
