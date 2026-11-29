from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.errors import DomainError
from domain import manifest, orders, punch_layout

from helpers import LINEAR_ANCHORS, ROLL, cue, knots_for, tear

KNOTS = knots_for(LINEAR_ANCHORS)
ROLL_ROW = {**ROLL, "id": 5, "survey_revision": 3, "state": "open"}
ORDER_ROW = {
    "id": 42,
    "calibration_id": 8,
    "reference": "CUE-17-F2",
    "state": "draft",
    "operator_id": 3,
    "signed_by": None,
    "signed_at": None,
    "roll_id": 5,
    "revision": 3,
}


def position(beat, track, center, status="punch", mask_id=None, reason=None, low=None, high=None):
    return {
        "beat_ms": beat,
        "track": track,
        "center_mm": center,
        "mask_id": mask_id,
        "status": status,
        "defer_reason": reason,
        "low_mm": center if low is None else low,
        "high_mm": center if high is None else high,
    }


@pytest.fixture
def stores(monkeypatch):
    """Replace every store orders.signoff touches with in-memory fakes."""
    box = {
        "row": dict(ORDER_ROW),
        "positions": [],
        "roll": dict(ROLL_ROW),
        "calibration": None,
        "knots": KNOTS,
        "tears": [],
        "signed": [],
        "replanned": [],
        "retargeted": [],
    }
    monkeypatch.setattr(orders.order_store, "get", lambda conn, oid: box["row"])
    monkeypatch.setattr(orders.order_store, "positions", lambda conn, oid: box["positions"])
    monkeypatch.setattr(orders.roll_archive, "get", lambda conn, rid, lock=False: box["roll"])
    monkeypatch.setattr(orders.warp_store, "by_revision", lambda conn, rid, rev: box["calibration"])
    monkeypatch.setattr(orders.warp_store, "knots", lambda conn, cid: box["knots"])
    monkeypatch.setattr(orders.tear_masks, "for_roll", lambda conn, rid: box["tears"])

    def fake_sign(conn, order_id, admin_id):
        box["signed"].append((order_id, admin_id))
        box["row"]["state"] = "signed"

    def fake_replan(conn, order_id, calibration_id, layout):
        box["replanned"].append(layout)
        box["row"]["calibration_id"] = calibration_id
        box["row"]["revision"] = box["roll"]["survey_revision"]
        box["positions"] = [dict(entry) for entry in layout]

    def fake_retarget(conn, order_id, calibration_id):
        box["retargeted"].append(calibration_id)
        box["row"]["calibration_id"] = calibration_id
        box["row"]["revision"] = box["roll"]["survey_revision"]

    monkeypatch.setattr(orders.order_store, "sign", fake_sign)
    monkeypatch.setattr(orders.order_store, "replan", fake_replan)
    monkeypatch.setattr(orders.order_store, "retarget", fake_retarget)
    return box


def test_signed_order_retry_does_not_repeat_handover(stores):
    stores["row"]["state"] = "signed"
    stores["roll"]["state"] = "released"
    stores["roll"]["survey_revision"] = 9  # even a later survey must not matter
    conn = Mock()
    body, status = orders.signoff(conn, 42, 7, 0)
    assert status == 200
    assert body["state"] == "signed"
    assert stores["signed"] == []
    conn.execute.assert_not_called()


def test_sign_happy_path_hands_over_once(stores):
    stores["positions"] = [
        position(2600, 1, 260.0),
        position(2610, 2, 261.0, status="masked", mask_id=4),
        position(2630, 3, 263.0, status="deferred", reason="tear_risk"),
    ]
    conn = Mock()
    body, status = orders.signoff(conn, 42, 7, 1)
    assert status == 200
    assert body["state"] == "signed"
    assert stores["signed"] == [(42, 7)]
    assert any("state='released'" in call.args[0] for call in conn.execute.call_args_list)


def test_sign_requires_exact_masked_acknowledgement(stores):
    stores["positions"] = [position(2600, 1, 260.0, status="masked", mask_id=4)]
    with pytest.raises(DomainError) as excinfo:
        orders.signoff(Mock(), 42, 7, 0)
    assert excinfo.value.status == 409
    assert stores["signed"] == []


def test_sign_rejects_order_without_punchable_holes(stores):
    stores["positions"] = [position(2600, 1, 260.0, status="deferred", reason="edge_risk")]
    with pytest.raises(DomainError) as excinfo:
        orders.signoff(Mock(), 42, 7, 0)
    assert excinfo.value.status == 409
    assert stores["signed"] == []


def test_survey_correction_without_usable_calibration_blocks_sign(stores):
    stores["row"]["revision"] = 2
    stores["calibration"] = None
    with pytest.raises(DomainError) as excinfo:
        orders.signoff(Mock(), 42, 7, 0)
    assert excinfo.value.status == 409
    stores["calibration"] = {"id": 99, "state": "queued"}
    with pytest.raises(DomainError) as excinfo:
        orders.signoff(Mock(), 42, 7, 0)
    assert excinfo.value.status == 409
    assert stores["signed"] == []


