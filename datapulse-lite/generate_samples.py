import os
import numpy as np
import pandas as pd

base = os.path.join(os.path.dirname(__file__), "data", "samples")
os.makedirs(base, exist_ok=True)

rng = np.random.default_rng(42)
n = 500

# sample_clean.csv
df_clean = pd.DataFrame({
    "transaction_id": range(1, n + 1),
    "amount": rng.normal(loc=1000.0, scale=150.0, size=n).round(2),
    "category": rng.choice(["Electronics", "Clothing", "Groceries", "Books"], size=n).tolist(),
    "quantity": rng.integers(1, 20, size=n).tolist(),
    "rating": rng.uniform(1.0, 5.0, size=n).round(1),
})
df_clean.to_csv(os.path.join(base, "sample_clean.csv"), index=False)

# sample_dirty.csv — nulls, duplicates, outliers
df_dirty = df_clean.copy()
df_dirty.loc[10:14, "amount"] = None
df_dirty.loc[20, "category"] = None
df_dirty.loc[30, "rating"] = None
df_dirty = pd.concat([df_dirty, df_dirty.iloc[0:15]], ignore_index=True)
df_dirty.loc[5, "amount"] = 99999.0
df_dirty.loc[6, "amount"] = -8000.0
df_dirty.to_csv(os.path.join(base, "sample_dirty.csv"), index=False)

# sample_reference.parquet — baseline (amount ~1000)
df_ref = pd.DataFrame({
    "amount": rng.normal(loc=1000.0, scale=150.0, size=n).round(2),
    "category": rng.choice(["Electronics", "Clothing", "Groceries", "Books"], size=n).tolist(),
    "quantity": rng.integers(1, 20, size=n).tolist(),
})
df_ref.to_parquet(os.path.join(base, "sample_reference.parquet"), index=False, engine="pyarrow")

# sample_current.csv — drifted (amount ~4500, Electronics dominant)
df_cur = pd.DataFrame({
    "amount": rng.normal(loc=4500.0, scale=200.0, size=n).round(2),
    "category": rng.choice(
        ["Electronics", "Clothing", "Groceries", "Books"],
        size=n,
        p=[0.7, 0.1, 0.1, 0.1],
    ).tolist(),
    "quantity": rng.integers(1, 20, size=n).tolist(),
})
df_cur.to_csv(os.path.join(base, "sample_current.csv"), index=False)

print("Sample datasets created:")
for f in sorted(os.listdir(base)):
    print(f"  {f}  ({os.path.getsize(os.path.join(base, f))} bytes)")
