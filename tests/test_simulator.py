from simulator import DRY, LOCK_TICKS, WET, step


def test_dry_soil_starts_pump_and_lock():
    moisture, pump_on, lock = step(DRY, False, 0)
    assert pump_on
    assert lock == LOCK_TICKS
    assert moisture < DRY


def test_lock_blocks_pump():
    moisture, pump_on, lock = step(DRY, False, 10)
    assert not pump_on
    assert lock == 9
    assert moisture > DRY


def test_pump_stops_when_wet():
    _, pump_on, _ = step(WET + 50, True, 100)
    assert not pump_on
