from handoff.contract import ToolSpec, Result

def execute(spec: ToolSpec, args: dict) -> Result:
    try:
        return spec.run(**args)
    except Exception as e:
        return Result(ok=False, error=f"{type(e).__name__}: {str(e)}")
