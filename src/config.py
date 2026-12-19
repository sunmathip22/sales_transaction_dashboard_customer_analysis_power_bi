"""Central configuration, paths, palettes, and canonical mappings for the project."""

from pathlib import Path

# Project directories (all relative to project root via pathlib)
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_PATH: Path = DATA_DIR / "raw" / "Sales_transactions_2022_2025.csv"
DATA_DICTIONARY_PATH: Path = DATA_DIR / "data_dictionary.md"
CLEANED_DIR: Path = DATA_DIR / "cleaned"
CLEANED_DATA_PATH: Path = CLEANED_DIR / "cleaned_sales_transactions.csv"
CLEANING_LOG_PATH: Path = CLEANED_DIR / "cleaning_log.md"

ANALYSIS_DIR: Path = PROJECT_ROOT / "analysis"
ANALYSIS_SUMMARY_PATH: Path = ANALYSIS_DIR / "analysis_summary.md"
VISUALS_DIR: Path = PROJECT_ROOT / "visuals"
POWERBI_DIR: Path = PROJECT_ROOT / "powerbi"
NOTEBOOKS_DIR: Path = PROJECT_ROOT / "notebooks"
APP_DIR: Path = PROJECT_ROOT / "app"

# Consistent Navy / Blue / Teal Visual Palette
PALETTE = {
    "navy": "#0A2540",
    "deep_blue": "#0F4C81",
    "steel_blue": "#1E6FA8",
    "teal": "#0D9488",
    "cyan": "#06B6D4",
    "slate": "#475569",
    "light_gray": "#E2E8F0",
    "bg_light": "#F8FAFC",
    "accent_amber": "#D97706",
    "accent_coral": "#DC2626",
}

CHART_COLOR_SEQUENCE = [
    "#0A2540",
    "#0F4C81",
    "#0D9488",
    "#2563EB",
    "#06B6D4",
    "#64748B",
]

# Canonical Text Standardization Mappings
GENDER_MAP = {
    "male": "Male",
    "female": "Female",
    "non-binary": "Non-binary",
    "non binary": "Non-binary",
}

CATEGORY_MAP = {
    "electronics": "Electronics",
    "office supplies": "Office Supplies",
    "furniture": "Furniture",
    "appliances": "Appliances",
}

PAYMENT_MAP = {
    "credit card": "Credit Card",
    "debit card": "Debit Card",
    "debitcard": "Debit Card",
    "paypal": "PayPal",
    "bank transfer": "Bank Transfer",
    "apple pay": "Apple Pay",
    "cash": "Cash",
}

STATUS_MAP = {
    "completed": "Completed",
    "shipped": "Shipped",
    "returned": "Returned",
    "processing": "Processing",
    "cancelled": "Cancelled",
}

# Authoritative Store_ID -> Location Reference Mapping
STORE_REFERENCE = {
    "AUS-01": ("Austin Business", "United States", "South", "Austin"),
    "CHI-01": ("Chicago Loop", "United States", "Midwest", "Chicago"),
    "COL-01": ("Cologne Business", "Germany", "North Rhine-Westphalia", "Cologne"),
    "LA-01": ("Los Angeles Downtown", "United States", "West", "Los Angeles"),
    "LON-01": ("London City", "United Kingdom", "England", "London"),
    "MAN-01": ("Manchester North", "United Kingdom", "England", "Manchester"),
    "MUC-01": ("Munich Zentrum", "Germany", "Bavaria", "Munich"),
    "NYC-01": ("New York Central", "United States", "Northeast", "New York"),
    "PAR-01": ("Paris Central", "France", "Île-de-France", "Paris"),
    "SYD-01": ("Sydney CBD", "Australia", "New South Wales", "Sydney"),
    "TOR-01": ("Toronto Central", "Canada", "Ontario", "Toronto"),
    "VAN-01": ("Vancouver West", "Canada", "British Columbia", "Vancouver"),
}

MONTH_ORDER = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]

# Expected Baseline KPIs (Full Unfiltered Dataset) for Cross-Checking
EXPECTED_BENCHMARKS = {
    "total_rows_raw": 18045,
    "exact_duplicates": 45,
    "total_rows_cleaned": 18000,
    "total_sales": 8234090.60,
    "total_orders": 14541,
    "total_customers": 4882,
    "average_order_value": 566.27,
    "top_channel": "Online",
    "top_channel_sales": 3112092.21,
    "top_segment": "Consumer",
    "top_segment_sales": 3666739.39,
}
