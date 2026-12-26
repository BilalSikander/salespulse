"""
SalesPulse Analytics — Business Data Analytics & Interactive Dashboard
Run with:  streamlit run app.py
"""
from __future__ import annotations

import warnings
warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config
from core import analytics, data_loader, preprocessing, reports
from config import COLORS, REQUIRED_FIELDS


# --------------------------------------------------------------------------- #
# Page setup
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="SalesPulse Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    st.markdown(
        f"<style>{(config.ASSETS_DIR / 'style.css').read_text()}</style>",
        unsafe_allow_html=True,
    )
except FileNotFoundError:
    pass


# --------------------------------------------------------------------------- #
# Session state
# --------------------------------------------------------------------------- #
def init_state():
    for k, v in {
        "df_raw": None,
        "df": None,
        "mapping": {},
        "filters": {},
        "data_source": None,
    }.items():
        st.session_state.setdefault(k, v)


init_state()


# --------------------------------------------------------------------------- #
# Sidebar
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="title">📈 SalesPulse</div>
            <div class="subtitle">Business Analytics</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio(
        "NAVIGATION",
        options=[
            "Overview",
            "Sales Analysis",
            "Product Performance",
            "Customer Insights",
            "Regional Analysis",
            "Reports",
            "Settings",
        ],
    )

    st.markdown("---")

    # Dataset status
    if st.session_state["df"] is not None:
        df_cur = st.session_state["df"]
        st.markdown(f"**Dataset loaded**")
        st.caption(f"{len(df_cur):,} rows · {df_cur.shape[1]} columns")
        if "order_date" in df_cur.columns:
            rng = f"{df_cur['order_date'].min():%Y-%m-%d} → {df_cur['order_date'].max():%Y-%m-%d}"
            st.caption(rng)
    else:
        st.markdown("**No dataset**")
        st.caption("Upload a CSV/Excel file or load the sample.")


