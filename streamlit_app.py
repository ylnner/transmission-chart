import streamlit as st
import pandas as pd
import math
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go

# Set the title and favicon that appear in the Browser's tab bar.
st.set_page_config(
    page_title='Transmission dashboard',
    page_icon=':earth_americas:', # This is an emoji shortcode. Could be a URL too.
)

# -----------------------------------------------------------------------------
# Declare some useful functions.
@st.cache_data
def get_transmission_data():
    DATA_FILENAME = Path(__file__).parent/'data/TransmissionStatistics.stats.csv'
    df = pd.read_csv(DATA_FILENAME, skipinitialspace=True)
    # normalize column names
    df = df.rename(columns={c: c.strip() for c in df.columns})
    # ensure numeric
    for col in ['pid','srcId','dstId','srcSat','dstSat','latDev','longDev','satId','elevSat','doppler']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    return df

trans_df = get_transmission_data()
# -----------------------------------------------------------------------------
# Transmission statistics charts
st.header('Transmission Statistics Charts', divider='gray')

if trans_df is None or trans_df.empty:
    st.warning('No transmission data found in data/TransmissionStatistics.stats.csv')
else:
    # Controls
    src_options = sorted(trans_df['srcId'].dropna().unique().astype(int).tolist())
    selected_src = st.multiselect('Filter by `srcId` (select none for all)', src_options, default=src_options[:6])

    elev_min = float(trans_df['elevSat'].min())
    elev_max = float(trans_df['elevSat'].max())
    elev_range = st.slider('Elevation range', min_value=elev_min, max_value=elev_max, value=(elev_min, elev_max))

    # Apply filters
    df = trans_df.copy()
    if selected_src:
        df = df[df['srcId'].isin(selected_src)]
    df = df[(df['elevSat'] >= elev_range[0]) & (df['elevSat'] <= elev_range[1])]

    st.subheader('Geographic positions')
    fig_map = px.scatter_geo(
        df,
        lat='latDev',
        lon='longDev',
        color=df['srcId'].astype(str),
        size='elevSat',
        hover_name='pid',
        hover_data=['srcId','satId','elevSat','doppler'],
        projection='natural earth',
        title='Positions of transmissions (size = elevation)'
    )
    st.plotly_chart(fig_map, use_container_width=True)

    cols = st.columns(2)
    with cols[0]:
        st.subheader('Elevation distribution')
        fig_hist = px.histogram(df, x='elevSat', nbins=40, title='Elevation (elevSat) histogram')
        st.plotly_chart(fig_hist, use_container_width=True)

    with cols[1]:
        st.subheader('Doppler vs Elevation')
        fig_sc = px.scatter(df, x='elevSat', y='doppler', color=df['srcId'].astype(str), size='elevSat', hover_data=['pid'])
        st.plotly_chart(fig_sc, use_container_width=True)

    st.subheader('Per-source stats')
    counts = df['srcId'].value_counts().reset_index()
    counts.columns = ['srcId','count']
    fig_bar = px.bar(counts.sort_values('srcId'), x='srcId', y='count', title='Observations per srcId')
    st.plotly_chart(fig_bar, use_container_width=True)

    st.subheader('Elevation by source')
    fig_box = px.box(df, x=df['srcId'].astype(str), y='elevSat', title='Elevation distribution per srcId')
    st.plotly_chart(fig_box, use_container_width=True)
