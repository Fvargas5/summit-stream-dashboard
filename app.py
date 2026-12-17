"""
Summit & Stream Outfitters - STARTER dashboard (course project).

Run:  streamlit run app.py
Works: sidebar slicers, KPI cards, weekly trend with event bands, stacked column, master table.
TODO (yours): bar chart, scatter, choropleth, layout polish, your own ideas.
Snippets for the TODO items are in the project instruction document.
"""
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Summit & Stream Dashboard", layout="wide")
st.title("Summit & Stream Outfitters - Sales Dashboard")
st.caption("Use the filters on the left. Every chart, KPI and the table update together.")

# ------------------------------------------------------------------ 1. DATA
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "DataViz_Midterm_Synthetic_Dataset.xlsx"

@st.cache_data                      # read the Excel file ONCE, not on every click
def load_data():
    sheets = pd.read_excel(
        DATA_FILE,
        sheet_name=["Transactions", "Customers", "State_Data", "Events"],
        dtype={"FIPS": str},        # keep the leading zero in state codes
    )
    return (sheets["Transactions"], sheets["Customers"],
            sheets["State_Data"], sheets["Events"])

tx, customers, states, events = load_data()

# ------------------------------------------------------------------ 2. SLICERS (sidebar)
st.sidebar.header("Filters")

def slicer(label, series, key):
    """Multi-select that starts with everything selected."""
    options = sorted(series.dropna().unique().tolist())
    return st.sidebar.multiselect(label, options, default=options, key=key)

years      = slicer("Year", tx["Year"], "f_year")
regions    = slicer("Region", tx["Region"], "f_region")
categories = slicer("Category", tx["Category"], "f_category")
channels   = slicer("Channel", tx["Channel"], "f_channel")

segments = slicer("Customer Segment", customers["Segment"], "f_segment") # ADDED THIS 
# MODIFICATION: Added a Customer Segment filter^^^^
# to filter the customer scatterplot by segment/ Fifth filter to dashbaord


# MODIFICATION: Fixed the RESET BUTTON by updating
# session state to restore all default filter selections.
def reset_filters():
    st.session_state["f_year"] = sorted(tx["Year"].dropna().unique().tolist())
    st.session_state["f_region"] = sorted(tx["Region"].dropna().unique().tolist())
    st.session_state["f_category"] = sorted(tx["Category"].dropna().unique().tolist())
    st.session_state["f_channel"] = sorted(tx["Channel"].dropna().unique().tolist())   # widgets fall back to their defaults
    st.session_state["f_segment"] = sorted(customers["Segment"].dropna().unique().tolist()) # ADDED to restore new filter added
st.sidebar.button("Reset filters", on_click=reset_filters)
# Uses a callback to reset both the widgets and displayed data.^^

# ------------------------------------------------------------------ 3. FILTER
mask = (
    tx["Year"].isin(years)
    & tx["Region"].isin(regions)
    & tx["Category"].isin(categories)
    & tx["Channel"].isin(channels)
)
df = tx[mask]                       # every chart and the table use df

if df.empty:                        # handle "nothing selected" gracefully
    st.warning("No data for this combination of filters. Widen your selection.")
    st.stop()

# ------------------------------------------------------------------ 4. KPI CARDS
revenue = df["Revenue"].sum()
profit = df["Profit"].sum()
margin = profit / revenue if revenue else 0
orders = len(df)
return_rate = (df["Returned"] == "Yes").mean()
avg_order = revenue / orders if orders else 0

# MODIFICATION: Abbreviates large dollar amounts to prevent
# KPI values from being cut off on the dashboard.
def format_currency(value):
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:,.2f}M"
    elif abs(value) >= 1_000:
        return f"${value / 1_000:,.2f}K"
    return f"${value:,.2f}"

k1, k2, k3, k4, k5 = st.columns(5)
##Change KPI wording v
k1.metric("Total Revenue", format_currency(revenue))
k2.metric("Profit", format_currency(profit))
k3.metric("Profit margin", f"{margin:.1%}") #Decimal Point
k4.metric("Orders", f"{orders:,}")
k5.metric("Return rate", f"{return_rate:.1%}")
#k6.metric("Average Order Value", f"${avg_order:,.2f}")

