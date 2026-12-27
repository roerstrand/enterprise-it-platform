import pytest

from services.incident.bll.incident_lifecycle import (
    SEVERITIES,
    STATUSES,
    InvalidSeverity,
    InvalidStatusTransition,
    validate_severity,
    validate_transition,
)

@pytest.mark.parametrize(
    ("current_status", "new_status"),
    [
        ("open", "in_progress"),
        ("in_progress", "resolved"),
        ("resolved", "closed"),
    ],
)

def test_validate_transition_to_next_status_returns_new_status(current_status, new_status):
    assert validate_transition(current_status, new_status) == new_status

@pytest.mark.parametrize(
    ("current_status", "new_status"),
    [
        ("open", "resolved"),
        ("open", "closed"),
        ("in_progress", "open"),
        ("in_progress", "closed"),
        ("resolved", "open"),
        ("resolved", "in_progress"),
        ("closed", "open"),
        ("closed", "in_progress"),
        ("closed", "resolved"),
    ],
)

def test_validate_transition_skipping_or_going_back_is_rejected(current_status, new_status):
    with pytest.raises(InvalidStatusTransition):
        validate_transition(current_status, new_status)

@pytest.mark.parametrize("status", STATUSES)
def test_validate_transition_to_same_status_is_allowed(status):
    assert validate_transition(status, status) == status

@pytest.mark.parametrize("new_status", ["IN_PROGRESS", "In_Progress"])
def test_validate_transition_ignores_letter_case(new_status):
    assert validate_transition("open", new_status) == "in_progress"

@pytest.mark.parametrize("new_status", ["cancelled", "", None])
def test_validate_transition_to_unknown_status_is_rejected(new_status):
    with pytest.raises(InvalidStatusTransition):
        validate_transition("open", new_status)

def test_rejected_transition_exposes_both_statuses():
    with pytest.raises(InvalidStatusTransition) as exc_info:
        validate_transition("open", "closed")

    assert exc_info.value.current_status == "open"
    assert exc_info.value.new_status == "closed"

@pytest.mark.parametrize("severity", SEVERITIES)
def test_validate_severity_with_known_severity_returns_it(severity):
    assert validate_severity(severity) == severity

def test_validate_severity_ignores_letter_case():
    assert validate_severity("HIGH") == "high"

@pytest.mark.parametrize("severity", ["urgent", "", None])
def test_validate_severity_with_unknown_severity_is_rejected(severity):
    with pytest.raises(InvalidSeverity):
        validate_severity(severity)

