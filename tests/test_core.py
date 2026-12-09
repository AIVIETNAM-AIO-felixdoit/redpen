"""Offline tests for RedPen's local logic (no API calls)."""

from PIL import Image

import redpen_core as rp


def test_check_answer_accepts_equivalent_forms():
    assert rp.check_answer("x = 4", "x = 4")
    assert rp.check_answer("4", "x = 4")
    assert rp.check_answer("8/2", "x = 4")
    assert rp.check_answer("x = 2, x = -3", "x = -3, x = 2")
    assert rp.check_answer("-1/3", "x = -0.333333333333333")


def test_check_answer_rejects_wrong_or_empty():
    assert not rp.check_answer("x = 5", "x = 4")
    assert not rp.check_answer("", "x = 4")
    assert not rp.check_answer("x = 2", "x = 2, x = 3")


def _result(error_line, n=4):
    return {
        "lines": [{"text": f"l{i}", "box_2d": [100 + i * 150, 100, 180 + i * 150, 700], "status": "?"} for i in range(n)],
        "has_error": error_line >= 0,
        "error_line": error_line,
        "error_type": "sign_error",
    }


def test_clean_sets_statuses_around_first_error():
    r = rp._clean(_result(1))
    assert [l["status"] for l in r["lines"]] == ["correct", "error", "after_error", "after_error"]


def test_clean_handles_out_of_range_error_line():
    r = rp._clean(_result(9))
    assert r["has_error"] is False and r["error_line"] == -1
    assert all(l["status"] == "correct" for l in r["lines"])


def test_clean_fixes_swapped_and_out_of_range_boxes():
    r = _result(-1, n=1)
    r["lines"][0]["box_2d"] = [900, 1200, 100, -5]
    r = rp._clean(r)
    assert r["lines"][0]["box_2d"] == [100, 0, 900, 1000]


def test_unknown_error_type_falls_back_to_other():
    r = _result(0)
    r["error_type"] = "made_up"
    assert rp._clean(r)["error_type"] == "other"


def test_render_marks_error_with_circle_and_label():
    html = rp.render_marked_html(Image.new("RGB", (800, 1000), "white"), rp._clean(_result(1)))
    assert html.count("rp-circle") == 1
    assert html.count("rp-tick") == 1
    assert html.count("rp-carry") == 2
    assert "Sign error" in html


def test_tracker_counts_mistakes_and_clean_pages():
    t = rp.update_tracker(None, rp._clean(_result(1)))
    t = rp.update_tracker(t, rp._clean(_result(-1)))
    assert t == {"checked": 2, "clean": 1, "counts": {"sign_error": 1}}
    assert "sign error" in rp.render_tracker_html(t)
