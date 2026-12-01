"""Parquet IO through DuckDB; no extra Arrow runtime required."""
import duckdb
import pandas as pd


def read_parquet(path):
    with duckdb.connect() as db:
        return db.execute('SELECT * FROM read_parquet(?)',[str(path)]).fetchdf()


def write_parquet(frame,path):
    frame=frame.copy()
    for column in frame:
        if isinstance(frame[column].dtype,pd.StringDtype):
            frame[column]=frame[column].astype(object)
    with duckdb.connect() as db:
        db.register('output_frame',frame)
        # DuckDB COPY destination cannot be parameterized on all supported versions.
        destination=str(path).replace("'","''")
        db.execute(f"COPY output_frame TO '{destination}' (FORMAT PARQUET)")
