"""Constants for the Better To-do integration."""

DOMAIN = "better_todo"

CONF_TODO_LIST_NAME = "todo_list_name"
CONF_STORAGE_KEY = "storage_key"
CONF_COMPLETED_CLEANUP_ENABLED = "completed_cleanup_enabled"
CONF_COMPLETED_RETENTION_MONTHS = "completed_retention_months"
CONF_COMPLETED_RETENTION_WEEKS = "completed_retention_weeks"
CONF_SHOPPING_CATEGORY_OVERRIDES = "shopping_category_overrides"
CONF_SHOPPING_CUSTOM_CATEGORIES = "shopping_custom_categories"
CONF_SHOPPING_CATEGORY_LABELS = "shopping_category_labels"
CONF_SHOPPING_SYNC_SOURCES = "shopping_sync_sources"
CONF_SHOPPING_SYNC_TARGETS = "shopping_sync_targets"
CONF_TASK_SYNC_TARGETS = "task_sync_targets"
DEFAULT_COMPLETED_RETENTION_MONTHS = 1

STORAGE_PATH = ".storage/better_todo.{key}.ics"
DEFAULT_SHOPPING_LIST_NAME = "Shopping List"
DEFAULT_SHOPPING_LIST_KEY = "default_shopping_list"
DATA_DEFAULT_LIST_ADDED = "default_list_added"
SHOPPING_SYNC_STORAGE_PATH = ".storage/better_todo.shopping_sync.json"
SHOPPING_HISTORY_STORAGE_PATH = ".storage/better_todo.shopping_history.json"
LIST_SYNC_STORAGE_PATH = ".storage/better_todo.sync.{key}.json"

# Stable category identifiers used by the built-in Shopping List. The frontend
# translates these labels and only renders categories that contain products.
SHOPPING_CATEGORIES = (
    "produce",
    "bakery",
    "meat_seafood",
    "seafood",
    "deli",
    "dairy_eggs",
    "plant_based",
    "pantry",
    "grains_legumes",
    "canned_jarred",
    "condiments_spices",
    "baking",
    "breakfast",
    "snacks_sweets",
    "frozen",
    "beverages",
    "coffee_tea",
    "household",
    "personal_care",
    "health",
    "baby",
    "pets",
    "other",
)

# Custom service names
SERVICE_SET_TASK_RECURRENCE = "set_task_recurrence"
SERVICE_SET_TASK_DETAILS = "set_task_details"
SERVICE_SET_TASK_PRIORITY = "set_task_priority"

# Service field names
ATTR_ITEM = "item"
ATTR_RRULE = "rrule"
ATTR_QUANTITY = "quantity"
ATTR_UNIT = "unit"
ATTR_CATEGORY = "category"
ATTR_NOTES = "notes"
ATTR_PRIORITY = "priority"

# Legacy prefixes used in v0.3.x description encoding.
DESC_QUANTITY_PREFIX = "Quantity: "
DESC_CATEGORY_PREFIX = "Category: "

# v0.4.0 description tag names.
DESC_TAG_QUANTITY = "quantity"
DESC_TAG_UNIT = "unit"
DESC_TAG_CATEGORY = "category"
DESC_TAG_CATEGORY_MODE = "category_mode"
DESC_TAG_REPEAT = "repeat"
