import pytest
from datetime import date
from maribyrnong_bins.sensor import MaribyrnongBinsSensor


@pytest.fixture
def maribyrnong_bins_sensor():
    maribyrnong_bins_sensor = MaribyrnongBinsSensor("123456")
    return maribyrnong_bins_sensor


def test_parse_empty_response(maribyrnong_bins_sensor):
    maribyrnong_bins_sensor.parse_response([])
    assert maribyrnong_bins_sensor._state is None


def test_parse_bins_collected_tonight(maribyrnong_bins_sensor, mocker):
    mocker.patch('maribyrnong_bins.sensor.today',
                 return_value=date(2020, 8, 11))

    maribyrnong_bins_sensor.parse_response([
        {"property": {"collection_day": 2},
            "event_type": "waste", "start_date": "2020-08-11"},
        {"event_type": "organic", "start": "2020-08-11"},
        {"event_type": "recycle", "start": "2020-08-18"}
    ])
    assert maribyrnong_bins_sensor._state == "Today: Organic"


def test_parse_bins_out_tonight(maribyrnong_bins_sensor, mocker):
    mocker.patch('maribyrnong_bins.sensor.today',
                 return_value=date(2020, 8, 10))

    maribyrnong_bins_sensor.parse_response([
        {"property": {"collection_day": 2},
            "event_type": "waste", "start_date": "2020-08-11"},
        {"event_type": "organic", "start": "2020-08-11"},
        {"event_type": "recycle", "start": "2020-08-18"}
    ])
    assert maribyrnong_bins_sensor._state == "Tonight: Organic"


def test_parse_bins_out_tuesday(maribyrnong_bins_sensor, mocker):
    mocker.patch('maribyrnong_bins.sensor.today',
                 return_value=date(2020, 8, 9))

    maribyrnong_bins_sensor.parse_response([
        {"property": {"collection_day": 2},
            "event_type": "waste", "start_date": "2020-08-11"},
        {"event_type": "organic", "start": "2020-08-11"},
        {"event_type": "recycle", "start": "2020-08-18"}
    ])
    assert maribyrnong_bins_sensor._state == "Tuesday: Organic"


def test_parse_bins_out_sunday(maribyrnong_bins_sensor, mocker):
    mocker.patch('maribyrnong_bins.sensor.today',
                 return_value=date(2020, 8, 11))

    maribyrnong_bins_sensor.parse_response([
        {"property": {"collection_day": 0},
            "event_type": "waste", "start_date": "2020-08-11"},
        {"event_type": "recycle", "start": "2020-08-16"}
    ])
    assert maribyrnong_bins_sensor._state == "Sunday: Recycle"


# def test_parse_bins_out_sunday_on_saturday(maribyrnong_bins_sensor, mocker):
#     mocker.patch('maribyrnong_bins.sensor.today',
#                  return_value=date(2020, 8, 15))

#     maribyrnong_bins_sensor.parse_response([
#         {"property": {"collection_day": 0},
#             "event_type": "waste", "start_date": "2020-08-16"},
#         {"event_type": "recycle", "start": "2020-08-16"}
#     ])
#     assert maribyrnong_bins_sensor._state == "Tomorrow: Recycle"


def test_parse_bins_out_sunday_on_sunday(maribyrnong_bins_sensor, mocker):
    mocker.patch('maribyrnong_bins.sensor.today',
                 return_value=date(2020, 8, 16))

    maribyrnong_bins_sensor.parse_response([
        {"property": {"collection_day": 0},
            "event_type": "waste", "start_date": "2020-08-16"},
        {"event_type": "recycle", "start": "2020-08-16"}
    ])
    assert maribyrnong_bins_sensor._state == "Today: Recycle"


def test_parse_bins_in_the_future(maribyrnong_bins_sensor, mocker):
    mocker.patch('maribyrnong_bins.sensor.today',
                 return_value=date(2020, 8, 13))

    maribyrnong_bins_sensor.parse_response([
        {"property": {"collection_day": 2},
            "event_type": "waste", "start_date": "2020-08-11"},
        {"event_type": "organic", "start": "2020-08-11"},
        {"event_type": "recycle", "start": "2020-08-18"}
    ])
    assert maribyrnong_bins_sensor._state == "Tuesday: Recycle"


def test_parse_organic_bins_out(maribyrnong_bins_sensor, mocker):
    mocker.patch('maribyrnong_bins.sensor.today',
                 return_value=date(2020, 8, 8))

    maribyrnong_bins_sensor.parse_response([
        {"property": {"collection_day": 2},
            "event_type": "waste", "start_date": "2020-08-11"},
        {"event_type": "organic", "start": "2020-08-11"}
    ])
    assert maribyrnong_bins_sensor._state == "Tuesday: Organic"
