from handoff.contract import ToolSpec, Result

def execute(spec: ToolSpec, args: dict, confirm=None) -> Result:

    try:
        if spec.risky:
            if confirm is None:
                return Result(ok=False, error=f"Tool {spec.name} is risky and requires confirmation.")
            
            answer = confirm(spec.name, args, spec.preview(args) if spec.preview else None)
            if answer is not True:
                return Result(ok=False, error=f"Tool {spec.name} execution blocked by user.")
            
        return spec.run(**args)
    except Exception as e:
        return Result(ok=False, error=f"{type(e).__name__}: {str(e)}")