# --------------------------------------------------------------------------- #
# Top bar
# --------------------------------------------------------------------------- #
def render_topbar(subtitle: str):
    if st.session_state["df"] is not None:
        status = '<span class="status status-ready">● Data loaded</span>'
    else:
        status = '<span class="status status-pending">● Awaiting data</span>'

    st.markdown(
        f"""
        <div class="topbar">
            <div class="brand">SalesPulse Analytics <small>{subtitle}</small></div>
            {status}
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------- #
# Data upload / load UI — shown on first visit
# --------------------------------------------------------------------------- #
def render_data_loader_ui():
    st.markdown("## 📂 Load Business Data")
    st.caption(
        "Upload a CSV or Excel file, or load the bundled Sample Superstore dataset. "
        "Required fields: **order_date** and **sales**."
    )

    tab1, tab2, tab3 = st.tabs(["📤 Upload File", "📦 Sample Dataset", "🗺 Column Mapping"])

    # ---- Upload tab
    with tab1:
        uploaded = st.file_uploader(
            "Upload CSV or Excel",
            type=["csv", "xlsx", "xls"],
            key="upload_widget",
        )

        if uploaded is not None:
            try:
                raw_bytes = uploaded.getvalue()
                raw_df = data_loader.load_from_upload(raw_bytes, uploaded.name)
            except Exception as e:
                st.error(f"Could not read the file: {e}")
                return

            is_valid, issues = data_loader.validate_upload(raw_df)
            if not is_valid:
                for issue in issues:
                    st.error(issue)
                return

            st.success(f"Loaded **{uploaded.name}** — {len(raw_df):,} rows × {raw_df.shape[1]} columns")
            st.markdown("**Preview (first 10 rows):**")
            st.dataframe(raw_df.head(10), use_container_width=True)

            auto_map = data_loader.auto_map_columns(list(raw_df.columns))
            st.markdown("**Detected column mapping:**")
            map_df = pd.DataFrame({
                "Business field": list(data_loader.FIELD_ALIASES.keys()),
                "Detected column": [auto_map.get(k, "") for k in data_loader.FIELD_ALIASES.keys()],
            })
            st.dataframe(map_df, use_container_width=True, hide_index=True)

            col1, col2 = st.columns([1, 3])
            with col1:
                if st.button("✅ Use this file", type="primary"):
                    mapped = data_loader.apply_column_mapping(raw_df, auto_map)
                    missing = data_loader.missing_required_fields(mapped)
                    if missing:
                        st.error(
                            f"Required fields missing: {', '.join(missing)}. "
                            "Use the **Column Mapping** tab to fix."
                        )
                    else:
                        st.session_state["df_raw"] = raw_df
                        st.session_state["mapping"] = auto_map
                        st.session_state["df"] = preprocessing.clean_dataframe(mapped)
                        st.session_state["data_source"] = uploaded.name
                        st.rerun()

    # ---- Sample dataset tab
    with tab2:
        st.markdown(
            "The bundled **Sample Superstore** dataset is a widely used retail sales dataset "
            "with 9,994 orders across US regions, categories, and customer segments."
        )
        if st.button("📦 Load Sample Superstore", type="primary"):
            try:
                raw = data_loader.load_sample()
                mapping = {k: v for k, v in config.SUPERSTORE_COLUMNS.items() if v in raw.columns}
                mapped = data_loader.apply_column_mapping(raw, mapping)
                st.session_state["df_raw"] = raw
                st.session_state["mapping"] = mapping
                st.session_state["df"] = preprocessing.clean_dataframe(mapped)
                st.session_state["data_source"] = "Sample Superstore"
                st.rerun()
            except FileNotFoundError as e:
                st.error(str(e))
                st.info(
                    "Download the Sample Superstore dataset from "
                    "[kaggle.com/datasets/vivek468/superstore-dataset-final]"
                    "(https://www.kaggle.com/datasets/vivek468/superstore-dataset-final) "
                    "and place it in `data/superstore.csv`."
                )

    # ---- Column Mapping tab
    with tab3:
        if st.session_state["df_raw"] is None:
            st.info("Load a file first, then use this tab to adjust the column mapping.")
            return

        raw_cols = list(st.session_state["df_raw"].columns)
        st.markdown(
            "If auto-detection missed a column, map it manually below. "
            "**Order date** and **sales** are required."
        )

        updated_mapping = {}
        for canonical, aliases in data_loader.FIELD_ALIASES.items():
            current = st.session_state["mapping"].get(canonical, "")
            options = [""] + raw_cols
            idx = options.index(current) if current in options else 0
            required_marker = " *" if canonical in REQUIRED_FIELDS else ""
            updated_mapping[canonical] = st.selectbox(
                f"{canonical}{required_marker}",
                options=options,
                index=idx,
                key=f"map_{canonical}",
            )

        if st.button("✅ Apply mapping", type="primary"):
            mapped = data_loader.apply_column_mapping(
                st.session_state["df_raw"], updated_mapping
            )
            missing = data_loader.missing_required_fields(mapped)
            if missing:
                st.error(f"Required fields still missing: {', '.join(missing)}")
            else:
                st.session_state["mapping"] = updated_mapping
                st.session_state["df"] = preprocessing.clean_dataframe(mapped)
                st.success("Mapping applied.")
                st.rerun()


# --------------------------------------------------------------------------- #
# Global filter bar (rendered on analytical pages)
# --------------------------------------------------------------------------- #
def render_filter_bar(df: pd.DataFrame) -> pd.DataFrame:
    """Render the filter bar and return the filtered DataFrame."""
    with st.container():
        cols = st.columns([2, 2, 2, 2, 1.5, 1])

        start_date, end_date = None, None
        if "order_date" in df.columns:
            min_d = df["order_date"].min().date()
            max_d = df["order_date"].max().date()
            with cols[0]:
                start_date = st.date_input("From", min_d, min_value=min_d, max_value=max_d)
            with cols[1]:
                end_date = st.date_input("To", max_d, min_value=min_d, max_value=max_d)

        categories, regions, segments = None, None, None
        if "category" in df.columns:
            with cols[2]:
                categories = st.multiselect(
                    "Category",
                    options=sorted(df["category"].dropna().unique().tolist()),
                    default=[],
                    placeholder="All categories",
                )
        if "region" in df.columns:
            with cols[3]:
                regions = st.multiselect(
                    "Region",
                    options=sorted(df["region"].dropna().unique().tolist()),
                    default=[],
                    placeholder="All regions",
                )
        if "segment" in df.columns:
            with cols[4]:
                segments = st.multiselect(
                    "Segment",
                    options=sorted(df["segment"].dropna().unique().tolist()),
                    default=[],
                    placeholder="All segments",
                )

        with cols[5]:
            search = st.text_input("Search", placeholder="product / customer…")

    filtered = analytics.apply_filters(
        df,
        start_date=start_date,
        end_date=end_date,
        categories=categories or None,
        regions=regions or None,
        segments=segments or None,
        search=search or None,
    )

    st.session_state["filters"] = {
        "start_date": str(start_date) if start_date else "—",
        "end_date": str(end_date) if end_date else "—",
        "category": ", ".join(categories) if categories else "All",
        "region": ", ".join(regions) if regions else "All",
        "segment": ", ".join(segments) if segments else "All",
        "search": search or "—",
    }
    return filtered


# --------------------------------------------------------------------------- #
# Chart helpers
# --------------------------------------------------------------------------- #
def _apply_theme(fig, height=340):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="Segoe UI, system-ui, sans-serif", size=12, color="#2d3748"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#e6eaf0", zeroline=False)
    return fig


def kpi_card(label: str, value: str, icon: str = "", delta: str | None = None,
             delta_dir: str | None = None):
    delta_html = ""
    if delta:
        delta_html = f'<div class="delta {delta_dir or ""}">{delta}</div>'
    st.markdown(
        f"""
        <div class="stat-card">
            <div class="label">{label}</div>
            <div class="value">{value}</div>
            {delta_html}
            <div class="icon">{icon}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------- #
# PAGE: Overview
# --------------------------------------------------------------------------- #
def page_overview():
    render_topbar("Overview")
    st.markdown("## 📊 Executive Overview")

    df = st.session_state["df"]
    if df is None:
        render_data_loader_ui()
        return

    filtered = render_filter_bar(df)
    if filtered.empty:
        st.warning("No records match your filters.")
        return

    # KPIs
    revenue = analytics.kpi_total_revenue(filtered)
    profit = analytics.kpi_total_profit(filtered)
    orders = analytics.kpi_total_orders(filtered)
    aov = analytics.kpi_aov(filtered)
    margin = analytics.kpi_profit_margin(filtered)
    customers = analytics.kpi_customers(filtered)
    growth = analytics.kpi_growth(filtered)

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi_card("Total Revenue", f"${revenue:,.0f}", "💰")
    with c2:
        kpi_card("Total Profit", f"${profit:,.0f}", "📈",
                 delta=f"{margin*100:.1f}% margin", delta_dir="up" if margin > 0 else "down")
    with c3:
        kpi_card("Total Orders", f"{orders:,}", "🧾")
    with c4:
        kpi_card("Avg Order Value", f"${aov:,.2f}", "📦")
    with c5:
        delta_txt = f"{growth:+.1f}% MoM" if growth else "n/a"
        kpi_card("Growth", f"{growth:+.1f}%" if growth else "—", "🚀",
                 delta=delta_txt, delta_dir="up" if growth >= 0 else "down")

    st.markdown("---")

    # Sales trend + category donut
    left, right = st.columns([2, 1])

    with left:
        st.markdown("### Sales Trend")
        trend = analytics.monthly_trend(filtered, "sales")
        if not trend.empty:
            fig = px.line(
                trend, x="month", y="sales",
                markers=True,
                color_discrete_sequence=[COLORS["blue"]],
            )
            fig.update_traces(line=dict(width=2.5), marker=dict(size=6))
            _apply_theme(fig, 320)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No date data available for trend.")

    with right:
        st.markdown("### Category Contribution")
        cat = analytics.category_performance(filtered)
        if not cat.empty and "sales" in cat.columns:
            fig = px.pie(
                cat, names="category", values="sales", hole=0.55,
                color_discrete_sequence=COLORS["chart_sequence"],
            )
            fig.update_traces(textposition="outside", textinfo="percent+label")
            _apply_theme(fig, 320)
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    # Profit by region + recent transactions
    left, right = st.columns([1, 1])

    with left:
        st.markdown("### Profit by Region")
        reg = analytics.regional_performance(filtered)
        if not reg.empty and "profit" in reg.columns:
            colors = [COLORS["green"] if p >= 0 else COLORS["red"] for p in reg["profit"]]
            fig = go.Figure(go.Bar(
                x=reg["region"], y=reg["profit"],
                marker_color=colors,
                text=[f"${v:,.0f}" for v in reg["profit"]],
                textposition="outside",
            ))
            _apply_theme(fig, 320)
            st.plotly_chart(fig, use_container_width=True)

    with right:
        st.markdown("### Recent Transactions")
        recent = analytics.recent_transactions(filtered, n=8)
        if not recent.empty:
            st.dataframe(recent, use_container_width=True, hide_index=True)

    # Bottom row: customers + quantity
    c1, c2 = st.columns(2)
    with c1:
        kpi_card("Unique Customers", f"{customers:,}", "👥")
    with c2:
        kpi_card("Total Quantity Sold", f"{analytics.kpi_total_quantity(filtered):,}", "📦")


# --------------------------------------------------------------------------- #
# PAGE: Sales Analysis
# --------------------------------------------------------------------------- #
def page_sales():
    render_topbar("Sales Analysis")
    st.markdown("## 📈 Sales Analysis")

    df = st.session_state["df"]
    if df is None:
        render_data_loader_ui()
        return

    filtered = render_filter_bar(df)
    if filtered.empty:
        st.warning("No records match your filters.")
        return

    # Trend granularity
    granularity = st.radio(
        "Time granularity",
        ["Monthly", "Quarterly", "Yearly"],
        horizontal=True,
        key="granularity",
    )

    if granularity == "Monthly":
        trend = analytics.monthly_trend(filtered, "sales")
        profit_trend = analytics.monthly_trend(filtered, "profit")
        x_col = "month"
    elif granularity == "Quarterly":
        trend = analytics.quarterly_trend(filtered, "sales")
        profit_trend = analytics.quarterly_trend(filtered, "profit")
        x_col = "quarter"
    else:
        trend = analytics.yearly_trend(filtered, "sales")
        profit_trend = analytics.yearly_trend(filtered, "profit")
        x_col = "year"

    if not trend.empty:
        st.markdown(f"### Revenue & Profit Trend ({granularity})")
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=trend[x_col], y=trend["sales"],
            name="Revenue", marker_color=COLORS["blue"],
            text=[f"${v:,.0f}" for v in trend["sales"]],
            textposition="outside",
        ))
        if not profit_trend.empty and "profit" in profit_trend.columns:
            fig.add_trace(go.Scatter(
                x=profit_trend[x_col], y=profit_trend["profit"],
                name="Profit", mode="lines+markers",
                line=dict(color=COLORS["green"], width=2.5),
                marker=dict(size=7),
            ))
        _apply_theme(fig, 380)
        st.plotly_chart(fig, use_container_width=True)

        # Summary table
        with st.expander("📋 Trend data"):
            st.dataframe(trend, use_container_width=True, hide_index=True)

    # Day-of-week analysis
    if "weekday" in filtered.columns:
        st.markdown("### Sales by Day of Week")
        order_days = ["Monday", "Tuesday", "Wednesday", "Thursday",
                      "Friday", "Saturday", "Sunday"]
        wd = (filtered.groupby("weekday", as_index=False)["sales"].sum()
              .assign(weekday=lambda x: pd.Categorical(x["weekday"],
                                                        categories=order_days,
                                                        ordered=True))
              .sort_values("weekday"))
        fig = px.bar(wd, x="weekday", y="sales",
                     color_discrete_sequence=[COLORS["blue"]])
        _apply_theme(fig, 300)
        st.plotly_chart(fig, use_container_width=True)

    # Year-over-year comparison
    if "year" in filtered.columns and filtered["year"].nunique() > 1:
        st.markdown("### Year-over-Year Comparison")
        ym = (filtered.groupby(["year", "month_name"], as_index=False)["sales"].sum())
        month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                       "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        ym["month_name"] = pd.Categorical(ym["month_name"],
                                           categories=month_order, ordered=True)
        ym = ym.sort_values("month_name")
        fig = px.line(ym, x="month_name", y="sales", color="year", markers=True,
                      color_discrete_sequence=COLORS["chart_sequence"])
        _apply_theme(fig, 320)
        st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------- #
