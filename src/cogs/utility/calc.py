from __future__ import annotations

import ast
import math
import operator
from typing import Any

from discord.ext import commands

from src.constants.emojis import MESSAGE_EMOJIS
from src.core.checks.cooldown import hybrid_cooldown
from src.core.checks.permissions import require_permissions
from src.core.embed.factory import request_embed
from src.core.utils.send import send_msg

_MAX_RESULT_LEN = 200
_MAX_EXPR_LEN   = 300

_OPS: dict[type, Any] = {
    ast.Add:      operator.add,
    ast.Sub:      operator.sub,
    ast.Mult:     operator.mul,
    ast.Div:      operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod:      operator.mod,
    ast.Pow:      operator.pow,
    ast.USub:     operator.neg,
    ast.UAdd:     operator.pos,
}

_SAFE_NAMES: dict[str, Any] = {
    "pi":    math.pi,
    "e":     math.e,
    "tau":   math.tau,
    "inf":   math.inf,
    "sqrt":  math.sqrt,
    "abs":   abs,
    "round": round,
    "floor": math.floor,
    "ceil":  math.ceil,
    "log":   math.log,
    "log2":  math.log2,
    "log10": math.log10,
    "sin":   math.sin,
    "cos":   math.cos,
    "tan":   math.tan,
    "asin":  math.asin,
    "acos":  math.acos,
    "atan":  math.atan,
    "atan2": math.atan2,
    "exp":   math.exp,
    "factorial": math.factorial,
    "gcd":   math.gcd,
    "lcm":   math.lcm,
    "min":   min,
    "max":   max,
    "sum":   sum,
}


class UnsafeExpressionError(ValueError):
    """Raised when expression contains disallowed nodes."""


def _eval_node(node: ast.AST) -> Any:
    match node:
        case ast.Expression(body=body):
            return _eval_node(body)
        case ast.Constant(value=v) if isinstance(v, int | float | complex):
            return v
        case ast.BinOp(left=left, op=op, right=right):
            fn = _OPS.get(type(op))
            if fn is None:
                raise UnsafeExpressionError
            return fn(_eval_node(left), _eval_node(right))
        case ast.UnaryOp(op=op, operand=operand):
            fn = _OPS.get(type(op))
            if fn is None:
                raise UnsafeExpressionError
            return fn(_eval_node(operand))
        case ast.Call(func=ast.Name(id=name), args=args, keywords=[]):
            fn = _SAFE_NAMES.get(name)
            if fn is None:
                raise UnsafeExpressionError
            return fn(*(_eval_node(a) for a in args))
        case ast.Name(id=name):
            val = _SAFE_NAMES.get(name)
            if val is None:
                raise UnsafeExpressionError
            return val
        case ast.Tuple(elts=elts):
            return tuple(_eval_node(e) for e in elts)
        case ast.List(elts=elts):
            return [_eval_node(e) for e in elts]
        case _:
            raise UnsafeExpressionError


def safe_eval(expr: str) -> Any:
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpressionError from exc
    return _eval_node(tree)


def _format_result(result: Any) -> str:
    if isinstance(result, float):
        if result == int(result) and abs(result) < 1e15:
            return str(int(result))
        return f"{result:.10g}"
    return str(result)


class Calc(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.hybrid_command(
        name="calc",
        description="Evaluate a math expression",
        aliases=["math", "calculate", "evaluate"],
        ignore_extra=False,
    )
    @require_permissions()
    @hybrid_cooldown(1, 3)
    async def calc(self, ctx: commands.Context, *, expression: str) -> None:
        if len(expression) > _MAX_EXPR_LEN:
            embed = request_embed(
                ctx=ctx,
                title="Expression Too Long",
                description=f"{MESSAGE_EMOJIS.failed} Expression must be under {_MAX_EXPR_LEN} characters.",
            )
            await send_msg(ctx, embed=embed)
            return

        try:
            result = safe_eval(expression)
        except UnsafeExpressionError:
            embed = request_embed(
                ctx=ctx,
                title="Invalid Expression",
                description=(
                    f"{MESSAGE_EMOJIS.failed} Could not evaluate that expression.\n\n"
                    "**Supported:** `+ - * / // % **` - `sin cos tan sqrt log abs round floor ceil factorial gcd lcm min max sum`\n"
                    "**Constants:** `pi e tau inf`"
                ),
            )
            await send_msg(ctx, embed=embed)
            return
        except (ZeroDivisionError, ValueError, OverflowError) as exc:
            embed = request_embed(ctx=ctx, title="Math Error", description=f"{MESSAGE_EMOJIS.failed} `{exc}`")
            await send_msg(ctx, embed=embed)
            return

        result_str = _format_result(result)
        if len(result_str) > _MAX_RESULT_LEN:
            result_str = result_str[:_MAX_RESULT_LEN] + "…"

        embed = request_embed(
            ctx=ctx,
            title=f"{MESSAGE_EMOJIS.success} Calculator",
            description=f"```\n{expression}\n```\n= **{result_str}**",
        )
        await send_msg(ctx, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Calc(bot))
