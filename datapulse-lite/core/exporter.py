"""
core/exporter.py
Export a DataFrame to CSV or Parquet.
Optionally drops a list of row indices before export (e.g. outlier rows).
"""
from __future__ import annotations

import io

import pandas as pd


def export(
    df: pd.DataFrame,
    file_format: str,
    drop_indices: list[int] | None = None,
) -> bytes:
    """
    Serialize a DataFrame to bytes in the requested format.

    Parameters
    ----------
    df           : DataFrame to export
    file_format  : "csv" or "parquet"
    drop_indices : optional list of integer row indices to exclude before export

    Returns
    -------
    Raw bytes of the serialized file.
    """
    if drop_indices:
        df = df.drop(index=[i for i in drop_indices if i in df.index])

    fmt = file_format.lower().strip()
    buf = io.BytesIO()

    if fmt == "csv":
        df.to_csv(buf, index=False)
    elif fmt == "parquet":
        df.to_parquet(buf, index=False, engine="pyarrow")
    else:
        raise ValueError(f"Unsupported export format '{file_format}'. Use 'csv' or 'parquet'.")

    return buf.getvalue()
