from datetime import datetime, timedelta, timezone

import pytest

from services.incident.bll.sla import compute_sla, get_sla_target

CREATED_AT = datetime(2026, 1, 1, 12, 9, tzinfo=timezone.utc)

def minutes_after_creation(minutes):
    return CREATED_AT + timedelta(minutes=minutes)

def compute_critical_sla(elapsed, responded=None, resolved=None, status="open"):
    return compute_sla(
        created_at=CREATED_AT,
        severity="critical",
        first_response_at=None if responded is None else minutes_after_creation(responded),
        resolved_at=None if resolved is None else minutes_after_creation(resolved),
        status=status,
        now=minutes_after_creation(elapsed),
    )

@pytest.mark.parametrize(
    ("elapsed", "expected_state"),
    [
        (5, "on_track"),
        (11, "on_track"),
        (12, "at_risk"),
        (15, "at_risk"),
        (16, "breached"),
    ],
)

def test_compute_sla_without_response_follows_response_deadline(elapsed, expected_state):
    assert compute_critical_sla(elapsed)["state"] == expected_state


def test_compute_sla_after_response_follows_resolution_deadline():
    sla = compute_critical_sla(elapsed=60, responded=10, status="in_progress")
   
    assert sla["state"] == "on_track"
    assert sla["remaining_seconds"] == 180 * 60

def test_compute_sla_with_late_response_stays_breached():
    sla = compute_critical_sla(elapsed=30, responded=20, status="in_progress")

    assert sla["state"] == "breached"
    assert sla["response_breached"] is True
    assert sla["resolution_breached"] is False

@pytest.mark.parametrize("status", ["resolved", "closed"])
def test_compute_sla_when_resolved_in_time_is_met(status):
    sla = compute_critical_sla(elapsed=1000, responded=10, resolved=100, status=status)

    assert sla["state"] == "met"
    assert sla["remaining_seconds"] == 0

def test_compute_sla_when_resolved_late_is_breached():
    sla = compute_critical_sla(elapsed=1000, responded=10, resolved=241, status="resolved")

    assert sla["state"] == "breached"
    assert sla["resolution_breached"] is True

def test_compute_sla_past_deadline_has_negative_remaining_time():
    assert compute_critical_sla(elapsed=16)["remaining_seconds"] == -60

def test_get_sla_target_ignores_letter_case():
    assert get_sla_target("CRITICAL") == get_sla_target("critical")

@pytest.mark.parametrize("severity", ["urgent", "", None])
def test_get_sla_target_with_unknown_severity_falls_back_to_low(severity):
    assert get_sla_target(severity) == get_sla_target("low")



