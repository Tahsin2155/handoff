from handoff.ui.console import show_confirm
import time

def confirm(name: str, args: dict, preview: str | None = None) -> bool | str:
    show_confirm(name, args, preview)

    while True:
        
        answer = input("Do you want to proceed? [yes(y)/no(n)/text...] (default: no): ").strip()
        time.sleep(1)

        if answer.lower() == "":
            continue
        elif answer.lower() in ("yes", "y"):
            return True
        elif answer.lower() in ("no", "n"):
            return False
        else:
            return answer
