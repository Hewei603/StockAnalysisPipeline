"""Manual broker: converts RiskAdjustedTradePlan to plain-language instructions.

Does not place orders. MVP only.
"""
from __future__ import annotations

from src.schemas import RiskAdjustedTradePlan


def format_manual_instructions(plans: list[RiskAdjustedTradePlan]) -> str:
    """Return human-readable manual trading instructions for review.

    These are informational only. No orders are placed.
    """
    lines = [
        "=" * 60,
        "【人工操作参考】— 仅供阅读，MVP 不执行任何真实交易",
        "=" * 60,
        "",
    ]
    for plan in plans:
        lines += [
            f"股票: {plan.ticker}",
            f"  AI建议: {plan.original_action.value}",
            f"  风控后: {plan.final_action.value}",
            f"  原始金额: ${plan.original_notional:,.0f}",
            f"  风控金额: ${plan.risk_adjusted_notional:,.0f}",
            f"  可执行: {plan.executable} (MVP阶段始终为False)",
            f"  需人工确认: {plan.requires_human_approval}",
        ]
        if plan.hard_blocks:
            lines.append(f"  硬性拦截: {', '.join(plan.hard_blocks)}")
        lines.append("")
    lines += [
        "本输出不构成投资建议。",
        "真实交易需在实盘启用后由人工确认。",
    ]
    return "\n".join(lines)
