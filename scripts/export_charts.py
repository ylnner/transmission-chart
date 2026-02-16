#!/usr/bin/env python3
"""Export transmission charts as PNG files into ./charts

Generates:
 - positions.png (scatter_geo)
 - elev_histogram.png
 - doppler_vs_elev.png
 - counts.png (bar)
 - elev_box.png (box per srcId)

Requires: pandas, plotly, kaleido
"""
import os
from pathlib import Path
import pandas as pd
import plotly.express as px

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / 'data' / 'TransmissionStatistics.stats.csv'
OUT_DIR = ROOT / 'charts'
OUT_DIR.mkdir(parents=True, exist_ok=True)

print(f"Reading {DATA_FILE}")
df = pd.read_csv(DATA_FILE, skipinitialspace=True)
# normalize column names
df = df.rename(columns={c: c.strip() for c in df.columns})
# coerce numerics
for col in ['pid','srcId','dstId','srcSat','dstSat','latDev','longDev','satId','elevSat','doppler']:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

# Drop rows without lat/lon
geo_df = df.dropna(subset=['latDev','longDev'])

print('Generating scatter_geo (positions)')
fig_map = px.scatter_geo(
    geo_df,
    lat='latDev',
    lon='longDev',
    color=geo_df['srcId'].astype('Int64').astype(str),
    size='elevSat',
    hover_name='pid',
    hover_data=['srcId','satId','elevSat','doppler'],
    projection='natural earth',
    title='Positions of transmissions (size = elevation)'
)
fig_map.update_layout(margin=dict(l=0,r=0,t=30,b=0))
out_path = OUT_DIR / 'positions.png'
fig_map.write_image(str(out_path), scale=1)
print('Wrote', out_path)

print('Generating elevation histogram')
fig_hist = px.histogram(df, x='elevSat', nbins=40, title='Elevation (elevSat) histogram')
out_path = OUT_DIR / 'elev_histogram.png'
fig_hist.write_image(str(out_path), scale=1)
print('Wrote', out_path)

print('Generating doppler vs elevation scatter')
fig_sc = px.scatter(df, x='elevSat', y='doppler', color=df['srcId'].astype('Int64').astype(str), size='elevSat', hover_data=['pid'], title='Doppler vs Elevation')
out_path = OUT_DIR / 'doppler_vs_elev.png'
fig_sc.write_image(str(out_path), scale=1)
print('Wrote', out_path)

print('Generating counts per srcId bar')
counts = df['srcId'].value_counts().reset_index()
counts.columns = ['srcId','count']
fig_bar = px.bar(counts.sort_values('srcId'), x='srcId', y='count', title='Observations per srcId')
out_path = OUT_DIR / 'counts.png'
fig_bar.write_image(str(out_path), scale=1)
print('Wrote', out_path)

print('Generating elevation boxplot per srcId')
fig_box = px.box(df, x=df['srcId'].astype('Int64').astype(str), y='elevSat', title='Elevation distribution per srcId')
out_path = OUT_DIR / 'elev_box.png'
fig_box.write_image(str(out_path), scale=1)
print('Wrote', out_path)

print('All charts exported to', OUT_DIR)
