ENVIRONMENTAL_FIELDS = (
    "temperature_c",
    "humidity_pct",
    "rainfall_mm",
)


def assess_latest_measurements(record):
    observation_count = record["observation_count"]
    if observation_count == 0:
        return {
            "status": "Insufficient Data",
            "recorded_count": None,
            "completeness": None,
        }

    recorded_count = sum(
        record[field] is not None
        for field in ENVIRONMENTAL_FIELDS
    )
    if recorded_count == 0:
        status = "No Environmental Measurements"
    elif recorded_count == len(ENVIRONMENTAL_FIELDS):
        status = "Measurements Available"
    else:
        status = "Partially Recorded"

    return {
        "status": status,
        "recorded_count": recorded_count,
        "completeness": f"{recorded_count}/3",
    }


def summarize_historical_coverage(record):
    return {
        "observation_count": record["observation_count"],
        "measurement_counts": {
            field: record[f"{field}_observation_count"]
            for field in ENVIRONMENTAL_FIELDS
        },
        "observations_with_any_measurement": (
            record["observations_with_any_measurement_count"]
        ),
        "observations_with_all_measurements": (
            record["observations_with_all_measurements_count"]
        ),
    }
