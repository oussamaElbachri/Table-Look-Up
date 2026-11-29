import polars as pl
from Data import load_lazy, unique_values_table
from UI import select_file, show_dataframes_stacked

def main():
    file_path = select_file()
    if not file_path:
        return

    df = load_lazy(file_path)
    cols = df.collect_schema().names()

    n_unique_row = df.select(
    pl.lit("Number of unique values").alias("statistic"),
    pl.all().n_unique().cast(pl.Float64),
    )


    selected = show_dataframes_stacked(
    {
        "header": df.head(5).collect(),
        "Stats": pl.concat(
            [df.describe(percentiles=None).filter(pl.col("statistic") != "std"), n_unique_row],
            how="diagonal_relaxed",
        ),
        "unique values (if  count of unique) < 5" : unique_values_table(df, cols)
    },
    select_from="header",
    )
    print(selected)
    if not selected:
        return

    

if __name__ == "__main__":
    main()