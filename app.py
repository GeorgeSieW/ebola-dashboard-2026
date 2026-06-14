import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
from datetime import datetime, timezone, timedelta
from streamlit_autorefresh import st_autorefresh
import folium
import geopandas as gpd
from streamlit_folium import st_folium
from folium.plugins import Fullscreen
from folium.features import DivIcon
import unicodedata
import os
import html
import textwrap


st.set_page_config(
    page_title="Bundibugyo Dashboard",
    page_icon="🦠",
    layout="wide"
)

st_autorefresh(interval=5 * 60 * 1000, key="dashboard_refresh")


SUMMARY_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRTY9jyTeBGTUDJ86vomfjz5aRAppRkmbu40FPV3qPqrCOM81aU_CZh7NVkbV-su6lU2TEcqW89X6EY/pub?gid=0&single=true&output=csv"
REPORT_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRTY9jyTeBGTUDJ86vomfjz5aRAppRkmbu40FPV3qPqrCOM81aU_CZh7NVkbV-su6lU2TEcqW89X6EY/pub?gid=516108311&single=true&output=csv"
ONSET_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRTY9jyTeBGTUDJ86vomfjz5aRAppRkmbu40FPV3qPqrCOM81aU_CZh7NVkbV-su6lU2TEcqW89X6EY/pub?gid=1540296020&single=true&output=csv"
FILTER_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRTY9jyTeBGTUDJ86vomfjz5aRAppRkmbu40FPV3qPqrCOM81aU_CZh7NVkbV-su6lU2TEcqW89X6EY/pub?gid=2112541246&single=true&output=csv"


