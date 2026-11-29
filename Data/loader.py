from pathlib import Path
import polars as pl

def load_lazy(file_path: str) -> pl.LazyFrame:
    ext = Path(file_path).suffix.lower()
    if ext == ".csv":
        return pl.scan_csv(file_path)
    if ext == ".xlsx":
        return pl.read_excel(file_path).lazy()   # needs fastexcel
    raise ValueError(f"Unsupported file type: {ext}")