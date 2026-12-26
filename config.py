"""Central configuration for SalesPulse Analytics."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"

DATA_DIR.mkdir(exist_ok=True)

# Sample dataset
SAMPLE_DATASET = DATA_DIR / "superstore.csv"

# Mapping: canonical business field -> possible column name variants
# Used for auto-detection and manual mapping in the upload workflow.
FIELD_ALIASES = {
    "order_date":     ["order date", "order_date", "date", "orderdate", "order dt"],
    "ship_date":      ["ship date", "ship_date", "shipdate"],
    "sales":          ["sales", "revenue", "amount", "total", "sales_amount"],
    "profit":         ["profit", "margin", "net_profit", "profit_amount"],
    "quantity":       ["quantity", "qty", "units", "units_sold"],
    "discount":       ["discount", "disc", "discount_pct"],
    "category":       ["category", "product_category", "cat"],
    "sub_category":   ["sub-category", "sub_category", "subcategory"],
    "product":        ["product name", "product", "product_name", "item"],
    "customer":       ["customer name", "customer", "customer_name", "client"],
    "customer_id":    ["customer id", "customer_id", "cust_id"],
    "segment":        ["segment", "customer_segment", "cust_segment"],
    "region":         ["region", "area", "zone"],
    "state":          ["state", "province"],
    "city":           ["city", "town"],
    "country":        ["country", "nation"],
    "order_id":       ["order id", "order_id", "orderid", "invoice_id"],
}

# Fields required for the dashboard to function
REQUIRED_FIELDS = ["order_date", "sales"]

# Fields used in the default Superstore dataset
SUPERSTORE_COLUMNS = {
    "order_date": "Order Date",
    "ship_date": "Ship Date",
    "sales": "Sales",
    "profit": "Profit",
    "quantity": "Quantity",
    "discount": "Discount",
    "category": "Category",
    "sub_category": "Sub-Category",
    "product": "Product Name",
    "customer": "Customer Name",
    "customer_id": "Customer ID",
    "segment": "Segment",
    "region": "Region",
    "state": "State",
    "city": "City",
    "country": "Country",
    "order_id": "Order ID",
}

# UI palette
COLORS = {
    "navy": "#1e2a4a",
    "blue": "#2b6cb0",
    "blue_light": "#63b3ed",
    "green": "#38a169",
    "red": "#e53e3e",
    "amber": "#d69e2e",
    "grey": "#718096",
    "chart_sequence": [
        "#2b6cb0", "#38a169", "#d69e2e", "#e53e3e",
        "#805ad5", "#dd6b20", "#319795", "#718096",
    ],
}