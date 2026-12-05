import polars as pl

TYPE_CHOICES = ["Text", "Integer", "Decimal", "Date", "Datetime"]
MAX_CATEGORICAL = 100   # a text column with more distinct values than this is skipped


def dtype_label(dt) -> str:
    if dt == pl.Utf8:
        return "Text"
    if dt.is_integer():
        return "Integer"
    if dt.is_numeric():
        return "Decimal"
    if dt == pl.Date:
        return "Date"
    if dt == pl.Datetime:
        return "Datetime"
    if dt == pl.Boolean:
        return "Boolean"
    return "Other"


def kind_of(label: str) -> str:
    if label in ("Integer", "Decimal"):
        return "numeric"
    if label in ("Date", "Datetime"):
        return "date"
    return "categorical"

_TZ_SUFFIX = r"(\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)\s*(?:Z|[+-]\d{2}:?\d{2})$"

def _cast(col: str, label: str, current) -> pl.Expr:
    e = pl.col(col)
    is_text = current == pl.Utf8
    if is_text:
        e = e.str.strip_chars()
    if label == "Text":
        return pl.col(col).cast(pl.Utf8)
    if label == "Integer":
        if is_text:
            e = e.cast(pl.Float64, strict=False)
        return e.cast(pl.Int64, strict=False)
    if label == "Decimal":
        return e.cast(pl.Float64, strict=False)
    if label == "Date":
        if is_text:
            return (
                e.str.replace(_TZ_SUFFIX, "${1}")
                .str.to_datetime(strict=False)
                .dt.date()
            )
        return e.cast(pl.Date, strict=False)
    if label == "Datetime":
        if is_text:
            return e.str.replace(_TZ_SUFFIX, "${1}").str.to_datetime(strict=False)
        return e.cast(pl.Datetime, strict=False)


class Dataset:
    type_choices = TYPE_CHOICES

    def __init__(self, lf: pl.LazyFrame):
        self.raw = lf
        self._original = dict(lf.collect_schema().items())
        self.types = {c: dtype_label(t) for c, t in self._original.items()}
        self._overrides: dict[str, str] = {}
        self._lf = lf

    # ---- types -------------------------------------------------------
    def columns(self) -> list[str]:
        return list(self._original)

    def set_type(self, col: str, label: str) -> None:
        if label == dtype_label(self._original[col]):
            self._overrides.pop(col, None)
        else:
            self._overrides[col] = label
        self.types[col] = label
        self._lf = self.raw.with_columns(
            [_cast(c, l, self._original[c]) for c, l in self._overrides.items()]
        )

    # ---- previews ----------------------------------------------------
    def previews(self, n_rows: int = 100) -> dict[str, pl.DataFrame]:
        lf = self._lf
        stats = (
            lf.describe(percentiles=None)
            .filter(pl.col("statistic") != "std")
            .select(pl.all().cast(pl.Utf8))
        )
        n_unique = lf.select(
            pl.lit("Nbr of unique values").alias("statistic"),
            pl.all().n_unique().cast(pl.Utf8),
        ).collect()
        return {
            "header": lf.head(n_rows).collect(),
            "Nbr of unique values": pl.concat([stats, n_unique]),
        }

    # ---- what the filter page needs ---------------------------------
    def profile(self, cols: list[str]) -> dict[str, dict]:
        """Per column: {'kind': 'categorical', 'values': [...]}
                       {'kind': 'numeric'|'date', 'label': ..., 'min': ..., 'max': ...}
                       {'kind': 'skipped', 'reason': ...}"""
        lf = self._lf
        out: dict[str, dict] = {}
        cat = [c for c in cols if kind_of(self.types[c]) == "categorical"]
        rng = [c for c in cols if kind_of(self.types[c]) != "categorical"]

        if cat:
            res = lf.select([
                pl.col(c).drop_nulls().unique().head(MAX_CATEGORICAL + 1)
                .sort().cast(pl.Utf8).implode().alias(c)
                for c in cat
            ]).collect()
            for c in cat:
                vals = res[c][0].to_list()
                if not vals:
                    out[c] = {"kind": "skipped", "reason": "no values"}
                elif len(vals) > MAX_CATEGORICAL:
                    out[c] = {"kind": "skipped",
                              "reason": f"more than {MAX_CATEGORICAL} distinct values; "
                                        "if it is really numeric or a date, change its type"}
                else:
                    out[c] = {"kind": "categorical", "values": vals}

        if rng:
            res = lf.select(
                [pl.col(c).min().alias(f"min:{c}") for c in rng]
                + [pl.col(c).max().alias(f"max:{c}") for c in rng]
            ).collect()
            for c in rng:
                lo, hi = res[f"min:{c}"][0], res[f"max:{c}"][0]
                if lo is None or hi is None:
                    out[c] = {"kind": "skipped",
                              "reason": "no valid values; the type conversion may have failed"}
                else:
                    out[c] = {"kind": kind_of(self.types[c]), "label": self.types[c],
                              "min": lo, "max": hi}
        return out

    # ---- filtering / export -----------------------------------------
    def filtered(self, cols: list[str], filters: dict[str, dict]) -> pl.LazyFrame:
        lf = self._lf
        for c, f in filters.items():
            if f["kind"] == "values" and f["values"]:
                lf = lf.filter(pl.col(c).cast(pl.Utf8).is_in(f["values"]))
            elif f["kind"] == "range":
                if f.get("min") is not None:
                    lf = lf.filter(pl.col(c) >= f["min"])
                if f.get("max") is not None:
                    lf = lf.filter(pl.col(c) <= f["max"])
        return lf.select(cols)

    def export_excel(self, cols: list[str], filters: dict[str, dict], path: str) -> int:
        out = self.filtered(cols, filters).collect()
        out.write_excel(path)
        return out.height