# ------------------------------------------------------------------ 5. CHARTS
# colour-blind-safe palette (Okabe-Ito)
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]

def style(fig, title):
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=16)),
        template="simple_white",
        font=dict(size=13),
        margin=dict(l=10, r=10, t=60, b=130),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.30,
            xanchor="center",
            x=0.5,
            title_text=""
        ),
    )
    return fig

# weekly revenue is easier to read than 1,000+ noisy daily points
#Line Chart
weekly = (df.set_index("Date")["Revenue"].resample("W").sum().reset_index()) #ME for Month, QE Quarter, YE Yearly 
fig_trend = px.line(weekly, x="Date", y="Revenue", color_discrete_sequence=[PALETTE[0]])
fig_trend.update_yaxes(title="Weekly revenue ($)", tickformat="$,.0f")
fig_trend.update_xaxes(title="")

# shade promotion / disruption windows from the Events sheet
ev = events.copy()
ev["Start"] = pd.to_datetime(ev["Start"])
ev["End"] = pd.to_datetime(ev["End"])
ev = ev[ev["Start"].dt.year.isin(years)]
for _, e in ev.iterrows():
    fig_trend.add_vrect(x0=e["Start"], x1=e["End"] + pd.Timedelta(days=1),
                        fillcolor="#999999", opacity=0.15, line_width=0)

style(fig_trend, "Weekly revenue (shaded = promotions / outage)")

df = df.assign(YearQuarter=df["Year"].astype(str) + "-" + df["Quarter"])
mix = df.groupby(["YearQuarter", "Category"], as_index=False)["Revenue"].sum()

fig_mix = px.bar(
    mix, x="YearQuarter", y="Revenue", color="Category", barmode="stack",
    category_orders={"Category": ["Apparel", "Footwear", "Equipment",
                                  "Accessories", "Nutrition"]},
    color_discrete_sequence=PALETTE,
)
fig_mix.update_yaxes(title="Revenue ($)", tickformat="$,.0f")
fig_mix.update_xaxes(title="")
style(fig_mix, "Quarterly revenue by category")


## vvv
# MODIFICATION: Connect customer spending to all transaction filters.
# Calculate total spending using the filtered transaction data.
customer_spending = df.groupby("CustomerID")["Revenue"].sum()

cust = customers[
    customers["Segment"].isin(segments)
    & customers["Region"].isin(regions)
    & customers["CustomerID"].isin(customer_spending.index)
].copy()

cust["Total_Spend"] = cust["CustomerID"].map(customer_spending)

# Creates a scatterplot comparing annual income and total
# spending, using different colors for each customer segment.
fig_scatter = px.scatter(
    cust,
    x="Annual_Income_K",
    y="Total_Spend",
    color="Segment",
    color_discrete_map={
    "Casual": PALETTE[0],
    "Enthusiast": PALETTE[1],
    "Pro": PALETTE[2]
    },
    opacity=0.6,
    hover_data=["CustomerID", "Age", "Region"]
)

fig_scatter.update_xaxes(title="Annual income ($ thousands)")
fig_scatter.update_yaxes(title="Total spending ($)", tickformat="$,.0f")

style(fig_scatter, "Customer income vs. total spending")
# TODO: fig_bar (snippet S10), fig_scatter (S11), fig_map (S12) # ADDED ABOVE ^^^

######

# Revenue per 1,000 residents by state
# Source: Dashboard Project Instructions, Snippet S9
# MODIFICATION: Grouped revenue by state and merged it
# with state population data for geographic analysis.
by_state = (
    df.groupby("State", as_index=False)["Revenue"].sum()
    .rename(columns={"State": "Abbrev"})
    .merge(
        states[["Abbrev", "State", "Population_2023_M"]],
        on="Abbrev"
    )
)

# Converts population from millions to thousands
# to calculate revenue per 1,000 residents.
pop_k = by_state["Population_2023_M"] * 1000

by_state["Revenue per 1,000 residents"] = (
    by_state["Revenue"] / pop_k
)

