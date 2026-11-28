"""Constants for the Maribyrnong Bins integration."""

from datetime import timedelta

DOMAIN = "maribyrnong_bins"

CONF_ADDRESS = "address"
CONF_PROPERTY_CODE = "property_code"

UPDATE_INTERVAL = timedelta(minutes=60)

# How many days of collections to request from the council API. The sensor only
# looks at the next 7 days, the extra is slack so the state stays correct
# between coordinator refreshes (e.g. just after midnight).
FETCH_DAYS = 14
