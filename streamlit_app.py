import streamlit as st
import pandas as pd
import math
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go

# Set the title and favicon that appear in the Browser's tab bar.
st.set_page_config(
    page_title='GDP dashboard',
    page_icon=':earth_americas:', # This is an emoji shortcode. Could be a URL too.
)

# -----------------------------------------------------------------------------
# Declare some useful functions.

@st.cache_data
def get_gdp_data():
    """Grab GDP data from a CSV file.

    This uses caching to avoid having to read the file every time. If we were
    reading from an HTTP endpoint instead of a file, it's a good idea to set
    a maximum age to the cache with the TTL argument: @st.cache_data(ttl='1d')
    """

    # Instead of a CSV on disk, you could read from an HTTP endpoint here too.
    DATA_FILENAME = Path(__file__).parent/'data/gdp_data.csv'
    raw_gdp_df = pd.read_csv(DATA_FILENAME)

    MIN_YEAR = 1960
    MAX_YEAR = 2022

    # The data above has columns like:
    # - Country Name
    # - Country Code
    # - [Stuff I don't care about]
    # - GDP for 1960
    # - GDP for 1961
    # - GDP for 1962
    # - ...
    # - GDP for 2022
    #
    # ...but I want this instead:
    # - Country Name
    # - Country Code
    # - Year
    # - GDP
    #
    # So let's pivot all those year-columns into two: Year and GDP
    gdp_df = raw_gdp_df.melt(
        ['Country Code'],
        [str(x) for x in range(MIN_YEAR, MAX_YEAR + 1)],
        'Year',
        'GDP',
    )

    # Convert years from string to integers
    gdp_df['Year'] = pd.to_numeric(gdp_df['Year'])

    return gdp_df

gdp_df = get_gdp_data()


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
# Draw the actual page

# Set the title that appears at the top of the page.
'''
# Transmission Statistics Charts

Browse GDP data from the [World Bank Open Data](https://data.worldbank.org/) website. As you'll
notice, the data only goes to 2022 right now, and datapoints for certain years are often missing.
But it's otherwise a great (and did I mention _free_?) source of data.
'''

# Add some spacing
''
''

min_value = gdp_df['Year'].min()
max_value = gdp_df['Year'].max()

from_year, to_year = st.slider(
    'Which years are you interested in?',
    min_value=min_value,
    max_value=max_value,
    value=[min_value, max_value])

countries = gdp_df['Country Code'].unique()

if not len(countries):
    st.warning("Select at least one country")

selected_countries = st.multiselect(
    'Which countries would you like to view?',
    countries,
    ['DEU', 'FRA', 'GBR', 'BRA', 'MEX', 'JPN'])

''
''
''

# Filter the data
filtered_gdp_df = gdp_df[
    (gdp_df['Country Code'].isin(selected_countries))
    & (gdp_df['Year'] <= to_year)
    & (from_year <= gdp_df['Year'])
]

st.header('GDP over time', divider='gray')

''

st.line_chart(
    filtered_gdp_df,
    x='Year',
    y='GDP',
    color='Country Code',
)

''
''


first_year = gdp_df[gdp_df['Year'] == from_year]
last_year = gdp_df[gdp_df['Year'] == to_year]

st.header(f'GDP in {to_year}', divider='gray')

''

cols = st.columns(4)

for i, country in enumerate(selected_countries):
    col = cols[i % len(cols)]

    with col:
        first_gdp = first_year[first_year['Country Code'] == country]['GDP'].iat[0] / 1000000000
        last_gdp = last_year[last_year['Country Code'] == country]['GDP'].iat[0] / 1000000000

        if math.isnan(first_gdp):
            growth = 'n/a'
            delta_color = 'off'
        else:
            growth = f'{last_gdp / first_gdp:,.2f}x'
            delta_color = 'normal'

        st.metric(
            label=f'{country} GDP',
            value=f'{last_gdp:,.0f}B',
            delta=growth,
            delta_color=delta_color
        )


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
