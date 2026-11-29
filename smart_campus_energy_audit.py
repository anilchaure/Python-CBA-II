import datetime
import statistics
from functools import wraps


# 1. DECORATOR FOR AUDIT LOGGING
def audit_logger(func):
    """Log function execution while preserving metadata and return values."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        print(f"[AUDIT] Running {func.__name__} at {datetime.datetime.now()}")
        return func(*args, **kwargs)

    return wrapper


# 2. OOP & DATA STRUCTURES
class EnergySensor:
    def __init__(self, block_name, threshold_kwh):
        self.block_name = block_name
        self.threshold_kwh = threshold_kwh
        # Instance attribute: each sensor has its own readings.
        self.all_readings = []

    def ingest_data(self, raw_data):
        """
        raw_data is a list of tuples: (hour_int, kwh_float)
        Valid hours are 0 to 23. Negative kwh values are sensor glitches.
        """
        for entry in raw_data:
            hour, kwh = entry

            if hour < 0 or hour > 23:
                continue

            if kwh < 0:
                continue

            self.all_readings.append((hour, kwh))


# 3. GENERATOR FOR MEMORY-EFFICIENT STREAMING
def spike_stream(readings, threshold):
    """Yield readings whose kWh value strictly exceeds the threshold."""
    for hour, kwh in readings:
        if kwh > threshold:
            yield (hour, kwh)


# 4. REPORTING EXTENSION
class CampusAuditReport(EnergySensor):
    def __init__(self, block_name, threshold_kwh, tariff_rate=8.5):
        super().__init__(block_name, threshold_kwh)
        self.tariff_rate = tariff_rate

    @audit_logger
    def generate_summary(self):
        """
        Calculate energy consumption, estimated cost, spike count,
        peak spike consumption, and mean consumption per reading.
        """
        total_kwh = sum(kwh for hour, kwh in self.all_readings)
        total_cost = total_kwh * self.tariff_rate

        # Process the generator one item at a time (no spike list is created).
        spike_count = 0
        peak_kwh = 0.0
        for hour, kwh in spike_stream(self.all_readings, self.threshold_kwh):
            spike_count += 1
            if kwh > peak_kwh:
                peak_kwh = kwh

        # statistics.mean is used as required; handle empty data safely.
        mean_hourly_consumption = (
            statistics.mean(kwh for hour, kwh in self.all_readings)
            if self.all_readings else 0.0
        )

        return {
            "block_name": self.block_name,
            "total_kwh": total_kwh,
            "total_cost": total_cost,
            "spike_count": spike_count,
            "peak_kwh": peak_kwh,
            "mean_hourly_consumption": mean_hourly_consumption,
        }


# --- TEST HARNESS (Do not modify test inputs) ---
if __name__ == "__main__":
    cs_block = CampusAuditReport(
        "Computer Science Block",
        threshold_kwh=50.0,
        tariff_rate=9.0
    )
    admin_block = CampusAuditReport("Admin Block", threshold_kwh=30.0)

    cs_data = [
        (0, 42.5),
        (1, -15.0),
        (2, 55.0),
        (25, 60.0),
        (3, 50.0),
        (4, 72.0),
    ]
    admin_data = [(0, 20.0), (1, 35.0)]

    cs_block.ingest_data(cs_data)
    admin_block.ingest_data(admin_data)

    # Verify isolation between instances.
    assert len(cs_block.all_readings) == 4, (
        f"Expected 4 readings, got {len(cs_block.all_readings)}"
    )
    assert len(admin_block.all_readings) == 2, (
        f"Expected 2 readings, got {len(admin_block.all_readings)}"
    )

    # Verify generator behavior.
    stream = spike_stream(cs_block.all_readings, cs_block.threshold_kwh)
    assert hasattr(stream, "__next__"), "spike_stream must be a generator!"
    assert list(stream) == [(2, 55.0), (4, 72.0)], "Incorrect spike filtering!"

    # Verify decorator metadata preservation and summary output.
    assert cs_block.generate_summary.__name__ == "generate_summary", (
        "Decorator broke function metadata!"
    )

    report = cs_block.generate_summary()
    assert isinstance(report, dict) and report.get("total_kwh") == 219.5, (
        "Summary calculation failed!"
    )
    assert report["total_cost"] == 1975.5
    assert report["spike_count"] == 2
    assert report["peak_kwh"] == 72.0
    assert report["mean_hourly_consumption"] == 54.875

    # Verify empty data is handled safely.
    empty_block = CampusAuditReport("Empty Block", threshold_kwh=10.0)
    empty_report = empty_block.generate_summary()
    assert empty_report["total_kwh"] == 0
    assert empty_report["mean_hourly_consumption"] == 0.0
    assert empty_report["spike_count"] == 0

    print("All assertions passed! Report:", report)
