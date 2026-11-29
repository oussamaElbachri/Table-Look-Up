import polars as pl

MAX_UNIQUE = 10

def unique_values(df: pl.LazyFrame, cols: list[str], limit: int = MAX_UNIQUE) -> dict[str, list[str]]:
    """Sorted unique values (as text) per column. Columns with more than `limit`
    unique values (ID-like, amounts...) are left out."""
    if not cols:
        return {}

    res = df.select(
        [
            pl.col(c).drop_nulls().unique().head(limit + 1).sort().cast(pl.Utf8).implode()
            for c in cols
        ]
    ).collect()

    out = {}
    for c in cols:
        vals = res[c][0].to_list()
        if len(vals) <= limit:
            out[c] = vals
    return out


def unique_values_table(df: pl.LazyFrame, cols: list[str], limit: int = MAX_UNIQUE) -> pl.DataFrame:
    uniques = unique_values(df, cols, limit)
    if not uniques:
        return pl.DataFrame()

    max_len = max(len(v) for v in uniques.values())
    return pl.DataFrame(
        {c: v + [None] * (max_len - len(v)) for c, v in uniques.items()},
        schema={c: pl.Utf8 for c in uniques},
    )