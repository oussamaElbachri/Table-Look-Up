import polars as pl

def unique_values_table(df: pl.LazyFrame, cols: list[str] = None) -> pl.DataFrame:
    if cols:
        res = df.select(
            [pl.col(c).unique().sort().cast(pl.Utf8).implode() for c in cols]
        ).collect()

        uniques = {c: res[c][0].to_list() for c in cols if len(res[c][0]) < 7}
        
    max_len = min(max([len(v) for v in uniques.values()]), 7)
    padded = {
            c: [(None if x is None else x) for x in v] + [None] * (max_len - len(v))
            for c, v in uniques.items()
        }
    return pl.DataFrame(padded)