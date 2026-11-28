import altair as alt
import numpy as np
import pandas as pd
import streamlit as st


st.set_page_config(page_title="Sales Analysis and Forecasting System", layout="wide")



@st.cache_data
def load_data():
    df = pd.read_csv(r"D:\project\data\superstore_clean.csv", encoding="utf-8-sig")
    df.columns = (
        df.columns.str.strip()
        .str.replace(" ", "_")
        .str.replace("-", "_")
    )

    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    df["Ship_Date"] = pd.to_datetime(df["Ship_Date"])

    # لو الأعمدة دي مش في الملف، بتتحسب تلقائيًا
    if "Order_Month" in df.columns:
        df["Order_Month"] = pd.to_datetime(df["Order_Month"])
    else:
        df["Order_Month"] = df["Order_Date"].dt.to_period("M").dt.to_timestamp()
    if "Order_Year" not in df.columns:
        df["Order_Year"] = df["Order_Date"].dt.year

    return df


df = load_data()

# ---------- Sidebar ----------
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Page",
    ["Overview", "Products & Regions", "Customers", "Profit", "Forecast"]
)

all_years = sorted(df["Order_Year"].unique())
years = st.sidebar.multiselect("Year", all_years, default=all_years)
if not years:
    st.warning("Please select at least one year from the sidebar.")
    st.stop()

data = df[df["Order_Year"].isin(years)]

# ---------- Helper Functions ----------
def margin(frame):
    return frame["Profit"].sum() / frame["Sales"].sum() * 100


# ---------- Page 1: Overview ----------
if page == "Overview":
    st.title("Sales Dashboard")
    st.caption("Sales Analysis and Forecasting System | All amounts in USD. Data connected directly to SQL Server.")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Sales", f"${data['Sales'].sum():,.0f}")
    c2.metric("Total Profit", f"${data['Profit'].sum():,.0f}")
    c3.metric("Profit Margin", f"{margin(data):.1f}%")
    c4.metric("Orders", f"{data['Order_ID'].nunique():,}")
    c5.metric("Customers", f"{data['Customer_ID'].nunique():,}")

    st.subheader("Monthly Sales")
    monthly = data.groupby("Order_Month")["Sales"].sum()
    monthly.index = pd.to_datetime(monthly.index)
    st.line_chart(monthly)

    st.subheader("Sales and Profit by Year")
    yearly = data.groupby("Order_Year")[["Sales", "Profit"]].sum()
    st.bar_chart(yearly)

# ---------- Page 2: Products & Regions ----------
elif page == "Products & Regions":
    st.title("Products & Regions")
    st.caption("Filtered by the years selected in the sidebar.")

    left, right = st.columns(2)
    with left:
        st.subheader("Sales by Region")
        region_sales = data.groupby("Region")["Sales"].sum().sort_values(ascending=False)
        st.bar_chart(region_sales,sort=False)
    with right:
        st.subheader("Sales by Category")
        category_sales = data.groupby("Category")["Sales"].sum().sort_values(ascending=False)
        st.bar_chart(category_sales,sort=False)

    st.subheader("Top 10 Sub-Categories by Sales")
    top_sub = (
        data.groupby("Sub_Category")["Sales"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )
    st.bar_chart(top_sub, horizontal=True, sort=False)

    st.subheader("Region Summary")
    summary = data.groupby("Region").agg(
        Orders=("Order_ID", "nunique"),
        Sales=("Sales", "sum"),
        Profit=("Profit", "sum"),
    )
    summary["Margin %"] = summary["Profit"] / summary["Sales"] * 100
    summary["Avg Order"] = summary["Sales"] / summary["Orders"]
    st.dataframe(summary.sort_values("Sales", ascending=False).round(1))

# ---------- Page 3: Customers ----------
elif page == "Customers":
    st.title("Customers")
    st.caption("Filtered by the years selected in the sidebar.")

    cust = (
        data.groupby(["Customer_ID", "Customer_Name"])
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("Order_ID", "nunique"),
        )
        .sort_values("Sales", ascending=False)
        .reset_index()
    )
    top_n = max(1, int(len(cust) * 0.2))
    top_share = cust["Sales"].head(top_n).sum() / cust["Sales"].sum() * 100

    c1, c2, c3 = st.columns(3)
    c1.metric("Customers", f"{len(cust):,}")
    c2.metric("Avg Orders per Customer", f"{cust['Orders'].mean():.1f}")
    c3.metric("Top 20% Customers' Share of Sales", f"{top_share:.1f}%")

    st.subheader("Top 10 Customers by Sales")
    top10 = cust.head(10)
    st.bar_chart(
        top10.set_index("Customer_Name")["Sales"], horizontal=True, sort=False
    )
    st.dataframe(top10.round(0), hide_index=True)

    st.subheader("Sales by Segment")
    st.bar_chart(
        data.groupby("Segment")["Sales"].sum().sort_values(ascending=False),
        sort=False,
    )

