import pandas as pd
import requests
from bs4 import BeautifulSoup

def clean_revenue_df(df):
    """Standardize revenue DataFrame columns and types."""
    # Ensure standard columns
    if 'Date' not in df.columns:
        # Some tables use 'Quarter' or 'Year'
        for cand in ['Quarter', 'Year', 'date']:
            if cand in df.columns:
                df = df.rename(columns={cand: 'Date'})
                break

    if 'Revenue' not in df.columns:
        # Try to locate a revenue-like column
        for cand in df.columns:
            if 'Revenue' in str(cand):
                df = df.rename(columns={cand: 'Revenue'})
                break

    # Drop rows with missing values in expected columns
    df = df[['Date','Revenue']].dropna()

    # Normalize revenue values like '$24,320' -> 24320, '$24.3B' -> 24300000000
    def _to_number(x):
        if pd.isna(x):
            return pd.NA
        s = str(x).strip()
        if s == '' or s.lower() == 'nan':
            return pd.NA
        # Remove $ and commas
        s2 = s.replace('$','').replace(',','').strip()
        # Handle suffixes
        mult = 1
        if s2.endswith('B') or s2.endswith('b'):
            mult = 1_000_000_000
            s2 = s2[:-1]
        elif s2.endswith('M') or s2.endswith('m'):
            mult = 1_000_000
            s2 = s2[:-1]
        try:
            val = float(s2) * mult
            return val
        except:
            return pd.NA

    df['Revenue'] = df['Revenue'].apply(_to_number)
    df = df.dropna(subset=['Revenue'])
    # Ensure Date is datetime
    df['Date'] = pd.to_datetime(df['Date'])
    # Sort by date ascending
    df = df.sort_values('Date').reset_index(drop=True)
    return df

def extract_macrotrends_revenue(url, match='Quarterly Revenue'):
    """Extract revenue table from Macrotrends page using pandas.read_html.
    Returns a cleaned DataFrame with columns ['Date','Revenue'].
    """
    # Many times Macrotrends tables load server-side; read_html usually works.
    # We try a few patterns to be robust.
    tables = pd.read_html(url, flavor='bs4')
    # Prefer tables whose header contains 'Revenue'
    candidate_dfs = []
    for t in tables:
        cols = [str(c) for c in t.columns]
        if any('Revenue' in c for c in cols) and any('Date' in c or 'Quarter' in c or 'Year' in c for c in cols):
            candidate_dfs.append(t)
    if not candidate_dfs:
        # fallback: first table
        candidate_dfs = tables[:1]

    # The first is usually the quarterly revenue
    df = candidate_dfs[0].copy()
    df = clean_revenue_df(df)
    return df