def test_survey_correction_with_unchanged_plan_signs_through(stores):
    stores["row"]["revision"] = 2
    stores["calibration"] = {"id": 99, "state": "usable"}
    stores["positions"] = punch_layout.place(ROLL_ROW, KNOTS, [], [cue(2600, 1), cue(2630, 2)])
    body, status = orders.signoff(Mock(), 42, 7, 0)
    assert status == 200
    assert stores["retargeted"] == [99]
    assert stores["replanned"] == []
    assert stores["signed"] == [(42, 7)]
    assert body["revision"] == 3


def test_survey_correction_with_changed_plan_needs_reconfirmation(stores):
    stores["row"]["revision"] = 2
    stores["calibration"] = {"id": 99, "state": "usable"}
    stores["tears"] = [tear(4, 259.0, 261.0, 1, 1)]
    stores["positions"] = punch_layout.place(ROLL_ROW, KNOTS, [], [cue(2600, 1), cue(2630, 2)])
    conn = Mock()
    body, status = orders.signoff(conn, 42, 7, 0)
    assert status == 409
    assert stores["signed"] == []
    assert stores["retargeted"] == []
    assert len(stores["replanned"]) == 1
    [new_layout] = stores["replanned"]
    assert new_layout[0]["status"] == punch_layout.MASKED
    assert new_layout[0]["mask_id"] == 4
    assert body["order"]["masked_count"] == 1
    assert body["order"]["revision"] == 3
    # The persisted re-plan lets a fresh sign request succeed afterwards.
    body, status = orders.signoff(conn, 42, 7, 1)
    assert status == 200
    assert stores["signed"] == [(42, 7)]


def test_same_plan_comparison():
    layout = [position(2600, 1, 260.0, low=258.0, high=261.5)]
    assert orders._same_plan(layout, [dict(layout[0])])
    changed_center = [position(2600, 1, 260.5, low=258.0, high=261.5)]
    changed_reason = [position(2600, 1, 260.0, status="deferred", reason="tear_risk", low=258.0, high=261.5)]
    changed_range = [position(2600, 1, 260.0, low=257.0, high=261.5)]
    assert not orders._same_plan(layout, changed_center)
    assert not orders._same_plan(layout, changed_reason)
    assert not orders._same_plan(layout, changed_range)
    assert not orders._same_plan(layout, [])
    assert not orders._same_plan([], layout)


def test_draft_builds_layout_and_counts(monkeypatch):
    warp = {"id": 8, "roll_id": 5, "state": "usable", "revision": 3}
    monkeypatch.setattr(orders.warp_store, "get", lambda conn, cid: warp)
    monkeypatch.setattr(orders.warp_store, "knots", lambda conn, cid: KNOTS)
    monkeypatch.setattr(orders.roll_archive, "lock_open", lambda conn, rid: ROLL_ROW)
    monkeypatch.setattr(orders.tear_masks, "for_roll", lambda conn, rid: [])
    box = {}
    monkeypatch.setattr(
        orders.order_store, "insert",
        lambda conn, request, operator_id, layout: box.setdefault("layout", layout) or 42,
    )
    monkeypatch.setattr(orders.order_store, "get", lambda conn, oid: dict(ORDER_ROW))
    monkeypatch.setattr(orders.order_store, "positions", lambda conn, oid: box["layout"])
    request = SimpleNamespace(calibration_id=8, reference="CUE-17-F2", cues=[cue(2600, 1)])
    result = orders.draft(Mock(), request, 3)
    assert result["punch_count"] == 1
    assert result["masked_count"] == 0
    assert result["deferred_count"] == 0
    assert box["layout"][0]["center_mm"] == 260.0


def test_draft_requires_usable_current_calibration(monkeypatch):
    monkeypatch.setattr(
        orders.warp_store, "get",
        lambda conn, cid: {"id": 8, "roll_id": 5, "state": "needs_survey", "revision": 3},
    )
    monkeypatch.setattr(orders.roll_archive, "lock_open", lambda conn, rid: ROLL_ROW)
    request = SimpleNamespace(calibration_id=8, reference="CUE-17-F2", cues=[cue(2600, 1)])
    with pytest.raises(DomainError) as excinfo:
        orders.draft(Mock(), request, 3)
    assert excinfo.value.status == 409


def test_manifest_exports_only_confirmed_safe_rows(monkeypatch):
    detail = {
        "state": "signed",
        "reference": "CUE-17-F2",
        "roll_id": 5,
        "positions": [
            position(2600, 1, 260.0),
            position(2610, 2, 261.0, status="masked", mask_id=4),
            position(2630, 3, 263.0, status="deferred", reason="tear_risk"),
        ],
    }
    monkeypatch.setattr(manifest.orders, "detail", lambda conn, oid: detail)
    monkeypatch.setattr(manifest.roll_archive, "get", lambda conn, rid: {"accession": "OR-1912-17", "hole_mm": 2.0})
    content = manifest.export(Mock(), 42)
    assert content.splitlines() == [
        "roll,order,beat_ms,track,center_mm,hole_mm",
        "OR-1912-17,CUE-17-F2,2600,1,260.000,2.000",
    ]


def test_manifest_requires_signed_order(monkeypatch):
    monkeypatch.setattr(manifest.orders, "detail", lambda conn, oid: {"state": "draft", "roll_id": 5, "positions": []})
    with pytest.raises(DomainError) as excinfo:
        manifest.export(Mock(), 42)
    assert excinfo.value.status == 409
