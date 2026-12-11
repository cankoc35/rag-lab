"""Compute token usage and API cost from saved model calls."""

from decimal import Decimal


PRICE_BUCKETS = ("normal", "cached", "write_30m", "write_12h", "output")


def priced_tokens(usage: dict) -> dict:
    """Split Responses usage into nonoverlapping pricing buckets."""
    details = usage.get("input_tokens_details") or {}
    cached = details.get("cached_tokens", 0)
    writes = details.get("cache_write_tokens", 0)
    ttl = details.get("cache_write_tokens_details") or {}
    write_12h = ttl.get("ttl_12h_tokens", 0)
    return {
        "normal": usage["input_tokens"] - cached - writes,
        "cached": cached,
        "write_30m": writes - write_12h,
        "write_12h": write_12h,
        "output": usage["output_tokens"],
    }


def summarize_calls(calls: list[dict], prices: dict[str, Decimal]) -> dict:
    """Price recorded token buckets using the rates saved with the run."""
    counts = dict.fromkeys(PRICE_BUCKETS, 0)
    usage_complete = True
    for call in calls:
        usage = call["usage"]
        if usage is None:
            usage_complete = False
            continue
        tokens = call["priced_tokens"]
        if (tokens.keys() != counts.keys()
                or any(type(count) is not int or count < 0 for count in tokens.values())
                or sum(tokens.values()) != usage["total_tokens"]):
            raise ValueError("Priced tokens must match recorded model usage.")
        for bucket, count in tokens.items():
            counts[bucket] += count

    total = sum(counts.values())
    cost = sum(count * prices[bucket] for bucket, count in counts.items())
    uncached = (total - counts["output"]) * prices["normal"] + counts["output"] * prices["output"]
    return {
        "model_requests": len(calls),
        "total_tokens": total,
        "usage_complete": usage_complete,
        "estimate_usd": str(cost / 1_000_000) if usage_complete else None,
        "uncached_estimate_usd": str(uncached / 1_000_000) if usage_complete else None,
    }
