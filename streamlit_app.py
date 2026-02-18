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
    for col in ['pid','time','srcId','dstId','srcSat','dstSat','latDev','longDev','satId','elevSat','doppler']:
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
    selected_src = st.multiselect('Filter by `srcId` (select none for all)', src_options) #, default=src_options[:6])

    elev_min = float(trans_df['elevSat'].min())
    elev_max = float(trans_df['elevSat'].max())
    elev_range = st.slider('Elevation range', min_value=elev_min, max_value=elev_max, value=(elev_min, elev_max))

    # Apply filters
    df = trans_df.copy()
    if selected_src:
        df = df[df['srcId'].isin(selected_src)]
    df = df[(df['elevSat'] >= elev_range[0]) & (df['elevSat'] <= elev_range[1])]

    df['media_elevSat_srcId'] = df.groupby('srcId')['elevSat'].transform('mean')
    st.subheader('Geographic positions')
    fig_map = px.scatter_geo(
        df,
        lat='latDev',
        lon='longDev',
        color=df['srcId'].astype(str),
        size='media_elevSat_srcId',
        hover_name='srcId',
        hover_data=['srcId'],
        projection='natural earth',
        title='Positions of transmissions (size = mean elevation per srcId)'
    )
    st.plotly_chart(fig_map, use_container_width=True)
    
      
    # cols = st.columns(2)
    # with cols[0]:
    #     st.subheader('Elevation distribution')
    #     fig_hist = px.histogram(df, x='elevSat', nbins=20, title='Elevation (elevSat) histogram')
    #     st.plotly_chart(fig_hist, use_container_width=True)

    # with cols[1]:
    #     st.subheader('Doppler vs Elevation')
    #     fig_sc = px.scatter(df, x='elevSat', y='doppler', color=df['srcId'].astype(str), size='elevSat', hover_data=['pid'])
    #     st.plotly_chart(fig_sc, use_container_width=True)
    
    
    st.subheader('Count by SrcId-Device')
    counts = df['srcId'].value_counts().reset_index()
    counts.columns = ['srcId','count']
    fig_bar = px.bar(counts.sort_values('srcId'), x='srcId', y='count', title='Observations per srcId')
    st.plotly_chart(fig_bar, use_container_width=True)

    st.subheader('Elevation by source')
    fig_box = px.box(df, x=df['srcId'].astype(str), y='elevSat', 
                     title='Elevation distribution per srcId')
    st.plotly_chart(fig_box, use_container_width=True)

    # My additions
    # st.subheader('Transmission position vs satellite elevation')
    # fig_map = px.scatter(df, x='longDev', y='latDev', color='elevSat', 
    #         title='Transmission position vs satellite elevation',
    #         labels={'longDev': 'Longitud', 'latDev': 'Latitud', 'elevSat': 'Elevación (°)'},
    #         color_continuous_scale='Viridis',
    #         hover_data=['srcId', 'satId', 'elevSat'])
    # st.plotly_chart(fig_map, use_container_width=True)

    
    # st.subheader('3D View - Position and elevation')
    # fig_3d = px.scatter_3d(df, x='longDev', y='latDev', z='elevSat', color='elevSat',
    #                    title='3D View - Position and elevation',
    #                    labels={'longDev': 'Longitud', 'latDev': 'Latitud', 'elevSat': 'Elevación (°)'},
    #                    color_continuous_scale='Plasma',
    #                    hover_data=['srcId', 'satId'])
    # st.plotly_chart(fig_3d, use_container_width=True)
    

    st.subheader('Histogram Elevation Distribution Analysis')
    fig_hist = px.histogram(df, x='elevSat', nbins=20, #marginal='rug',
                        title='Elevation Distribution Analysis',
                        labels={'elevSat': 'Elevation of the Satellite(°)'},
                        color_discrete_sequence=['teal'])
    st.plotly_chart(fig_hist, use_container_width=True)

    st.subheader('Doppler Analysis')
    fig1 = px.line(
        df,
        x="time",
        y="doppler",
        color="srcId",
        title="Doppler vs Time by Device",
        labels={
            "time": "Time (s)",
            "doppler": "Doppler (Hz)",
            "srcId": "Device ID"
        }
    )
    st.plotly_chart(fig1, use_container_width=True)

    fig2 = px.scatter(
        df,
        x="elevSat",
        y="doppler",
        #color="satId",
        title="Doppler vs Elevation",
        labels={
            "elevSat": "Elevation (deg)",
            "doppler": "Doppler (Hz)"
        }
    )
    st.plotly_chart(fig2, use_container_width=True)

    fig3 = px.histogram(
        df,
        x="doppler",
        nbins=80,
        title="Global Doppler Distribution",
        labels={
            "doppler": "Doppler (Hz)"
        }
    )
    st.plotly_chart(fig3, use_container_width=True)

    # RANGOS GLOBALES (fijos)
    xmin = df["elevSat"].min()
    xmax = df["elevSat"].max()

    ymin = df["doppler"].min()
    ymax = df["doppler"].max()

    # Padding pequeño (3%)
    xpad = 0.03 * (xmax - xmin)
    ypad = 0.03 * (ymax - ymin)

    fig4 = px.scatter(
        df,
        x="elevSat",
        y="doppler",
        #color="srcId",
        #size=#"elevSat",
        animation_frame="time",
        hover_data=["srcId"],
        title="Doppler vs Elevation (Animated over Time)"
    )
    # Ajuste fino
    fig4.update_layout(
        xaxis=dict(
            range=[xmin - xpad, xmax + xpad],
            fixedrange=True   # evita zoom raro
        ),
        yaxis=dict(
            range=[ymin - ypad, ymax + ypad],
            fixedrange=True
        ),
        plot_bgcolor="white",
        margin=dict(l=40, r=20, t=60, b=40)
    )

    # Grid suave
    fig4.update_xaxes(showgrid=True, gridcolor="lightgray")
    fig4.update_yaxes(showgrid=True, gridcolor="lightgray")

    st.plotly_chart(fig4, use_container_width=True)


    # new_df = df.sort_values("time")
    # new_df["passId"] = (
    #     (new_df["elevSat"] < 3)
    #     .astype(int)
    #     .diff()
    #     .ne(0)
    #     .cumsum()
    # )
    # fig5 = px.scatter(
    #     new_df,
    #     x="elevSat",
    #     y="doppler",
    #     color="passId",
    #     hover_data=["srcId", "time"],
    #     title="Doppler vs Elevation per Pass"
    # )

    # st.plotly_chart(fig5, use_container_width=True)