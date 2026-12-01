"""
core/loader.py
Ingest CSV or Parquet files into a Pandas DataFrame.
Returns the DataFrame and a schema dict {column: dtype_string}.
"""
from __future__ import annotations

import io
from typing import Union

import pandas as pd
import pyarrow.parquet as pq


def load(source: Union[str, bytes, io.IOBase], file_format: str) -> tuple[pd.DataFrame, dict[str, str]]:
    """
    Load a dataset from a file path, raw bytes, or file-like object.

    Parameters
    ----------
    source      : file path (str), raw bytes, or file-like object
    file_format : "csv" or "parquet" (case-insensitive)

    Returns
    -------
    (DataFrame, schema)
        schema maps column name → pandas dtype string
    """
    fmt = file_format.lower().strip()

    if fmt == "csv":
        if isinstance(source, bytes):
            source = io.BytesIO(source)
        df = pd.read_csv(source)
    elif fmt == "parquet":
        if isinstance(source, bytes):
            source = io.BytesIO(source)
        table = pq.read_table(source)
        df = table.to_pandas()
    else:
        raise ValueError(f"Unsupported format '{file_format}'. Use 'csv' or 'parquet'.")

    schema = {col: str(df[col].dtype) for col in df.columns}
    return df, schema


def schema_from_df(df: pd.DataFrame) -> dict[str, str]:
    """Return a schema dict from an existing DataFrame."""
    return {col: str(df[col].dtype) for col in df.columns}
