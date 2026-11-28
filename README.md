# Maribyrnong Bins

A [Home Assistant](https://www.home-assistant.io/) integration that tells you which bins to put out for
[Maribyrnong City Council](https://www.maribyrnong.vic.gov.au/) (Melbourne, Australia) kerbside collections.

It adds a **Bin day** sensor whose state tells you what's next, for example:

| State                | Meaning                                        |
| -------------------- | ---------------------------------------------- |
| `Tonight: Organic`   | Put the bins out tonight, collection is tomorrow |
| `Today: Recycle`     | Collection day                                 |
| `Tuesday: Organic`   | The next collection day, and the alternating bin |

General waste is collected every week so it isn't named in the state; only the alternating bins (organic and
recycling) are. The sensor is `unknown` when the council has no collections scheduled for the next 7 days.

### Attributes

| Attribute     | Example                | Description                                              |
| ------------- | ---------------------- | -------------------------------------------------------- |
| `description` | `Tonight: Organic`     | Same as the state                                        |
| `today`       | `false`                | `true` if collection happens today                       |
| `bins_out`    | `true`                 | `true` if bins need to go out tonight                    |
| `day`         | `Tuesday`              | Collection day of the week                               |
| `bins`        | `["waste", "organic"]` | Every bin collected in the next 7 days, including waste  |

## Installation

### Home Assistant Marketplace / HACS

Search for **Maribyrnong Bins** under **Settings > Marketplace** (or in HACS on Home Assistant 2026.10 and older).
Until it appears in the catalog, add `madpilot/hass-maribyrnong-bins` as a custom repository of type *Integration*.

### Manual

Copy `custom_components/maribyrnong_bins` into the `custom_components` folder of your Home Assistant configuration
and restart.

## Setup

1. Go to **Settings > Devices & services > Add integration** and choose **Maribyrnong Bins**.
2. Type part of your address, e.g. `12 Example St`, and submit.
3. Pick your address from the list of matches.

The council's waste-info service returns at most 50 matches, so if yours isn't listed, start again and search with a
more specific address. Each address can only be added once.

## Upgrading from the YAML sensor

Earlier versions were configured in `configuration.yaml`:

```yaml
sensor:
  - platform: maribyrnong_bins
    property_code: "1234567"
```

YAML configuration is no longer supported. Remove it, and add the integration through the UI as above (you
no longer need to know your property code, just search for your address). The
sensor's entity ID will change to be based on the address (e.g. `sensor.123_demo_street_bin_day`),
so update any automations or dashboards that referenced `sensor.bin_day`.

## Development

Requires Python 3.14.

```sh
uv venv --python 3.14 && uv pip install pytest-homeassistant-custom-component
.venv/bin/pytest
```

The integration lives in `custom_components/maribyrnong_bins`:

- `api.py` talks to the council API and parses its response into a `Schedule`.
- `schedule.py` works out the next bin day from a `Schedule`. It has no Home Assistant dependency.
- `coordinator.py`, `config_flow.py` and `sensor.py` are the Home Assistant glue.

## License

[MIT](LICENSE)
