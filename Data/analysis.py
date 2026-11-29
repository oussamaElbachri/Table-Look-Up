import polars as pl

def unique_values_table(df: pl.LazyFrame, cols: list[str]) -> pl.DataFrame:
    res = df.select(
        [pl.col(c).unique().sort().cast(pl.Utf8).implode() for c in cols]
    ).collect()

    uniques = {c: res[c][0].to_list() for c in cols}
    max_len = max(len(v) for v in uniques.values())
    padded = {
        c: [("" if x is None else x) for x in v] + [""] * (max_len - len(v))
        for c, v in uniques.items()
    }
    return pl.DataFrame(padded)