# PAGE: Product Performance
# --------------------------------------------------------------------------- #
def page_products():
    render_topbar("Product Performance")
    st.markdown("## 🏆 Product Performance")

    df = st.session_state["df"]
    if df is None:
        render_data_loader_ui()
        return

    filtered = render_filter_bar(df)
    if filtered.empty:
        st.warning("No records match your filters.")
        return

    # Category overview
    st.markdown("### Category Breakdown")
    cat = analytics.category_performance(filtered)
    if not cat.empty:
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(cat, x="category", y="sales",
                         color="sales", color_continuous_scale="Blues",
                         text_auto=".2s")
            _apply_theme(fig, 300)
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            if "profit" in cat.columns:
                fig = px.bar(cat, x="category", y="profit",
                             color="profit",
                             color_continuous_scale=["#fc8181", "#f6e05e", "#68d391"])
                _apply_theme(fig, 300)
                st.plotly_chart(fig, use_container_width=True)

        st.dataframe(cat, use_container_width=True, hide_index=True)

    # Top & bottom products
    st.markdown("---")
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("### 🥇 Top 10 Products by Revenue")
        top = analytics.top_products(filtered, n=10)
        if not top.empty:
            fig = px.bar(top.sort_values("sales"), x="sales", y="product",
                         orientation="h",
                         color="sales", color_continuous_scale="Blues",
                         text="sales")
            fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
            _apply_theme(fig, 420)
            st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.markdown("### 🥉 Bottom 10 Products by Revenue")
        bottom = analytics.bottom_products(filtered, n=10)
        if not bottom.empty:
            fig = px.bar(bottom.sort_values("sales", ascending=False),
                         x="sales", y="product",
                         orientation="h",
                         color_discrete_sequence=[COLORS["grey"]],
                         text="sales")
            fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
            _apply_theme(fig, 420)
            st.plotly_chart(fig, use_container_width=True)

    # Detailed product table
    st.markdown("---")
    st.markdown("### All Products")
    with st.expander("📋 Show full product table"):
        top_all = analytics.top_products(filtered, n=200)
        if not top_all.empty:
            st.dataframe(top_all, use_container_width=True, hide_index=True)

    # Product × profit scatter
    if "profit" in filtered.columns and "product" in filtered.columns:
        st.markdown("### Revenue vs Profit — Product Scatter")
        product_agg = (filtered.groupby("product", as_index=False)
                       .agg(sales=("sales", "sum"), profit=("profit", "sum"),
                            quantity=("quantity", "sum") if "quantity" in filtered.columns
                            else ("sales", "size")))
        fig = px.scatter(
            product_agg, x="sales", y="profit",
            size="quantity", color="profit",
            color_continuous_scale=["#fc8181", "#f6e05e", "#68d391"],
            hover_name="product",
            size_max=40,
        )
        fig.add_hline(y=0, line_dash="dash", line_color="grey", opacity=0.4)
        _apply_theme(fig, 400)
        st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------- #