# ---------- Page 4: Profit ----------
elif page == "Profit":
    st.title("Profit Analysis")
    st.caption(
        "Filtered by the years selected in the sidebar. Price, cost and break-even are derived from "
        "Sales, Quantity, Discount and Profit."
    )

    loss = data[data["Profit"] < 0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Profit Margin", f"{margin(data):.1f}%")
    c2.metric("Loss-making Rows", f"{len(loss) / len(data) * 100:.1f}%")
    c3.metric("Total Loss", f"-${abs(loss['Profit'].sum()):,.0f}")

    left, right = st.columns(2)
    with left:
        st.subheader("Margin by Category")
        cat = data.groupby("Category").agg(
            Sales=("Sales", "sum"), Profit=("Profit", "sum")
        )
        cat["Margin %"] = (cat["Profit"] / cat["Sales"] * 100).round(1)
        st.dataframe(cat.sort_values("Profit").round(0))
    with right:
        st.subheader("Margin by Discount")
        bands = pd.cut(
            data["Discount"],
            [-0.01, 0, 0.2, 0.4, 1],
            labels=["0%", "1-20%", "21-40%", ">40%"],
        )
        band = data.groupby(bands, observed=True).agg(
            Sales=("Sales", "sum"), Profit=("Profit", "sum")
        )
        band["Margin %"] = band["Profit"] / band["Sales"] * 100
        band = band.reset_index().rename(columns={"Discount": "Discount Band"})
        band["Discount Band"] = band["Discount Band"].astype(str)
        chart = (
            alt.Chart(band)
            .mark_bar()
            .encode(
                x=alt.X("Discount Band:N", sort=None),
                y="Margin %:Q",
                color=alt.condition(
                    alt.datum["Margin %"] >= 0,
                    alt.value("#2e86c1"),
                    alt.value("#c0392b"),
                ),
                tooltip=[
                    "Discount Band",
                    alt.Tooltip("Margin %:Q", format=".1f"),
                ],
            )
        )
        st.altair_chart(chart, width="stretch")

    st.subheader("Profit by Sub-Category")
    sub = data.groupby("Sub_Category")["Profit"].sum().reset_index()
    chart = (
        alt.Chart(sub)
        .mark_bar()
        .encode(
            x="Profit:Q",
            y=alt.Y("Sub_Category:N", sort="-x"),
            color=alt.condition(
                alt.datum.Profit >= 0,
                alt.value("#2e86c1"),
                alt.value("#c0392b"),
            ),
            tooltip=["Sub_Category", alt.Tooltip("Profit:Q", format=",.0f")],
        )
    )
    st.altair_chart(chart, width="stretch")

    st.subheader("Discount vs Break-even Discount")
    be = data.groupby("Sub_Category").agg(
        Avg_Discount=("Discount", "mean"),
        Break_even=("Break_even_Discount", "median"),
    )
    be["Gap (pts)"] = (be["Avg_Discount"] - be["Break_even"]) * 100
    be[["Avg_Discount", "Break_even"]] = (
        be[["Avg_Discount", "Break_even"]] * 100
    )
    be = be.rename(
        columns={
            "Avg_Discount": "Avg Discount %",
            "Break_even": "Break-even %",
        }
    )
    st.caption(
        "A positive gap means the average discount is above what the product can afford."
    )
    st.dataframe(be.sort_values("Gap (pts)", ascending=False).round(1))

    st.subheader("Worst 10 Products by Profit")
    prod = data.groupby("Product_Name").agg(
        Sales=("Sales", "sum"), Profit=("Profit", "sum")
    )
    st.dataframe(prod.sort_values("Profit").head(10).round(0))

# ---------- Page 5: Forecast ----------
elif page == "Forecast":
    st.title("Sales Forecast")
    st.caption(
        "Uses all years of data (the year filter does not apply here). Amounts in USD."
    )

    monthly = df.groupby("Order_Month")["Sales"].sum().reset_index()
    monthly["Date"] = pd.to_datetime(monthly["Order_Month"])
    monthly["t"] = range(1, len(monthly) + 1)
    monthly["month"] = monthly["Date"].dt.month
    n_train = len(monthly) - 12

    def make_features(frame):
        X = pd.DataFrame(
            {
                f"m_{m}": (frame["month"] == m).astype(int)
                for m in range(2, 13)
            }
        )
        X["t"] = frame["t"].values
        return X

    def fit_linear(X, y):
        A = np.column_stack([np.ones(len(X)), X.values])
        coef, *_ = np.linalg.lstsq(A, y.values, rcond=None)
        return coef

    def predict_linear(coef, X):
        return coef[0] + X.values @ coef[1:]

    X = make_features(monthly)
    model = fit_linear(X, monthly["Sales"])

    # accuracy check: train on all but the last 12 months, test on the last 12
    backtest = fit_linear(X.iloc[:n_train], monthly["Sales"].iloc[:n_train])
    actual = monthly["Sales"].iloc[n_train:]
    pred = predict_linear(backtest, X.iloc[n_train:])
    mape = (abs(actual - pred) / actual).mean() * 100
    last_year = monthly["Date"].iloc[-1].year

    horizon = st.slider("Months to forecast", 3, 12, 12)
    future = pd.DataFrame(
        {
            "t": range(
                monthly["t"].iloc[-1] + 1, monthly["t"].iloc[-1] + horizon + 1
            )
        }
    )
    future["Date"] = pd.date_range(
        monthly["Date"].iloc[-1] + pd.offsets.MonthBegin(1),
        periods=horizon,
        freq="MS",
    )
    future["month"] = future["Date"].dt.month
    future["Forecast"] = predict_linear(model, make_features(future)).round(0)

    total = future["Forecast"].sum()
    same_months_last_year = monthly["Sales"].iloc[-12:].head(horizon).sum()
    change = (total / same_months_last_year - 1) * 100

    c1, c2 = st.columns(2)
    c1.metric(
        f"Forecast total (next {horizon} months)",
        f"${total:,.0f}",
        f"{change:+.1f}% vs same months last year",
    )
    c2.metric(f"Model error on {last_year} (MAPE)", f"{mape:.1f}%")

    hist = monthly.set_index("Date")["Sales"].rename("Actual")
    fc = future.set_index("Date")["Forecast"]
    fc = pd.concat([hist.tail(1).rename("Forecast"), fc])
    st.line_chart(pd.concat([hist, fc], axis=1))

    st.subheader("Forecast table")
    table = future.assign(Month=future["Date"].dt.strftime("%Y-%m"))[
        ["Month", "Forecast"]
    ]
    st.dataframe(table, hide_index=True)

    st.info(
        f"The forecast is an estimate from a simple linear model (trend + month of year) trained on "
        f"{len(monthly)} months. It assumes the past trend and seasonality continue."
    )