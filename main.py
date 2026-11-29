import polars as pl
from Data import load_lazy, unique_values, unique_values_table
from UI import select_file, explore


def main():
    file_path = select_file()
    if not file_path:
        return

    df = load_lazy(file_path)

    n_unique_row = df.select(
        pl.lit("Nbr of unique values").alias("statistic"),
        pl.all().n_unique().cast(pl.Float64),
        
    )
    columns = df.collect_schema().names()

    selected, choices = explore(
        {
            "header": df.head(10).collect(),
            "Nbr of unique values": pl.concat(
                [df.describe(percentiles=None).filter(pl.col("statistic") != "std"), n_unique_row],
                how="diagonal_relaxed",
            ),
            "Unique values" : unique_values_table(df, columns)
        },
        select_from="header",
        get_options=lambda cols: unique_values(df, cols),
    )
    if not selected:
        return

    print(selected)   # e.g. ['contract', 'churn']
    print(choices)   # e.g. {'contract': ['One year', 'Two year'], 'churn': []}

    filtered = df
    for col, values in choices.items():
        if values:
            filtered = filtered.filter(pl.col(col).cast(pl.Utf8).is_in(values))


if __name__ == "__main__":
    main()