with open("assets/css/style.css", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


SUMMARY_COLUMNS = [
    "Country",
    "New Cases",
    "New Deaths",
    "Confirmed Cases",
    "Confirmed Deaths",
    "Probable Cases",
    "Probable Deaths",
    "Confirmed & Probable Cases",
    "Confirmed & Probable Deaths",
    "CFR (%)",
    "Recoveries",
    "Health Worker Cases"
]

LOCATION_COLUMNS = ["Country", "Province/Region", "Health Zone / District"]

COUNTRY_COLORS = {
    "Democratic Republic of the Congo": "#155EEF",
    "Uganda": "#159A9C",
}

SERIES_COLORS = {
    "Democratic Republic of the Congo": "#276FD1",
    "Uganda": "#43A047",
}

DEFAULT_COUNTRY_COLORS = [
    "#155EEF", "#159A9C", "#7A3EBA", "#E87500", "#00843D",
    "#C00000", "#0072CE", "#6C757D", "#D33682", "#2AA198"
]

PROVINCE_COLOR = "#F4B183"
AFFECTED_HZ_COLOR = "#C00000"
UNAFFECTED_COLOR = "#F7F7F7"
WATER_COLOR = "#87CEEB"
BOUNDARY_COLOR = "#3A3A3A"


def simplify_geodataframe(gdf, tolerance=0.003):
    gdf = gdf.copy()
    try:
        gdf["geometry"] = gdf.geometry.simplify(tolerance, preserve_topology=True)
    except Exception:
        pass
    return gdf


@st.cache_data(ttl=300)
def load_summary():
    df = pd.read_csv(SUMMARY_URL)
    df.columns = df.columns.str.strip()
    df["Date of report"] = pd.to_datetime(df["Date of report"], errors="coerce")
    return df.dropna(subset=["Date of report"])


@st.cache_data(ttl=300)
def load_report_data():
    df = pd.read_csv(REPORT_URL)
    df.columns = df.columns.str.strip()
    df["Date of report"] = pd.to_datetime(df["Date of report"], errors="coerce")
    df["Cases"] = pd.to_numeric(df["Cases"], errors="coerce").fillna(0)
    df["Deaths"] = pd.to_numeric(df["Deaths"], errors="coerce").fillna(0)
    return df.dropna(subset=["Date of report"])


@st.cache_data(ttl=300)
def load_onset_data():
    df = pd.read_csv(ONSET_URL)
    df.columns = df.columns.str.strip()
    df["Date of Onset"] = pd.to_datetime(df["Date of Onset"], errors="coerce")
    df["Cases"] = pd.to_numeric(df["Cases"], errors="coerce").fillna(0)
    df["Deaths"] = pd.to_numeric(df["Deaths"], errors="coerce").fillna(0)
    return df.dropna(subset=["Date of Onset"])


@st.cache_data(ttl=300)
def load_filter_data():
    try:
        df = pd.read_csv(FILTER_URL)
        df.columns = df.columns.str.strip()
        return df.fillna("")
    except Exception:
        return pd.DataFrame(columns=LOCATION_COLUMNS)


@st.cache_data
def load_drc_admin1_geo():
    gdf = gpd.read_file("data/geo/drc_provinces.geojson")
    gdf = gdf.to_crs(epsg=4326)
    return simplify_geodataframe(gdf, tolerance=0.003)


@st.cache_data
def load_drc_admin2_geo():
    gdf = gpd.read_file("data/geo/RDC_Zone_de_sante_09092019.shp")
    gdf = gdf.to_crs(epsg=4326)
    return simplify_geodataframe(gdf, tolerance=0.005)


@st.cache_data
def load_uganda_admin2_geo():
    if os.path.exists("data/geo/uganda_districts.geojson"):
        gdf = gpd.read_file("data/geo/uganda_districts.geojson")
    else:
        gdf = gpd.read_file("data/geo/uganda_subregions.geojson")
    gdf = gdf.to_crs(epsg=4326)
    return simplify_geodataframe(gdf, tolerance=0.005)


@st.cache_data
def load_africa_countries_geo():
    if os.path.exists("data/geo/africa_countries.geojson"):
        gdf = gpd.read_file("data/geo/africa_countries.geojson")
        gdf = gdf.to_crs(epsg=4326)
        return simplify_geodataframe(gdf, tolerance=0.01)
    return None


summary_df = load_summary()
report_df = load_report_data()
onset_df = load_onset_data()
filter_df = load_filter_data()

drc_admin1_geo = load_drc_admin1_geo()
drc_admin2_geo = load_drc_admin2_geo()
uganda_admin2_geo = load_uganda_admin2_geo()
africa_countries_geo = load_africa_countries_geo()

latest_date = summary_df["Date of report"].max()
latest_summary = summary_df[summary_df["Date of report"] == latest_date].copy()

last_updated = datetime.now(timezone.utc).strftime("%d %B %Y %H:%M UTC")
data_as_of = latest_date.strftime("%d %B %Y")


def clean_name(value):
    value = str(value).strip().lower()
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("utf-8")
    value = (
        value.replace("-", " ")
        .replace("_", " ")
        .replace("/", " ")
        .replace("'", "")
        .replace(".", "")
        .replace("(", "")
        .replace(")", "")
    )
    value = " ".join(value.split())
    return value


def standardize_name(value):
    name = clean_name(value)

    fixes = {
        "rwambara": "rwampara",
        "gety": "gethy",
        "mongbwalu centre": "mongbwalu",
        "nord kivu": "north kivu",
        "sud kivu": "south kivu",
        "multiple zones data revision": "",
        "kampala capital city": "kampala",
        "kampala city": "kampala",
        "kampala district": "kampala",
    }

    return fixes.get(name, name)


def format_value(value):
    if pd.isna(value) or str(value).strip() in ["", "nan", "None"]:
        return "-"

    if isinstance(value, float):
        if value.is_integer():
            return f"{int(value)}"
        return f"{value:.1f}"

    return str(value)


def country_short_name(country_name):
    if country_name == "Democratic Republic of the Congo":
        return "Democratic Republic of the Congo"
    return country_name


def get_country_color(country_name, index=0):
    if country_name in COUNTRY_COLORS:
        return COUNTRY_COLORS[country_name]
    return DEFAULT_COUNTRY_COLORS[index % len(DEFAULT_COUNTRY_COLORS)]


def build_filter_source():
    frames = []

    for df in [filter_df, report_df, onset_df]:
        available_cols = [c for c in LOCATION_COLUMNS if c in df.columns]
        if available_cols:
            tmp = df[available_cols].copy()
            for col in LOCATION_COLUMNS:
                if col not in tmp.columns:
                    tmp[col] = ""
            frames.append(tmp[LOCATION_COLUMNS])

    if not frames:
        return pd.DataFrame(columns=LOCATION_COLUMNS)

    out = pd.concat(frames, ignore_index=True).fillna("")
    out = out.drop_duplicates()
    return out


filter_source = build_filter_source()


def filter_by_date_range(data, date_col, date_range_value):
    data = data.copy()

    if isinstance(date_range_value, tuple) and len(date_range_value) == 2:
        start_date, end_date = date_range_value
        if start_date and end_date:
            start_date = pd.to_datetime(start_date)
            end_date = pd.to_datetime(end_date)
            data = data[
                (data[date_col] >= start_date) &
                (data[date_col] <= end_date)
            ]

    return data


def apply_location_filters(data, country_filter="All", province_filter="All", health_zone_filter="All"):
    data = data.copy()

    if country_filter != "All" and "Country" in data.columns:
        data = data[data["Country"] == country_filter]

    if province_filter != "All" and "Province/Region" in data.columns:
        data = data[data["Province/Region"] == province_filter]

    if health_zone_filter != "All" and "Health Zone / District" in data.columns:
        data = data[data["Health Zone / District"] == health_zone_filter]

    return data


def get_geo_name_column(gdf):
    possible_cols = [
        "Nom", "NOM_ZS", "Nom_ZS", "nom_zs", "NOMZS", "ZS_NOM", "ZS_NAME",
        "zone_sante", "Zone_Sante", "ZONE_SANTE", "health_zone", "Health Zone", "ZS",
        "ADM2_NAME", "ADM2_EN", "ADM2_FR", "admin2Name", "district", "District",
        "DISTRICT", "DNAME", "NAME_2", "shapeName", "name", "Name",
        "ADM1_NAME", "ADM1_EN", "ADM1_FR", "NAME_1",
    ]

    for col in possible_cols:
        if col in gdf.columns:
            return col

    return gdf.columns[0]


def get_country_name_column(gdf):
    possible_cols = [
        "ADMIN", "admin", "NAME", "Name", "name", "COUNTRY", "Country",
        "country", "ADM0_NAME", "SOVEREIGNT", "shapeName",
    ]

    for col in possible_cols:
        if col in gdf.columns:
            return col

    return gdf.columns[0]


def country_outline_from_africa(country_names):
    if africa_countries_geo is None:
        return None

    gdf = africa_countries_geo.copy()
    name_col = get_country_name_column(gdf)
    wanted = [clean_name(x) for x in country_names]

    out = gdf[gdf[name_col].astype(str).apply(clean_name).isin(wanted)].copy()

    if out.empty:
        return None

    return out.dissolve()


def add_country_outline(m, country_name, layer_name=None, weight=2.8):
    outline = country_outline_from_africa([country_name])

    if outline is not None:
        folium.GeoJson(
            outline,
            name=layer_name or f"{country_name} national boundary",
            style_function=lambda feature: {
                "fillColor": "transparent",
                "color": BOUNDARY_COLOR,
                "weight": weight,
                "fillOpacity": 0,
            }
        ).add_to(m)


def add_waterbody(m, name, coordinates):
    folium.Polygon(
        locations=coordinates,
        color=WATER_COLOR,
        weight=0.8,
        fill=True,
        fill_color=WATER_COLOR,
        fill_opacity=0.55,
        opacity=0.8,
        tooltip=name
    ).add_to(m)


def add_regional_waterbodies(m):
    """
    Approximate lake polygons to keep major waterbodies visible in sky blue
    even when using a no-label basemap.
    Coordinates are [lat, lon].
    """

    lake_albert = [
        [2.35, 31.15], [2.15, 31.35], [1.85, 31.48], [1.45, 31.55],
        [1.05, 31.45], [0.75, 31.25], [0.70, 30.95], [0.95, 30.70],
        [1.30, 30.65], [1.70, 30.75], [2.05, 30.90], [2.35, 31.15]
    ]

    lake_edward = [
        [-0.05, 29.55], [-0.15, 29.78], [-0.35, 29.92], [-0.55, 29.85],
        [-0.72, 29.65], [-0.72, 29.40], [-0.50, 29.20], [-0.25, 29.25],
        [-0.08, 29.38], [-0.05, 29.55]
    ]

    lake_kivu = [
        [-1.50, 29.05], [-1.65, 29.25], [-1.88, 29.35], [-2.15, 29.30],
        [-2.35, 29.12], [-2.22, 28.95], [-1.95, 28.88], [-1.70, 28.92],
        [-1.50, 29.05]
    ]

    lake_victoria = [
        [0.45, 32.25], [0.15, 33.00], [-0.35, 33.45], [-0.95, 33.35],
        [-1.25, 32.65], [-1.15, 31.90], [-0.65, 31.55], [-0.10, 31.65],
        [0.30, 31.90], [0.45, 32.25]
    ]

    lake_tanganyika_north = [
        [-3.00, 29.15], [-3.25, 29.30], [-3.65, 29.45], [-4.10, 29.55],
        [-4.45, 29.62], [-4.55, 29.40], [-4.15, 29.18], [-3.70, 29.05],
        [-3.25, 29.02], [-3.00, 29.15]
    ]

    add_waterbody(m, "Lake Albert", lake_albert)
    add_waterbody(m, "Lake Edward", lake_edward)
    add_waterbody(m, "Lake Kivu", lake_kivu)
    add_waterbody(m, "Lake Victoria", lake_victoria)
    add_waterbody(m, "Lake Tanganyika", lake_tanganyika_north)


def add_bold_map_label(m, lat, lon, text, font_size=14):
    folium.Marker(
        location=[lat, lon],
        icon=DivIcon(
            icon_size=(240, 28),
            icon_anchor=(90, 14),
            html=f"""
            <div style="
                font-size: {font_size}px;
                font-weight: 900;
                color: black;
                text-shadow:
                    -1px -1px 0 white,
                     1px -1px 0 white,
                    -1px  1px 0 white,
                     1px  1px 0 white;
                white-space: nowrap;
                text-align: center;
            ">
                {html.escape(str(text))}
            </div>
            """
        )
    ).add_to(m)


def build_summary_table(df):
    df = df.copy()

    for col in SUMMARY_COLUMNS:
        if col not in df.columns:
            df[col] = "-"

    df = df[SUMMARY_COLUMNS].fillna("-").reset_index(drop=True)

    css = """
    <style>
    body {
        margin: 0;
        font-family: Arial, sans-serif;
        background: white;
    }

    .kpi-wrap {
        border-top: 3px solid #00A3E0;
        border-bottom: 3px solid #00A3E0;
        overflow-x: auto;
        overflow-y: hidden;
        background: white;
    }

    table {
        width: 100%;
        min-width: 1200px;
        border-collapse: collapse;
        table-layout: fixed;
        background: white;
    }

    th, td {
        border: 1px solid #D5DCE5;
        text-align: center;
        vertical-align: middle;
    }

    th {
        height: 52px;
        color: #001F5B;
        font-size: 9px;
        font-weight: 900;
        text-transform: uppercase;
        line-height: 1.08;
        background: #FFFFFF;
    }

    td {
        height: 40px;
        font-size: 22px;
        font-weight: 950;
        color: #00123F;
        background: #FFFFFF;
    }

    tbody tr:nth-child(even) td {
        background: #F8FBFD;
    }

    .country-head {
        width: 150px;
        text-align: left;
        padding-left: 12px;
    }

    .country-cell {
        padding: 6px;
    }

    .pill {
        color: white;
        border-radius: 7px;
        padding: 8px;
        font-size: 10px;
        font-weight: 900;
        line-height: 1.05;
        text-align: left;
        text-transform: uppercase;
    }

    .sub {
        display: block;
        font-size: 8px;
        color: #516070;
        text-transform: lowercase;
        margin-top: 1px;
    }

    .small {
        font-size: 8px;
        font-weight: 700;
        margin-top: 3px;
        color: #00123F;
    }

    .purple {
        color: #6F2DBD;
    }

    .green {
        color: #238636;
    }

    .orange {
        color: #FF7A1A;
    }
    </style>
    """

    headers = {
        "New Cases": "NEW CASES<span class='sub'>Last 24 hours</span>",
        "New Deaths": "NEW DEATHS<span class='sub'>Last 24 hours</span>",
        "Confirmed Cases": "CONFIRMED CASES",
        "Confirmed Deaths": "CONFIRMED DEATHS",
        "Probable Cases": "PROBABLE CASES",
        "Probable Deaths": "PROBABLE DEATHS",
        "Confirmed & Probable Cases": "CONFIRMED &<br>PROBABLE CASES",
        "Confirmed & Probable Deaths": "CONFIRMED &<br>PROBABLE DEATHS",
        "CFR (%)": "CFR (%)",
        "Recoveries": "RECOVERIES",
        "Health Worker Cases": "HEALTH WORKER<br>CASES",
    }

    html_out = css
    html_out += "<div class='kpi-wrap'><table><thead><tr>"
    html_out += "<th class='country-head'>COUNTRY</th>"

    for col in SUMMARY_COLUMNS[1:]:
        html_out += f"<th>{headers.get(col, col.upper())}</th>"

    html_out += "</tr></thead><tbody>"

    for idx, row in df.iterrows():
        country_name = str(row["Country"])
        row_color = get_country_color(country_name, idx)

        html_out += "<tr>"
        html_out += f"""
        <td class="country-cell">
            <div class="pill" style="background:{row_color};">
                {html.escape(country_short_name(country_name)).upper()}
            </div>
        </td>
        """

        for col in SUMMARY_COLUMNS[1:]:
            value = format_value(row[col])

            cls = ""
            if col == "CFR (%)":
                cls = "purple"
            elif col == "Recoveries":
                cls = "green"
            elif col == "Health Worker Cases" and country_name == "Uganda":
                cls = "orange"

            sub = "<div class='small'></div>" if col in ["New Cases", "New Deaths"] else ""

            html_out += f"""
            <td>
                <div class="{cls}">{html.escape(value)}</div>
                {sub}
            </td>
            """

        html_out += "</tr>"

    html_out += "</tbody></table></div>"
    return html_out


@st.cache_data(ttl=300, show_spinner=False)
def build_last21_summary_table(df):
    data = df.copy()
    data["Date of report"] = pd.to_datetime(data["Date of report"], errors="coerce")
    data["Cases"] = pd.to_numeric(data["Cases"], errors="coerce").fillna(0)
    data["Deaths"] = pd.to_numeric(data["Deaths"], errors="coerce").fillna(0)

    report_latest_date = data["Date of report"].max()
    dashboard_latest_date = summary_df["Date of report"].max()
    start_21 = report_latest_date - timedelta(days=21)

    group_cols = ["Country", "Province/Region", "Health Zone / District"]

    cumulative = data.groupby(group_cols, as_index=False).agg(
        cumulative_cases=("Cases", "sum"),
        cumulative_deaths=("Deaths", "sum")
    )

    last21 = data[
        (data["Date of report"] >= start_21) &
        (data["Date of report"] <= report_latest_date)
    ]

    last21_summary = last21.groupby(group_cols, as_index=False).agg(
        cumulative_cases_last_21_days=("Cases", "sum"),
        cumulative_deaths_last_21_days=("Deaths", "sum")
    )

    last_case = (
        data[data["Cases"] > 0]
        .groupby(group_cols, as_index=False)
        .agg(date_of_last_case_report=("Date of report", "max"))
    )

    summary = cumulative.merge(last21_summary, on=group_cols, how="left")
    summary = summary.merge(last_case, on=group_cols, how="left")

    summary["cumulative_cases_last_21_days"] = summary["cumulative_cases_last_21_days"].fillna(0).astype(int)
    summary["cumulative_deaths_last_21_days"] = summary["cumulative_deaths_last_21_days"].fillna(0).astype(int)

    summary["CFR (%)"] = summary.apply(
        lambda r: round((r["cumulative_deaths"] / r["cumulative_cases"]) * 100, 1)
        if r["cumulative_cases"] > 0 else 0.0,
        axis=1
    )

    summary["number_of_days_since_last_case_reported"] = (
        pd.to_datetime(dashboard_latest_date) -
        pd.to_datetime(summary["date_of_last_case_report"])
    ).dt.days

    province_totals = summary.groupby(["Country", "Province/Region"], as_index=False).agg(
        cumulative_cases=("cumulative_cases", "sum"),
        cumulative_deaths=("cumulative_deaths", "sum"),
        cumulative_cases_last_21_days=("cumulative_cases_last_21_days", "sum"),
        cumulative_deaths_last_21_days=("cumulative_deaths_last_21_days", "sum"),
        date_of_last_case_report=("date_of_last_case_report", "max")
    )

    province_totals["Health Zone / District"] = "TOTAL"
    province_totals["CFR (%)"] = province_totals.apply(
        lambda r: round((r["cumulative_deaths"] / r["cumulative_cases"]) * 100, 1)
        if r["cumulative_cases"] > 0 else 0.0,
        axis=1
    )

    province_totals["number_of_days_since_last_case_reported"] = (
        pd.to_datetime(dashboard_latest_date) -
        pd.to_datetime(province_totals["date_of_last_case_report"])
    ).dt.days

    summary = pd.concat([province_totals, summary], ignore_index=True)

    summary["date_of_last_case_report"] = pd.to_datetime(
        summary["date_of_last_case_report"], errors="coerce"
    ).dt.strftime("%Y-%m-%d")

    summary = summary.rename(columns={
        "Country": "country",
        "Province/Region": "province/region",
        "Health Zone / District": "health zone / district",
        "cumulative_cases": "cumulative cases",
        "cumulative_deaths": "cumulative deaths",
        "cumulative_cases_last_21_days": "cumulative cases last 21 days",
        "cumulative_deaths_last_21_days": "cumulative deaths last 21 days",
        "date_of_last_case_report": "date of last case report",
        "number_of_days_since_last_case_reported": "number of days since last case reported"
    })

    summary["sort_total"] = summary["health zone / district"].apply(lambda x: 0 if x == "TOTAL" else 1)

    return summary[
        [
            "country",
            "province/region",
            "health zone / district",
            "cumulative cases",
            "cumulative deaths",
            "CFR (%)",
            "cumulative cases last 21 days",
            "cumulative deaths last 21 days",
            "date of last case report",
            "number of days since last case reported",
            "sort_total"
        ]
    ].sort_values(["country", "province/region", "sort_total", "health zone / district"])


def make_epi_curve(df, date_col, interval, country_filter, province_filter, health_zone_filter, date_range_value):
    data = df.copy()
    data = apply_location_filters(data, country_filter, province_filter, health_zone_filter)
    data = filter_by_date_range(data, date_col, date_range_value)

    if data.empty:
        fig = px.bar(pd.DataFrame({"Period": [], "Cases": [], "Country": []}), x="Period", y="Cases")
        fig.update_layout(height=330, margin=dict(l=10, r=10, t=20, b=10))
        return fig

    if interval == "Weekly":
        data["Period"] = data[date_col].dt.to_period("W").apply(lambda r: r.start_time)
        x_title = "Epidemiological week"
    else:
        data["Period"] = data[date_col]
        x_title = date_col

    chart_df = data.groupby(["Period", "Country"], as_index=False)["Cases"].sum()

    countries = sorted(chart_df["Country"].dropna().unique().tolist())
    color_map = {
        c: SERIES_COLORS.get(c, DEFAULT_COUNTRY_COLORS[i % len(DEFAULT_COUNTRY_COLORS)])
        for i, c in enumerate(countries)
    }

    fig = px.bar(
        chart_df,
        x="Period",
        y="Cases",
        color="Country",
        barmode="stack",
        labels={"Cases": "Number of cases", "Period": x_title},
        color_discrete_map=color_map
    )

    fig.update_layout(
        height=330,
        showlegend=True if country_filter == "All" else False,
        legend_title_text="",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.08,
            xanchor="left",
            x=0
        ),
        margin=dict(l=10, r=10, t=45, b=10),
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_tickformat="%d %b",
        xaxis=dict(tickangle=0),
        yaxis=dict(title="Number of cases")
    )

    return fig


