import streamlit as st
import pandas as pd
import altair as alt
from pathlib import Path


# ==================================================
# 1. Page configuration
# ==================================================

st.set_page_config(
    page_title="Austin Bikeshare Analysis",
    layout="wide"
)

st.title("Austin Bikeshare Data Analysis")


# ==================================================
# 2. Load data and preprocessing
# ==================================================

df = pd.read_csv(
    Path(__file__).parent / "monthly_trips_complete.csv",
    parse_dates=["year_month"]
)

# Sort by date
df = df.sort_values("year_month")

# Extract year
df["year"] = df["year_month"].dt.year


# ==================================================
# 3. Sidebar filters
# ==================================================

st.sidebar.header("Filters")

years = sorted(df["year"].unique())

min_year = int(df["year"].min())
max_year = int(df["year"].max())

# Select filter mode
filter_mode = st.sidebar.radio(
    "Filter Mode",
    ["All Years", "Single Year", "Year Range"]
)

# Filter data
if filter_mode == "All Years":

    filtered_df = df.copy()

elif filter_mode == "Single Year":

    selected_year = st.sidebar.selectbox(
        "Select Year",
        years
    )

    filtered_df = df[
        df["year"] == selected_year
    ].copy()

else:

    selected_range = st.sidebar.slider(
        "Select Year Range",
        min_value=min_year,
        max_value=max_year,
        value=(min_year, max_year),
        step=1
    )

    filtered_df = df[
        df["year"].between(
            selected_range[0],
            selected_range[1]
        )
    ].copy()


# ==================================================
# 4. Check filtered data
# ==================================================

if (
    filtered_df.empty
    or filtered_df["trip_count"].isna().all()
):
    st.warning("No data available for the selected period.")
    st.stop()
# ==================================================
# 5. Display analysis period and temporal coverage
# ==================================================

start_date = filtered_df["year_month"].min()
end_date = filtered_df["year_month"].max()

st.caption(
    f"Analysis Period: "
    f"{start_date:%Y-%m} to {end_date:%Y-%m}"
)

# Identify missing months
missing_months = filtered_df.loc[
    filtered_df["coverage_status"] == "Missing Month",
    "year_month"
]

# Identify incomplete months
incomplete_months = filtered_df.loc[
    filtered_df["coverage_status"] == "Incomplete Month",
    "year_month"
]

# Warning for missing months
if not missing_months.empty:

    missing_months_text = ", ".join(
        missing_months.dt.strftime("%Y-%m")
    )

    st.warning(
        f"Missing months: {missing_months_text}. "
        "No trip records are available for these months."
    )

# Warning for incomplete months
if not incomplete_months.empty:

    incomplete_months_text = ", ".join(
        incomplete_months.dt.strftime("%Y-%m")
    )

    st.warning(
        f"Incomplete months: {incomplete_months_text}. "
        "Some calendar days have no recorded trips."
    )

st.caption(
    "KPI metrics are calculated using available records only."
)

# Create coverage intervals
coverage_df = filtered_df.loc[
    filtered_df["coverage_status"].isin(
        ["Missing Month", "Incomplete Month"]
    ),
    [
        "year_month",
        "coverage_status",
        "coverage_rate_pct"
    ]
].copy()

coverage_df = coverage_df.rename(
    columns={"year_month": "start_date"}
)

coverage_df["end_date"] = (
    coverage_df["start_date"]
    + pd.DateOffset(months=1)
)

# Create temporal coverage background layer
coverage_layer = (
    alt.Chart(coverage_df)
    .mark_rect(
        opacity=0.20,
        clip=True
    )
    .encode(
        x=alt.X(
            "start_date:T",
            title="Year / Month"
        ),

        x2="end_date:T",

        color=alt.Color(
            "coverage_status:N",
            title="Temporal Coverage",
            scale=alt.Scale(
                domain=[
                    "Missing Month",
                    "Incomplete Month"
                ],
                range=[
                    "#FF6B6B",
                    "#FFD54F"
                ]
            ),
            legend=alt.Legend(
                orient="top"
            )
        ),

        tooltip=[
            alt.Tooltip(
                "start_date:T",
                title="Month",
                format="%Y-%m"
            ),

            alt.Tooltip(
                "coverage_status:N",
                title="Coverage Status"
            ),

            alt.Tooltip(
                "coverage_rate_pct:Q",
                title="Coverage Rate (%)",
                format=".2f"
            )
        ]
    )
)
# ==================================================
# 6. Calculate KPI metrics
# ==================================================

total_trips = filtered_df["trip_count"].sum()

total_days = filtered_df["day_count"].sum()

total_duration = filtered_df[
    "total_duration_minutes"
].sum()

avg_daily_trips = (
    total_trips / total_days
    if total_days > 0 else None
)

avg_trip_duration = (
    total_duration / total_trips
    if total_trips > 0 else None
)

peak_monthly_trips = filtered_df["trip_count"].max()


# ==================================================
# 7. Display KPI metrics
# ==================================================

st.header("Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Trips",
    f"{total_trips:,.0f}"
)
col2.metric(
    "Average Daily Trips",
    f"{avg_daily_trips:,.1f}"
    if avg_daily_trips is not None else "N/A"
)

