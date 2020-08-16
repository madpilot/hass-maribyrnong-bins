"""
Detect bin night
"""
import logging
import voluptuous as vol
from homeassistant.components.sensor import PLATFORM_SCHEMA
from homeassistant.const import ATTR_ATTRIBUTION, CONF_NAME
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.entity import Entity
from homeassistant.util import Throttle
import requests
import json
from datetime import timedelta, date, datetime
import calendar

__version__ = "0.0.1"

CONF_PROPERTY_CODE = "property_code"

_LOGGER = logging.getLogger(__name__)
PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {vol.Optional(CONF_NAME): cv.string, vol.Required(
        CONF_PROPERTY_CODE): cv.string}
)

SCAN_INTERVAL = timedelta(minutes=60)
URL = "https://maribyrnong.waste-info.com.au/api/v1/properties/%s.json?start=%s&end=%s"


def today():
    return date.today()


def setup_platform(hass, config, add_entities, discovery_info=None):
    """Set up the sensor platform"""
    property_code = config.get(CONF_PROPERTY_CODE)
    if property_code:
        instance = MaribyrnongBinsSensor(property_code)
        instance.update()
        add_entities([instance])


class MaribyrnongBinsSensor(Entity):
    """The class for this sensor"""

    def __init__(self, property_code):
        self._property_code = property_code
        self._state = None
        self._attribute = None

    def parse_response(self, results):
        if len(results) == 0:
            return

        collection_day = int(results[0]["property"]["collection_day"]) - 1
        if collection_day == -1:
            collection_day = 6
        bins_out = collection_day - 1
        if bins_out == -1:
            bins_out = 6

        self._bins = []
        for result in results:
            if result["event_type"] == "waste" or (datetime.strptime(result["start"], "%Y-%m-%d").date() >= today() and datetime.strptime(result["start"], "%Y-%m-%d").date() < today() + timedelta(days=7)):
                self._bins.append(result["event_type"])

        bins_with_out_waste = map(
            lambda bin: bin.capitalize(), filter(lambda bin: bin != "waste", self._bins)
        )

        day = calendar.day_name[collection_day]
        collected_today = collection_day == today().weekday()
        bins_out = bins_out == today().weekday()
        decription = (
            ("Tonight" if bins_out else (
                "Today" if collected_today else day))
            + ": "
            + ", ".join(bins_with_out_waste)
        )
        self._state = decription

        self._attribute = {
            "description": decription,
            "today": collected_today,
            "bins_out": bins_out,
            "day": day,
            "bins": self._bins,
        }

    @Throttle(SCAN_INTERVAL)
    def update(self):
        response = requests.get(
            URL
            % (
                self._property_code,
                date.today().strftime("%Y-%m-%d"),
                (date.today() + timedelta(days=7)).strftime("%Y-%m-%d"),
            )
        )
        results = json.loads(response.text)
        self.parse_response(results)

    @property
    def name(self):
        """Return the name of the sensor"""
        return "Bin day"

    @property
    def state(self):
        """Return the state of the sensor"""
        return self._state

    @property
    def icon(self):
        """Return the icon of the sensor"""
        return "mdi:delete"

    @property
    def device_state_attributes(self):
        """Return the attribute(s) of the sensor"""
        return self._attribute