def make_who_map(report_data, country_filter="All", province_filter="All", health_zone_filter="All", date_range_value=None):
    base_data = report_data.copy()
    filtered_data = apply_location_filters(base_data, country_filter, province_filter, health_zone_filter)
    filtered_data = filter_by_date_range(filtered_data, "Date of report", date_range_value)

    map_data = filtered_data.copy()
    if map_data.empty:
        map_data = base_data.copy()
        map_data = filter_by_date_range(map_data, "Date of report", date_range_value)

    map_data["Cases"] = pd.to_numeric(map_data["Cases"], errors="coerce").fillna(0)
    map_data["Deaths"] = pd.to_numeric(map_data["Deaths"], errors="coerce").fillna(0)

    mapped_countries = ["Democratic Republic of the Congo", "Uganda"]
    unsupported_countries = sorted([
        c for c in map_data.loc[map_data["Cases"] > 0, "Country"].dropna().unique().tolist()
        if c not in mapped_countries
    ])

    drc_hz_totals = (
        map_data[map_data["Country"] == "Democratic Republic of the Congo"]
        .groupby(["Province/Region", "Health Zone / District"], as_index=False)
        .agg(Cases=("Cases", "sum"), Deaths=("Deaths", "sum"))
    )

    uga_district_totals = (
        map_data[map_data["Country"] == "Uganda"]
        .groupby(["Province/Region", "Health Zone / District"], as_index=False)
        .agg(Cases=("Cases", "sum"), Deaths=("Deaths", "sum"))
    )

    affected_drc_provinces = (
        map_data[
            (map_data["Country"] == "Democratic Republic of the Congo") &
            (map_data["Cases"] >= 1)
        ]["Province/Region"].dropna().unique().tolist()
    )

    affected_uganda_regions = (
        map_data[
            (map_data["Country"] == "Uganda") &
            (map_data["Cases"] >= 1)
        ]["Province/Region"].dropna().unique().tolist()
    )

    drc_admin1 = drc_admin1_geo.copy()
    drc_admin2 = drc_admin2_geo.copy()
    uga_admin2 = uganda_admin2_geo.copy()

    drc_admin1_name = get_geo_name_column(drc_admin1)
    uga_admin2_name = get_geo_name_column(uga_admin2)

    drc_admin1["map_name"] = drc_admin1[drc_admin1_name].astype(str)
    drc_admin2["map_name"] = drc_admin2["Nom"].astype(str) if "Nom" in drc_admin2.columns else drc_admin2[get_geo_name_column(drc_admin2)].astype(str)
    uga_admin2["map_name"] = uga_admin2[uga_admin2_name].astype(str)

    drc_admin1["join_name"] = drc_admin1["map_name"].apply(standardize_name)
    drc_admin2["join_name"] = drc_admin2["map_name"].apply(standardize_name)
    uga_admin2["join_name"] = uga_admin2["map_name"].apply(standardize_name)

    drc_hz_totals["join_name"] = drc_hz_totals["Health Zone / District"].apply(standardize_name)
    uga_district_totals["join_name"] = uga_district_totals["Health Zone / District"].apply(standardize_name)

    drc_hz_totals = drc_hz_totals[drc_hz_totals["join_name"] != ""]
    uga_district_totals = uga_district_totals[uga_district_totals["join_name"] != ""]

    drc_merge_totals = (
        drc_hz_totals.groupby("join_name", as_index=False)
        .agg(
            Cases=("Cases", "sum"),
            Deaths=("Deaths", "sum"),
            Dataset_Names=("Health Zone / District", lambda x: ", ".join(sorted(set(map(str, x))))),
            Provinces=("Province/Region", lambda x: ", ".join(sorted(set(map(str, x)))))
        )
        if not drc_hz_totals.empty else
        pd.DataFrame(columns=["join_name", "Cases", "Deaths", "Dataset_Names", "Provinces"])
    )

    uga_merge_totals = (
        uga_district_totals.groupby("join_name", as_index=False)
        .agg(
            Cases=("Cases", "sum"),
            Deaths=("Deaths", "sum"),
            Dataset_Names=("Health Zone / District", lambda x: ", ".join(sorted(set(map(str, x))))),
            Regions=("Province/Region", lambda x: ", ".join(sorted(set(map(str, x)))))
        )
        if not uga_district_totals.empty else
        pd.DataFrame(columns=["join_name", "Cases", "Deaths", "Dataset_Names", "Regions"])
    )

    for col in ["Cases", "Deaths", "Dataset_Names", "Provinces"]:
        if col in drc_admin2.columns:
            drc_admin2 = drc_admin2.drop(columns=[col])

    for col in ["Cases", "Deaths", "Dataset_Names", "Regions"]:
        if col in uga_admin2.columns:
            uga_admin2 = uga_admin2.drop(columns=[col])

    drc_admin2 = drc_admin2.merge(
        drc_merge_totals[["join_name", "Cases", "Deaths", "Dataset_Names", "Provinces"]],
        on="join_name",
        how="left"
    )

    uga_admin2 = uga_admin2.merge(
        uga_merge_totals[["join_name", "Cases", "Deaths", "Dataset_Names", "Regions"]],
        on="join_name",
        how="left"
    )

    for col in ["Cases", "Deaths"]:
        drc_admin2[col] = pd.to_numeric(drc_admin2[col], errors="coerce").fillna(0)
        uga_admin2[col] = pd.to_numeric(uga_admin2[col], errors="coerce").fillna(0)

    drc_admin2["Dataset_Names"] = drc_admin2["Dataset_Names"].fillna("")
    drc_admin2["Provinces"] = drc_admin2["Provinces"].fillna("")
    uga_admin2["Dataset_Names"] = uga_admin2["Dataset_Names"].fillna("")
    uga_admin2["Regions"] = uga_admin2["Regions"].fillna("")

    expected_drc = set(drc_merge_totals.loc[drc_merge_totals["Cases"] >= 1, "join_name"]) if not drc_merge_totals.empty else set()
    matched_drc = set(drc_admin2.loc[drc_admin2["Cases"] >= 1, "join_name"])
    missing_drc = sorted(expected_drc - matched_drc)

    expected_uga = set(uga_merge_totals.loc[uga_merge_totals["Cases"] >= 1, "join_name"]) if not uga_merge_totals.empty else set()
    matched_uga = set(uga_admin2.loc[uga_admin2["Cases"] >= 1, "join_name"])
    missing_uga = sorted(expected_uga - matched_uga)

    mismatch_messages = []
    if missing_drc:
        mismatch_messages.append(f"DRC health-zone mismatch: {', '.join(missing_drc)}")
    if missing_uga:
        mismatch_messages.append(f"Uganda district mismatch: {', '.join(missing_uga)}")
    if unsupported_countries:
        mismatch_messages.append(f"No map boundary layer configured for: {', '.join(unsupported_countries)}")

    if mismatch_messages:
        st.toast("Map boundary alert: " + " | ".join(mismatch_messages), icon="⚠️")

    m = folium.Map(
        location=[0.2, 29.3],
        zoom_start=6,
        tiles=None,
        control_scale=True
    )

    folium.TileLayer(
        tiles="https://{s}.basemaps.cartocdn.com/light_nolabels/{z}/{x}/{y}{r}.png",
        attr="&copy; OpenStreetMap contributors &copy; CARTO",
        name="Light basemap",
        control=False
    ).add_to(m)

    add_regional_waterbodies(m)

    Fullscreen(
        position="topright",
        title="View full screen",
        title_cancel="Exit full screen",
        force_separate_button=True
    ).add_to(m)

    folium.GeoJson(
        drc_admin1,
        name="DRC provinces",
        style_function=lambda feature: {
            "fillColor": PROVINCE_COLOR if feature["properties"].get("map_name") in affected_drc_provinces else UNAFFECTED_COLOR,
            "color": "#333333",
            "weight": 1.0,
            "fillOpacity": 0.45 if feature["properties"].get("map_name") in affected_drc_provinces else 0.12,
        },
        tooltip=folium.GeoJsonTooltip(fields=["map_name"], aliases=["Province:"])
    ).add_to(m)

    folium.GeoJson(
        drc_admin1.dissolve(),
        name="DRC national boundary",
        style_function=lambda feature: {
            "fillColor": "transparent",
            "color": BOUNDARY_COLOR,
            "weight": 2.8,
            "fillOpacity": 0,
        }
    ).add_to(m)

    affected_drc_admin2 = drc_admin2[drc_admin2["Cases"] >= 1].copy()

    if not affected_drc_admin2.empty and "map_name" in affected_drc_admin2.columns:
        folium.GeoJson(
            affected_drc_admin2,
            name="DRC affected health zones",
            style_function=lambda feature: {
                "fillColor": AFFECTED_HZ_COLOR,
                "color": "#FFFFFF",
                "weight": 0.6,
                "fillOpacity": 0.82,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["map_name", "Cases", "Deaths", "Dataset_Names", "Provinces"],
                aliases=["Health zone:", "Cases:", "Deaths:", "Dataset name:", "Province:"],
                localize=True
            )
        ).add_to(m)

    affected_uga_admin2 = uga_admin2[uga_admin2["Cases"] >= 1].copy()

    if not affected_uga_admin2.empty and "map_name" in affected_uga_admin2.columns:
        folium.GeoJson(
            affected_uga_admin2,
            name="Uganda affected districts/subregions",
            style_function=lambda feature: {
                "fillColor": AFFECTED_HZ_COLOR,
                "color": "#FFFFFF",
                "weight": 0,
                "fillOpacity": 0.85,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["map_name", "Cases", "Deaths", "Dataset_Names", "Regions"],
                aliases=["District/subregion:", "Cases:", "Deaths:", "Dataset name:", "Region:"],
                localize=True
            )
        ).add_to(m)

    add_country_outline(m, "Uganda", "Uganda national boundary", weight=2.8)
    add_country_outline(m, "Rwanda", "Rwanda national boundary", weight=2.8)
    add_country_outline(m, "Burundi", "Burundi national boundary", weight=2.8)

    kampala_row = uga_merge_totals[uga_merge_totals["join_name"] == "kampala"] if not uga_merge_totals.empty else pd.DataFrame()

    if not kampala_row.empty and kampala_row["Cases"].iloc[0] > 0:
        folium.CircleMarker(
            location=[0.3476, 32.5825],
            radius=8,
            color=AFFECTED_HZ_COLOR,
            fill=True,
            fill_color=AFFECTED_HZ_COLOR,
            fill_opacity=0.9,
            tooltip=folium.Tooltip(
                f"""
                <b>District:</b> Kampala<br>
                <b>Cases:</b> {int(kampala_row["Cases"].iloc[0])}<br>
                <b>Deaths:</b> {int(kampala_row["Deaths"].iloc[0])}<br>
                <b>Dataset name:</b> {kampala_row["Dataset_Names"].iloc[0]}<br>
                <b>Region:</b> {kampala_row["Regions"].iloc[0]}
                """,
                sticky=True
            ),
        ).add_to(m)

    affected_drc_admin1 = drc_admin1[drc_admin1["map_name"].isin(affected_drc_provinces)].copy()

    for _, row in affected_drc_admin1.iterrows():
        point = row.geometry.representative_point()
        add_bold_map_label(m, point.y, point.x, row["map_name"].upper(), font_size=15)

    for region_name in affected_uganda_regions:
        if clean_name(region_name) == "kampala":
            add_bold_map_label(m, 0.385, 32.5825, "KAMPALA", font_size=15)

    folium.LayerControl(collapsed=True).add_to(m)

    return m


