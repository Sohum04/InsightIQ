"""Read-only summaries of imported frames, independent of the preview limits."""
from bisect import bisect_right
import re
from collections import Counter
from datetime import datetime
from decimal import Decimal, localcontext
from statistics import median
from typing import Literal

import pandas as pd
from pydantic import BaseModel


class Bucket(BaseModel):
    label: str
    count: int


class Column(BaseModel):
    name: str
    kind: Literal["empty", "text", "boolean", "datetime", "number"]
    missing: int
    distinct: int
    distribution: list[Bucket] = []
    summary: dict[str, str] = {}


class Profile(BaseModel):
    rows: int
    missing: int
    duplicate_rows: int
    columns: list[Column]


# Keep padded numbers, long account numbers and mixed-format values as text.
NUMBER = re.compile(r"[+-]?(?:(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{0,15})?|\.[0-9]{1,15})(?:[eE][+-]?[0-9]{1,2})?")
IDENTIFIER = re.compile(r"(?:^|[ _-])(?:id|zip|postcode|code)$", re.I)
ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?)?")


def frequencies(counts):
    return [Bucket(label=str(value)[:100], count=n) for value, n in counts.most_common(5)]


def display(value):
    with localcontext() as ctx:
        ctx.prec = 30
        return format(value.normalize(), "f") if value else "0"


def numeric(name, values, missing):
    numbers = [Decimal(v) for v in values]
    counts = Counter(numbers)
    low, high = min(numbers), max(numbers)
    mean = sum(numbers) / len(numbers)
    summary = {
        "Minimum": display(low), "Median": display(median(numbers)),
        "Mean": format(mean, ".12g"), "Maximum": display(high),
    }
    if len(numbers) > 1:
        variance = sum((v - mean) ** 2 for v in numbers) / (len(numbers) - 1)
        summary["Sample SD"] = format(variance.sqrt(), ".12g")
    if len(counts) <= 5:
        buckets = [Bucket(label=display(v), count=counts[v]) for v in sorted(counts)]
    else:
        # Half-open intervals, with the maximum included in the last bin.
        width = (high - low) / 5
        edges = [low + i * width for i in range(5)] + [high]

        bins = Counter(min(bisect_right(edges, v) - 1, 4) for v in numbers)
        buckets = [
            Bucket(label=f"[{display(edges[i])}, {display(edges[i+1])}{']' if i == 4 else ')'}",
                   count=bins[i]) for i in range(5)
        ]
    return Column(name=name, kind="number", missing=missing, distinct=len(counts),
                  summary=summary, distribution=buckets)


def describe(name, series):
    values = [v for v in series if v]
    missing = len(series) - len(values)
    if not values:
        return Column(name=name, kind="empty", missing=missing, distinct=0)
    kind = "text"
    summary = {}
    if all(v.lower() in ("true", "false") for v in values):
        kind = "boolean"
        values = [v.lower() for v in values]
    elif not IDENTIFIER.search(name) and all(NUMBER.fullmatch(v) for v in values):
        with localcontext() as ctx:
            ctx.prec = 48
            return numeric(name, values, missing)
    elif all(ISO.fullmatch(v) for v in values):
        try:
            dates = [datetime.fromisoformat(v) for v in values]
        except ValueError:
            pass  # An invalid date makes the entire column text.
        else:
            kind = "datetime"
            values = [v.isoformat(" ").removesuffix(" 00:00:00") for v in dates]
            summary = {"Earliest": min(values), "Latest": max(values)}
    counts = Counter(values)
    return Column(name=name, kind=kind, missing=missing, distinct=len(counts),
                  summary=summary, distribution=frequencies(counts))


def profile_frame(frame: pd.DataFrame) -> Profile:
    clean = frame.astype("string").fillna("").apply(lambda s: s.str.strip())
    columns = [describe(name, series) for name, series in clean.items()]
    return Profile(rows=len(frame), missing=sum(c.missing for c in columns),
                   duplicate_rows=int(clean.duplicated().sum()), columns=columns)
