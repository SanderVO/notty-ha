"""Constants for the Notty / Revo-loo integration."""
from datetime import timedelta

DOMAIN = "notty"
NAME = "Notty / Revo-loo"

CONF_EMAIL = "email"
CONF_TOKEN = "token"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_USER_ID = "user_id"
CONF_REGION = "region_code"

DEFAULT_SCAN_INTERVAL = timedelta(seconds=60)
MIN_SCAN_INTERVAL = 30

# Verified against the live API: the email-code flow uses scene 1 and
# device_id "1" (not the "android" enum name), plus the app version number.
CODE_TYPE_ID_LOGIN = 1
CLIENT_ID = "0"
LOGIN_DEVICE_ID = "1"
APP_VERSION_NUMBER = "1.1.30+76"
APP_USER_AGENT = "4.1.0;android;6.0.1;default;A001"
DEFAULT_REGION = "NL"

API_BASE = "https://api.nottycat.com"

# status values observed on the litter box
STATUS_IDLE = 0
STATUS_CLEANING = 4

# Only values observed on hardware are translated; anything else is shown as-is.
STATUS_LABELS = {
    0: "Idle",
    4: "Cleaning",
}

LITTER_MODES = {1: "Auto", 2: "Scheduled", 3: "Soft stool"}

# one_key action codes, traced through the app and validated live
ONE_KEY_ACTIONS = {"clean": 1, "empty": 2, "level": 3}

# reminder operations
REMINDER_ENABLE = 1
REMINDER_DISABLE = 2
REMINDER_UPDATE = 3
LITTER_CYCLE_RANGE = (5, 30)
BAG_CYCLE_RANGE = (2, 15)

# product type -> API resource
DEVICE_KINDS = {
    2: "litter_box",
    3: "water_dispenser",
    4: "feeder",
}

LITTER = "litter_box"
WATER = "water_dispenser"
FEEDER = "feeder"