def render_footer():
    footer_df = build_last21_summary_table(report_df).copy()
    footer_df = footer_df.drop(columns=["sort_total"], errors="ignore")

    html_rows = ""
    last_country = None
    last_province = None

    for _, row in footer_df.iterrows():
        is_total = row["health zone / district"] == "TOTAL"

        country_val = row["country"] if row["country"] != last_country or is_total else ""
        province_val = row["province/region"] if row["province/region"] != last_province or is_total else ""

        date_value = "" if pd.isna(row["date of last case report"]) else str(row["date of last case report"])

        days_since = row["number of days since last case reported"]
        days_since_value = "-" if pd.isna(days_since) else int(days_since)

        row_class = "province-total-row" if is_total else ""

        html_rows += (
            f'<tr class="{row_class}">'
            f"<td>{html.escape(str(country_val))}</td>"
            f"<td>{html.escape(str(province_val))}</td>"
            f"<td>{html.escape(str(row['health zone / district']))}</td>"
            f"<td>{int(row['cumulative cases'])}</td>"
            f"<td>{int(row['cumulative deaths'])}</td>"
            f"<td>{float(row['CFR (%)']):.1f}</td>"
            f"<td>{int(row['cumulative cases last 21 days'])}</td>"
            f"<td>{int(row['cumulative deaths last 21 days'])}</td>"
            f"<td>{html.escape(date_value)}</td>"
            f"<td>{days_since_value}</td>"
            "</tr>"
        )

        last_country = row["country"]
        last_province = row["province/region"]

    footer_html = textwrap.dedent(f"""
<div class="footer-details">
<input type="checkbox" id="summary-toggle" class="summary-toggle">

<div class="summary-popup">
<label for="summary-toggle" class="summary-close">×</label>

<div class="summary-popup-title">Summary table: cumulative cases and deaths by location</div>

<div class="summary-filter-bar">
    <div class="summary-filter-left">
        Filter Results: <b>All</b>
    </div>
</div>

<div class="summary-table-scroll">
<table class="footer-popup-table">
<thead>
<tr>
<th>Country</th>
<th>Province/Region</th>
<th>Health Zone / District</th>
<th>Cumulative Cases</th>
<th>Cumulative Deaths</th>
<th>CFR (%)</th>
<th>Cumulative Cases Last 21 Days</th>
<th>Cumulative Deaths Last 21 Days</th>
<th>Date of Last Case Report</th>
<th>Number of Days Since Last Case Reported</th>
</tr>
</thead>
<tbody>
{html_rows}
</tbody>
</table>
</div>
</div>

<div class="fixed-footer">
<div class="footer-left">
<div class="epr-logo-css">
<span class="epr-big">EPR</span>
<span class="epr-side">Emergency Preparedness and<br>Response Cluster<span class="epr-line"></span></span>
</div>
<span class="footer-divider">|</span>
<span class="footer-who-text">WHO REGIONAL OFFICE FOR AFRICA</span>
</div>

<label for="summary-toggle" class="footer-list-hint">☰ Click to view summary table</label>
</div>
</div>
""").strip()

    st.markdown(footer_html, unsafe_allow_html=True)