# Creates a US choropleth map using normalized revenue
# to fairly compare states with different populations.
fig_map = px.choropleth(
    by_state,
    locations="Abbrev",
    locationmode="USA-states",
    scope="usa",
    color="Revenue per 1,000 residents",
    hover_name="State",
    color_continuous_scale="Blues"
)

# MODIFICATION: Improved map size, color scale,
# and background for better dashboard readability.
fig_map.update_layout(margin=dict(l=0, r=0, t=50, b=0))

style(fig_map, "Revenue per 1,000 residents")

fig_map.update_layout(
    height=550, ##Gives map more vertical space
    margin=dict(l=0, r=0, t=60, b=0),
    coloraxis_colorbar=dict(
        title="Revenue ($)",
        thickness=15,
        len=0.65
    )
)

fig_map.update_geos(
    bgcolor="rgba(0,0,0,0)", ## Removed white background
    projection_scale=1.1  ## Makes map slighty bigger
)


######

# MODIFICATION: Groups transactions by subcategory
# and calculates total revenue and profit.
# Profit margin by subcategory
sub = df.groupby("Subcategory").agg(
    Revenue=("Revenue", "sum"),
    Profit=("Profit", "sum")
)

# Calculates profit margin for each product subcategory.
sub["Margin"] = sub["Profit"] / sub["Revenue"]
sub = sub.sort_values("Margin").reset_index()

overall = df["Profit"].sum() / df["Revenue"].sum()

fig_bar = px.bar(
    sub,
    x="Margin",
    y="Subcategory",
    orientation="h",
    color_discrete_sequence=[PALETTE[0]],
    text=sub["Margin"].map("{:.0%}".format)
)

# Adds a dashed reference line showing the overall
# profit margin for comparison.
fig_bar.add_vline(
    x=overall,
    line_dash="dash",
    line_color="#E69F00",
    line_width=3,
    layer="above",
    opacity=1
)

fig_bar.update_xaxes(
    title="Profit margin",
    tickformat=".0%",
    rangemode="tozero"
)

fig_bar.update_yaxes(title="")

style(fig_bar, "Profit margin by subcategory (dashed = overall)")

# ------------------------------------------------------------------ 6. LAYOUT
tab_overview, tab_customers, tab_data = st.tabs(["Overview", "Customers", "Master table"])

with tab_overview:
    left, right = st.columns(2)

    with left:
        st.plotly_chart(fig_trend)

    with right:
        st.plotly_chart(fig_mix)
    # TODO: add the bar chart and the map in a second row
    # MODIFICATION: Added a second row of visualizations.
    left2, right2 = st.columns(2)

    with left2:
        st.plotly_chart(fig_bar)

    with right2:        ### Displaying the map
        st.plotly_chart(fig_map)

# MODIFICATION: Displays the scatterplot in the Customers tab.
with tab_customers:
    st.plotly_chart(fig_scatter) # Added scatter plot


# MODIFICATION: Improved the master transaction table
# by adding keyword search and a no-results message.
## Data Table Section
with tab_data:
    st.subheader("Transaction records")

    search = st.text_input(
        "Search transactions",
        placeholder="Enter a keyword..."
    )

    all_cols = list(df.columns)
    # Keeps column selection collapsible to save screen space.###
    with st.expander("Customize visible columns"):
        shown = st.multiselect(
            "Columns to show",
            all_cols,
            default=all_cols,
            key="f_cols"
        )

    table = df.copy()

    # Performs a case-insensitive keyword search
    # across all transaction columns.
    if search.strip():
        mask = table.astype(str).apply(
            lambda col: col.str.contains(
                search.strip(),
                case=False,
                regex=False,
                na=False
            )
        ).any(axis=1)

        table = table[mask]

    if "Date" in table.columns:
        table = table.sort_values("Date", ascending=False)

    table = table[shown]

    st.write(f"{len(table):,} rows match the current filters")

        # Displays a message when no matching records are found.
    if table.empty:
        st.info("No records match your search or filters.")
    else:
        st.dataframe(table, hide_index=True)

        st.download_button(
            "Download filtered data (CSV)",
            data=table.to_csv(index=False).encode("utf-8"),
            file_name="filtered_transactions.csv",
            mime="text/csv"
        )
