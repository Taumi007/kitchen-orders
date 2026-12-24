"""Constants for Kitchen Orders."""

DOMAIN = "kitchen_orders"
VERSION = "0.1.0b1"

STORAGE_KEY = f"{DOMAIN}.data"
STORAGE_VERSION = 1

PANEL_URL = "kitchen-orders"
PANEL_ELEMENT = "kitchen-orders-panel"
# versioned path: every update gets new URLs for all frontend modules
URL_STATIC = f"/{DOMAIN}_static/{VERSION}"

CONF_TITLE = "title"
DEFAULT_TITLE = "Küchenbestellung"

KEEP_DAYS = 7  # closed orders
DAY_START = 5  # ticket numbers start again at 1 at this hour, not in the middle of the shift