country_options = ["All"] + sorted(
    filter_source["Country"].replace("", pd.NA).dropna().unique().tolist()
)

with st.sidebar:
    st.image("assets/WHO_AFRO_Logo_white.png", width=185)
    st.markdown("## Filters")

    country = st.selectbox("Country", country_options)

    province_df = filter_source[filter_source["Country"] == country] if country != "All" else filter_source.copy()

    province_options = ["All"] + sorted(
        province_df["Province/Region"].replace("", pd.NA).dropna().unique().tolist()
    )
    province = st.selectbox("Province / Region", province_options)

    hz_df = province_df[province_df["Province/Region"] == province] if province != "All" else province_df.copy()

    hz_options = ["All"] + sorted(
        hz_df["Health Zone / District"].replace("", pd.NA).dropna().unique().tolist()
    )
    health_zone = st.selectbox("Health Zone / District", hz_options)

    min_date = report_df["Date of report"].min().date()
    max_date = report_df["Date of report"].max().date()

    date_range = st.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )


affected_countries_latest = latest_summary["Country"].dropna().unique().tolist()

if len(affected_countries_latest) <= 2:
    subtitle_countries = " | ".join([c.upper() for c in affected_countries_latest])
else:
    subtitle_countries = " | ".join([c.upper() for c in affected_countries_latest[:2]]) + f" | +{len(affected_countries_latest) - 2} COUNTRIES"


