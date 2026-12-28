from handoff.contract import ToolSpec, Result
from handoff.helper_func import blocked_message, shorten_repr, truncate
from time import perf_counter
import logging

logger = logging.getLogger(__name__)

def one_line(value) -> str:
    """Keep one log event on one line, and short."""
    return truncate(" ".join(str(value).split()), 300)

def execute(spec: ToolSpec, args: dict, confirm=None) -> Result:

    shown = shorten_repr(args, 100)
    try:
        if spec.risky:
            if confirm is None:
                logger.error(f"REQUIRES CONFIRMATION: {spec.name} `confirm` function not provided.")
                return Result(ok=False, error=f"Tool {spec.name} is risky and requires confirmation.")
            try:
                answer = confirm(spec.name, args, spec.preview(args) if spec.preview else None)
            except Exception as e:
                logger.warning(f"CONFIRMATION ERROR: {spec.name} args={shown} error={one_line(e)}")
                return Result(ok=False, error=f"Tool {spec.name} confirmation failed: {e}")
            if answer is not True:
                logger.info(f"BLOCKED: {spec.name} args={shown}")

                return Result(ok=False, error=blocked_message(spec.name, answer))

        start_time = perf_counter()
        try:
            result = spec.run(**args)
            if result.ok:
                logger.info(f"SUCCESS: {spec.name} - {perf_counter() - start_time:.4f}s args={shown}")
            elif not result.ok:
                logger.warning(f"FAILURE: {spec.name} - {perf_counter() - start_time:.4f}s args={shown} error={one_line(result.error)}")
            return result
        finally:
            end_time = perf_counter()
    except Exception as e:
        result = Result(ok=False, error=f"{type(e).__name__}: {str(e)}")
        logger.warning(f"FAILURE: {spec.name} - {end_time - start_time:.4f}s args={shown} error={one_line(result.error)}")
        return result