# PAGE: Customer Insights
# --------------------------------------------------------------------------- #
def page_customers():
    render_topbar("Customer Insights")
    st.markdown("## 👥 Customer Insights")

    df = st.session_state["df"]
    if df is None:
        render_data_loader_ui()
        return

    filtered = render_filter_bar(df)
    if filtered.empty:
        st.warning("No records match your filters.")
        return

    # Segment overview
    st.markdown("### Segment Analysis")
    seg = analytics.customer_segments(filtered)
    if not seg.empty:
        c1, c2 = st.columns(2)

        with c1:
            fig = px.pie(seg, names="segment", values="sales", hole=0.55,
                         color_discrete_sequence=COLORS["chart_sequence"])
            fig.update_traces(textposition="outside", textinfo="percent+label")
            _apply_theme(fig, 340)
            fig.update_layout(showlegend=False, title="Revenue by Segment")
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            if "profit" in seg.columns:
                fig = px.bar(seg, x="segment", y=["sales", "profit"],
                             barmode="group",
                             color_discrete_sequence=[COLORS["blue"], COLORS["green"]])
                _apply_theme(fig, 340)
                fig.update_layout(title="Revenue vs Profit by Segment")
                st.plotly_chart(fig, use_container_width=True)

        st.dataframe(seg, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Top customers
    st.markdown("### Top 10 Customers")
    top_cust = analytics.top_customers(filtered, n=10)
    if not top_cust.empty:
        fig = px.bar(top_cust.sort_values("sales"), x="sales", y="customer",
                     orientation="h",
                     color="sales", color_continuous_scale="Blues",
                     text="sales")
        fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
        _apply_theme(fig, 400)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No customer data available.")

    # Order frequency distribution
    if "customer_id" in filtered.columns and "order_id" in filtered.columns:
        st.markdown("### Order Frequency Distribution")
        freq = (filtered.groupby("customer_id")["order_id"].nunique()
                .value_counts().sort_index().reset_index())
        freq.columns = ["orders", "customers"]
        fig = px.bar(freq, x="orders", y="customers",
                     color_discrete_sequence=[COLORS["blue"]])
        _apply_theme(fig, 300)
        st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------- #
# PAGE: Regional Analysis
# --------------------------------------------------------------------------- #
def page_regions():
    render_topbar("Regional Analysis")
    st.markdown("## 🌍 Regional Analysis")

    df = st.session_state["df"]
    if df is None:
        render_data_loader_ui()
        return

    filtered = render_filter_bar(df)
    if filtered.empty:
        st.warning("No records match your filters.")
        return

    # Region overview
    st.markdown("### Performance by Region")
    reg = analytics.regional_performance(filtered)
    if reg.empty:
        st.info("No region data available in the current dataset.")
        return

    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(reg, x="region", y="sales",
                     color="sales", color_continuous_scale="Blues",
                     text="sales")
        fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
        _apply_theme(fig, 320)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        if "profit" in reg.columns:
            colors = [COLORS["green"] if p >= 0 else COLORS["red"] for p in reg["profit"]]
            fig = go.Figure(go.Bar(
                x=reg["region"], y=reg["profit"],
                marker_color=colors,
                text=[f"${v:,.0f}" for v in reg["profit"]],
                textposition="outside",
            ))
            _apply_theme(fig, 320)
            st.plotly_chart(fig, use_container_width=True)

    st.dataframe(reg, use_container_width=True, hide_index=True)

    # Top states
    st.markdown("---")
    st.markdown("### Top 15 States by Revenue")
    states = analytics.state_performance(filtered, n=15)
    if not states.empty:
        fig = px.bar(states.sort_values("sales"), x="sales", y="state",
                     orientation="h",
                     color="sales", color_continuous_scale="Blues",
                     text="sales")
        fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside")
        _apply_theme(fig, 420)
        st.plotly_chart(fig, use_container_width=True)

    # Region × category heatmap
    if "category" in filtered.columns and "region" in filtered.columns:
        st.markdown("### Region × Category Revenue Heatmap")
        pivot = filtered.pivot_table(
            values="sales", index="region", columns="category",
            aggfunc="sum", fill_value=0
        )
        fig = px.imshow(pivot, color_continuous_scale="Blues", aspect="auto",
                        text_auto=".2s")
        _apply_theme(fig, 320)
        st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------- #
# PAGE: Reports
# --------------------------------------------------------------------------- #
def page_reports():
    render_topbar("Reports")
    st.markdown("## 📄 Reports & Export")

    df = st.session_state["df"]
    if df is None:
        render_data_loader_ui()
        return

    filtered = render_filter_bar(df)
    if filtered.empty:
        st.warning("No records match your filters.")
        return

    st.markdown("### Summary Report")
    kpis = {
        "Total Revenue": f"${analytics.kpi_total_revenue(filtered):,.2f}",
        "Total Profit": f"${analytics.kpi_total_profit(filtered):,.2f}",
        "Total Orders": analytics.kpi_total_orders(filtered),
        "Avg Order Value": f"${analytics.kpi_aov(filtered):,.2f}",
        "Profit Margin": f"{analytics.kpi_profit_margin(filtered)*100:.2f}%",
        "Unique Customers": analytics.kpi_customers(filtered),
        "Total Quantity": analytics.kpi_total_quantity(filtered),
    }
    st.dataframe(pd.DataFrame(list(kpis.items()), columns=["Metric", "Value"]),
                 use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("### Download Reports")

    tabs = st.tabs([
        "📊 Summary",
        "🏷 Category",
        "📅 Monthly",
        "🌍 Region",
        "🏆 Product",
        "📋 Filtered Data",
    ])

    with tabs[0]:
        report = reports.build_summary_report(filtered, kpis, st.session_state["filters"])
        c1, c2 = st.columns(2)
        c1.download_button(
            "📥 Download CSV",
            reports.to_csv_bytes(report),
            file_name="summary_report.csv",
            mime="text/csv",
        )
        c2.download_button(
            "📥 Download Excel",
            reports.to_excel_bytes(report, "Summary"),
            file_name="summary_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.dataframe(report, use_container_width=True, hide_index=True)

    with tabs[1]:
        cat_report = reports.build_category_report(filtered)
        if not cat_report.empty:
            c1, c2 = st.columns(2)
            c1.download_button(
                "📥 CSV",
                reports.to_csv_bytes(cat_report),
                file_name="category_report.csv",
                mime="text/csv",
            )
            c2.download_button(
                "📥 Excel",
                reports.to_excel_bytes(cat_report, "Category"),
                file_name="category_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.dataframe(cat_report, use_container_width=True, hide_index=True)

    with tabs[2]:
        monthly = reports.build_monthly_report(filtered)
        if not monthly.empty:
            c1, c2 = st.columns(2)
            c1.download_button(
                "📥 CSV",
                reports.to_csv_bytes(monthly),
                file_name="monthly_report.csv",
                mime="text/csv",
            )
            c2.download_button(
                "📥 Excel",
                reports.to_excel_bytes(monthly, "Monthly"),
                file_name="monthly_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.dataframe(monthly, use_container_width=True, hide_index=True)

    with tabs[3]:
        reg = reports.build_region_report(filtered)
        if not reg.empty:
            c1, c2 = st.columns(2)
            c1.download_button(
                "📥 CSV",
                reports.to_csv_bytes(reg),
                file_name="region_report.csv",
                mime="text/csv",
            )
            c2.download_button(
                "📥 Excel",
                reports.to_excel_bytes(reg, "Region"),
                file_name="region_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.dataframe(reg, use_container_width=True, hide_index=True)

    with tabs[4]:
        prod = reports.build_product_report(filtered)
        if not prod.empty:
            c1, c2 = st.columns(2)
            c1.download_button(
                "📥 CSV",
                reports.to_csv_bytes(prod),
                file_name="product_report.csv",
                mime="text/csv",
            )
            c2.download_button(
                "📥 Excel",
                reports.to_excel_bytes(prod, "Product"),
                file_name="product_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.dataframe(prod, use_container_width=True, hide_index=True)

    with tabs[5]:
        st.caption(f"Filtered dataset — {len(filtered):,} rows × {filtered.shape[1]} columns")
        st.download_button(
            "📥 Download Filtered Data (CSV)",
            reports.to_csv_bytes(filtered),
            file_name="filtered_data.csv",
            mime="text/csv",
        )
        st.dataframe(filtered.head(100), use_container_width=True, hide_index=True)


# --------------------------------------------------------------------------- #
# PAGE: Settings
# --------------------------------------------------------------------------- #
def page_settings():
    render_topbar("Settings")
    st.markdown("## ⚙️ Settings & Data Management")

    df_raw = st.session_state["df_raw"]
    df = st.session_state["df"]
    source = st.session_state.get("data_source") or "—"

    st.markdown("### Current Dataset")
    if df is not None:
        diag = preprocessing.diagnostics(df)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rows", f"{diag['shape'][0]:,}")
        c2.metric("Columns", diag["shape"][1])
        c3.metric("Duplicates", diag["duplicates"])
        c4.metric("Missing cells", int(diag["missing"].sum()))

        st.markdown(f"**Source:** `{source}`")
        if diag["date_range"]:
            r = diag["date_range"]
            st.markdown(f"**Date range:** {r['min']} → {r['max']} ({r['days']} days)")

        st.markdown("### Column Types")
        dtype_df = pd.DataFrame({
            "Column": df.dtypes.index,
            "Type": df.dtypes.values.astype(str),
            "Missing": [int(df[c].isna().sum()) for c in df.columns],
            "Missing %": [f"{(df[c].isna().mean() * 100):.2f}%" for c in df.columns],
        })
        st.dataframe(dtype_df, use_container_width=True, hide_index=True)

        st.markdown("### Column Mapping")
        map_df = pd.DataFrame([
            {"Business field": k, "Mapped column": v}
            for k, v in st.session_state["mapping"].items()
        ])
        st.dataframe(map_df, use_container_width=True, hide_index=True)

        st.markdown("---")
        if st.button("🗑 Clear dataset"):
            for key in ("df", "df_raw", "mapping", "filters", "data_source"):
                st.session_state[key] = None if key in ("df", "df_raw", "data_source") else {}
            st.rerun()
    else:
        st.info("No dataset loaded. Go to **Overview** to upload one.")

    st.markdown("---")
    st.markdown("### About SalesPulse Analytics")
    st.markdown("""
    SalesPulse Analytics is a business analytics dashboard built with:
    - **Python** — application logic
    - **Pandas & NumPy** — data cleaning, aggregation, KPI calculation
    - **Plotly** — interactive charts
    - **Streamlit** — web UI
    - **openpyxl** — Excel import/export

    **Required fields:** `order_date`, `sales`.  
    **Optional fields:** `profit`, `quantity`, `category`, `sub_category`, `product`,
    `customer`, `customer_id`, `segment`, `region`, `state`, `city`, `country`, `order_id`.

    Uploaded files are processed **in memory** and are not stored on disk unless
    explicitly saved by the user. No data is transmitted to external servers.
    """)


# --------------------------------------------------------------------------- #
# Router
# --------------------------------------------------------------------------- #
PAGES = {
    "Overview": page_overview,
    "Sales Analysis": page_sales,
    "Product Performance": page_products,
    "Customer Insights": page_customers,
    "Regional Analysis": page_regions,
    "Reports": page_reports,
    "Settings": page_settings,
}

PAGES[page]()