st.markdown(
    f"""
    <div class="top-header">
        <div>
            <div class="main-title">BUNDIBUGYO VIRUS DISEASE OUTBREAK</div>
            <div class="main-subtitle">{html.escape(subtitle_countries)}</div>
        </div>
        <div class="update-text">
            Data as of {data_as_of}<br>
            Last Updated: {last_updated}
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

tabs = st.tabs([
    "Overview",
    "Epidemiological Trends",
    "Geographic Distribution",
    "Predictions & Forecasting",
    "Rapid Risk Assessments",
    "External Situation Reports",
    "Resources",
    "Key Performance Indicators",
    "AI & Report Generator"
])


with tabs[0]:

    if country != "All":
        table_df = latest_summary[latest_summary["Country"] == country]
    else:
        table_df = latest_summary

    components.html(
        build_summary_table(table_df),
        height=105 + (len(table_df) * 36),
        scrolling=False
    )

    st.markdown(
        """
        <style>
        div[data-testid="stVerticalBlock"] iframe[title="streamlit.components.v1.html"] {
            display: block !important;
            margin-bottom: -70px !important;
        }

        div[data-testid="stVerticalBlock"] div:has(> iframe[title="streamlit.components.v1.html"]) {
            margin-bottom: -70px !important;
            padding-bottom: 0px !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    c1, c2 = st.columns([1.05, 1])

    with c1:
        st.markdown('<div class="card-title">Epidemic curve</div>', unsafe_allow_html=True)

        f1, f2 = st.columns(2)

        with f1:
            view_by = st.selectbox("View by", ["Date of report", "Date of onset"])

        with f2:
            interval = st.selectbox("Time interval", ["Daily", "Weekly"])

        if view_by == "Date of report":
            fig = make_epi_curve(
                report_df,
                "Date of report",
                interval,
                country,
                province,
                health_zone,
                date_range
            )
        else:
            fig = make_epi_curve(
                onset_df,
                "Date of Onset",
                interval,
                country,
                province,
                health_zone,
                date_range
            )

        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.markdown(
            """
            <div class="map-title-area">
                <div class="card-title">Geographic distribution</div>
                <div class="map-inline-legend map-legend-top">
                    <span class="legend-box province-box"></span>
                    <span>Affected Province / Region</span>
                    <span class="legend-box hz-box"></span>
                    <span>Affected Health Zone / District</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        who_map = make_who_map(report_df, country, province, health_zone, date_range)

        st_folium(
            who_map,
            width=None,
            height=400,
            returned_objects=[]
        )

    render_footer()


with tabs[1]:
    st.header("Epidemiological Trends")

with tabs[2]:
    st.header("Geographic Distribution")

with tabs[3]:
    st.header("Predictions & Forecasting")

with tabs[4]:
    st.header("Rapid Risk Assessments")

with tabs[5]:
    st.header("External Situation Reports")

with tabs[6]:
    st.header("Resources")

with tabs[7]:
    st.header("Key Performance Indicators")

with tabs[8]:
    st.header("AI & Report Generator")