col3.metric(
    "Average Trip Duration",
    f"{avg_trip_duration:.1f} min"
    if avg_trip_duration is not None else "N/A"
)

col4.metric(
    "Peak Monthly Trips",
    f"{peak_monthly_trips:,.0f}"
)


# ==================================================
# 8. Display data table
# ==================================================

st.header("Monthly Trip Analysis")

st.dataframe(
    filtered_df,
    hide_index=True
)


# ==================================================
# Reusable monthly chart function
# ==================================================

def create_monthly_chart(
    data,
    y_column,
    y_title,
    line_color="steelblue",
    value_format=",.0f"
):

    line = (
        alt.Chart(data)
        .mark_line(
            point=True,
            color=line_color,
            clip=True,
            invalid="break-paths-show-domains"
        )
        .encode(
            x=alt.X(
                "year_month:T",
                title="Year / Month"
            ),

            y=alt.Y(
                f"{y_column}:Q",
                title=y_title
            ),

            tooltip=[
                alt.Tooltip(
                    "year_month:T",
                    title="Year / Month",
                    format="%Y-%m"
                ),

                alt.Tooltip(
                    f"{y_column}:Q",
                    title=y_title,
                    format=value_format
                ),

                alt.Tooltip(
                    "day_count:Q",
                    title="Observed Days",
                    format=".0f"
                ),

                alt.Tooltip(
                    "days_in_month:Q",
                    title="Calendar Days",
                    format=".0f"
                ),

                alt.Tooltip(
                    "coverage_rate_pct:Q",
                    title="Coverage Rate (%)",
                    format=".2f"
                ),

                alt.Tooltip(
                    "coverage_status:N",
                    title="Coverage Status"
                )
            ]
        )
    )

    chart = (
        alt.layer(
            coverage_layer,
            line
        )
        .properties(height=400)
        .interactive(
            bind_x=True,
            bind_y=False
        )
    )

    return chart

# ==================================================
# Monthly Temporal Coverage
# ==================================================

st.subheader("Monthly Temporal Coverage")

coverage_chart = (
    alt.Chart(filtered_df)
    .mark_bar(clip=True)
    .encode(
        x=alt.X(
            "year_month:T",
            title="Year / Month"
        ),

        y=alt.Y(
            "coverage_rate_pct:Q",
            title="Coverage Rate (%)",
            scale=alt.Scale(domain=[0, 100])
        ),

        color=alt.Color(
            "coverage_status:N",
            title="Temporal Coverage",
            scale=alt.Scale(
                domain=[
                    "Complete Month",
                    "Incomplete Month",
                    "Missing Month"
                ],
                range=[
                    "steelblue",
                    "#FFD54F",
                    "#FF6B6B"
                ]
            )
        ),

        tooltip=[
            alt.Tooltip(
                "year_month:T",
                title="Month",
                format="%Y-%m"
            ),

            alt.Tooltip(
                "coverage_rate_pct:Q",
                title="Coverage Rate (%)",
                format=".2f"
            ),

            alt.Tooltip(
                "coverage_status:N",
                title="Coverage Status"
            )
        ]
    )
)

# Add a visible marker for missing months (0% coverage)
missing_points = (
    alt.Chart(filtered_df)
    .transform_filter(
        alt.datum.coverage_status == "Missing Month"
    )
    .mark_point(
        color="#FF6B6B",
        filled=True,
        size=80
    )
    .encode(
        x="year_month:T",
        y="coverage_rate_pct:Q",
        tooltip=[
            alt.Tooltip("year_month:T", format="%Y-%m"),
            "coverage_status:N"
        ]
    )
)

coverage_chart = (
    alt.layer(
        coverage_chart,
        missing_points
    )
    .properties(height=200)
    .interactive(
        bind_x=True,
        bind_y=False
    )
)

st.altair_chart(
    coverage_chart,
    key="monthly_coverage_chart"
)

# ==================================================
# 9. Monthly Trip Trend
# ==================================================

st.subheader("Monthly Trip Trend")

st.altair_chart(
    create_monthly_chart(
        filtered_df,
        y_column="trip_count",
        y_title="Trips per Month",
        line_color="steelblue"
    ),
    key="monthly_trip_chart"
)


# ==================================================
# 10. Average Daily Trips
# ==================================================

st.subheader("Average Daily Trips")

st.altair_chart(
    create_monthly_chart(
        filtered_df,
        y_column="avg_daily_trips",
        y_title="Average Trips per Day",
        line_color="darkorange",
        value_format=",.1f"
    ),
    key="daily_trip_chart"
)


# ==================================================
# 11. Average Trip Duration
# ==================================================

st.subheader("Average Trip Duration")

st.altair_chart(
    create_monthly_chart(
        filtered_df,
        y_column="avg_duration_minutes",
        y_title="Average Trip Duration (min)",
        line_color="seagreen",
        value_format=",.2f"
    ),
    key="trip_duration_chart"
)

st.caption(
    "Red shaded areas indicate months with no recorded trips. "
    "Yellow shaded areas indicate months with incomplete "
    "temporal coverage. "
    "Values are calculated using available records only."
)
