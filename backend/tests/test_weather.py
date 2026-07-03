from app.services.weather import (
    DailyForecast,
    CurrentWeather,
    should_prefer_sheltered_transport,
    filter_forecast_by_dates,
    forecast_for_itinerary_day,
    is_rainy_condition,
    trip_day_count,
)


def test_trip_day_count_with_dates() -> None:
    assert trip_day_count("2026-07-01", "2026-07-03") == 3
    assert trip_day_count(None, None) == 3


def test_filter_forecast_by_dates() -> None:
    forecast = [
        DailyForecast(
            fx_date="2026-07-01",
            text_day="Sunny",
            text_night="Clear",
            icon_day="100",
            temp_max=30,
            temp_min=22,
            precip=0,
            humidity=50,
            wind_dir_day="N",
            wind_scale_day="1-2",
        ),
        DailyForecast(
            fx_date="2026-07-02",
            text_day="Rain",
            text_night="Rain",
            icon_day="305",
            temp_max=28,
            temp_min=24,
            precip=5,
            humidity=80,
            wind_dir_day="E",
            wind_scale_day="2",
        ),
        DailyForecast(
            fx_date="2026-07-03",
            text_day="Cloudy",
            text_night="Cloudy",
            icon_day="101",
            temp_max=27,
            temp_min=23,
            precip=0,
            humidity=60,
            wind_dir_day="S",
            wind_scale_day="1",
        ),
    ]

    filtered = filter_forecast_by_dates(forecast, "2026-07-01", "2026-07-02")
    assert [day.fx_date for day in filtered] == ["2026-07-01", "2026-07-02"]


def test_forecast_for_itinerary_day() -> None:
    forecast = [
        DailyForecast(
            fx_date="2026-07-01",
            text_day="Sunny",
            text_night="Clear",
            icon_day="100",
            temp_max=30,
            temp_min=22,
            precip=0,
            humidity=50,
            wind_dir_day="N",
            wind_scale_day="1-2",
        ),
        DailyForecast(
            fx_date="2026-07-02",
            text_day="Rain",
            text_night="Rain",
            icon_day="305",
            temp_max=28,
            temp_min=24,
            precip=5,
            humidity=80,
            wind_dir_day="E",
            wind_scale_day="2",
        ),
    ]

    day_two = forecast_for_itinerary_day(2, forecast, "2026-07-01")
    assert day_two is not None
    assert day_two.fx_date == "2026-07-02"
    assert day_two.text_day == "Rain"


def test_is_rainy_condition() -> None:
    assert is_rainy_condition("Light Rain")
    assert is_rainy_condition("小雨")
    assert not is_rainy_condition("Sunny")


def test_should_prefer_sheltered_transport_for_rain() -> None:
    rainy_day = DailyForecast(
        fx_date="2026-07-02",
        text_day="Heavy Rain",
        text_night="Rain",
        icon_day="305",
        temp_max=26,
        temp_min=22,
        precip=20,
        humidity=90,
        wind_dir_day="E",
        wind_scale_day="3",
    )
    assert should_prefer_sheltered_transport(rainy_day) is True


def test_should_prefer_sheltered_transport_for_extreme_heat() -> None:
    hot_day = DailyForecast(
        fx_date="2026-07-02",
        text_day="Sunny",
        text_night="Clear",
        icon_day="100",
        temp_max=35,
        temp_min=28,
        precip=0,
        humidity=40,
        wind_dir_day="N",
        wind_scale_day="1",
    )
    assert should_prefer_sheltered_transport(hot_day) is True


def test_should_prefer_sheltered_transport_from_current_weather() -> None:
    current = CurrentWeather(
        location="101010100",
        temperature=8,
        feels_like=6,
        weather="Cloudy",
        icon="101",
        wind_dir="N",
        wind_scale="2",
        humidity=70,
        precip=0,
        pressure=1010,
        visibility=10,
        obs_time="2026-07-01T08:00+08:00",
    )
    assert should_prefer_sheltered_transport(None, current) is True
