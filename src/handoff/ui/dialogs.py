# from tkinter import Tk, messagebox

# root = Tk()
# root.withdraw()  # Hide the main window

def confirm(name: str, args: dict) -> bool:
    # message = f"Tool `{name}` is risky and requires confirmation. Arguments: \n{args}\n\nDo you want to proceed?"
    # return messagebox.askyesno("Confirmation", message)
    print(f"Tool {name} is risky and requires confirmation. Arguments: \n{args}")
    answer = input("Do you want to proceed? [yes(y)/no]: ").strip().lower()
    return answer in ["yes", "y"]

