from handoff.ui.console import show_confirm
import time

def flush_typeahead() -> None:
    """Drop keys pressed before the prompt appeared, so they cannot answer it."""
    try:
        import msvcrt
    except ImportError:  # not Windows
        return
    while msvcrt.kbhit():
        msvcrt.getwch()


def confirm(name: str, args: dict, preview: str | None = None) -> bool | str:
    show_confirm(name, args, preview)

    while True:
        
        flush_typeahead()
        answer = input("Do you want to proceed? [yes(y)/no(n)/text...] : ").strip()
        time.sleep(1)

        if answer.lower() == "":
            continue
        elif answer.lower() in ("yes", "y"):
            return True
        elif answer.lower() in ("no", "n"):
            return False
        else:
            return answer
