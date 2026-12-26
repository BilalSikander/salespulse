# 📈 SalesPulse Analytics

**Business Data Analytics & Interactive Dashboard** — a Streamlit application
that turns raw transaction data into KPIs, interactive charts, and downloadable
reports.

## Features

- 📊 **Executive Overview** — KPI cards, sales trend, category donut, region profit, recent transactions
- 📈 **Sales Analysis** — monthly/quarterly/yearly trends, day-of-week breakdown, YoY comparison
- 🏆 **Product Performance** — top/bottom products, category breakdown, revenue-vs-profit scatter
- 👥 **Customer Insights** — segment analysis, top customers, order frequency distribution
- 🌍 **Regional Analysis** — region performance, top states, region × category heatmap
- 📄 **Reports** — CSV & Excel export for summary, category, monthly, region, product, and filtered data
- ⚙️ **Settings** — inspect dataset, column mapping, type summary, date range

## Dataset

Works with the bundled **Sample Superstore** retail dataset (or any CSV/Excel
file that includes `order_date` and `sales` columns).

**Required fields:**
- `order_date`
- `sales`

**Optional fields:** `profit`, `quantity`, `discount`, `category`, `sub_category`,
`product`, `customer`, `customer_id`, `segment`, `region`, `state`, `city`,
`country`, `order_id`.

Auto-detection maps common column-name variants to canonical field names —
and you can always adjust the mapping manually in the **Column Mapping** tab.

## Setup

```bash
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt