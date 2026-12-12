"""Test B1 của riêng tôi: canary sticky theo session (slide §3)."""

from lab.canary import StickyRouter

SESSIONS = [f"ticket-{i:04d}" for i in range(2000)]


def test_ramp_up_never_moves_open_sessions():
    """Tăng 5% -> 25% -> 50%: session đang mở giữ nguyên cohort ở mọi lượt sau.

    Nếu assign bốc thăm lại theo tỉ lệ hiện tại, các session stable có bucket trong [5, 50)
    sẽ bị chuyển sang canary giữa chừng -> test fail.
    """
    r = StickyRouter()
    r.set_percent(5)
    first = {s: r.assign(s) for s in SESSIONS}
    # Có cả session stable sẽ "đáng lẽ" vào canary nếu bốc thăm lại ở 50%.
    assert any(first[s] == "stable" and 5 <= r.bucket(s) < 50 for s in SESSIONS)

    for pct in (25, 50):
        r.set_percent(pct)
        for s in SESSIONS:
            assert r.assign(s) == first[s], f"{s} đổi bundle khi tăng canary lên {pct}%"


def test_new_sessions_follow_current_percent():
    """Session mới sau khi tăng tỉ lệ dùng tỉ lệ mới, và tỉ lệ canary xấp xỉ đúng."""
    r = StickyRouter()
    r.set_percent(25)
    cohorts = [r.assign(s) for s in SESSIONS]
    share = cohorts.count("canary") / len(cohorts)
    assert 0.20 < share < 0.30
    for s, c in zip(SESSIONS, cohorts):
        assert c == ("canary" if r.bucket(s) < 25 else "stable")


def test_abort_drains_canary_and_routes_new_sessions_to_stable():
    r = StickyRouter()
    r.set_percent(50)
    open_sessions = SESSIONS[:200]
    before = {s: r.assign(s) for s in open_sessions}
    r.end_session(open_sessions[0])            # ticket đã đóng không cần drain

    drained = r.abort()
    expected = sorted(s for s in open_sessions[1:] if before[s] == "canary")
    assert drained == expected
    assert r.canary_percent == 0 and r.aborted

    # Session cũ vẫn giữ cohort (drain có kiểm soát, không cắt ngang hội thoại).
    for s in open_sessions[1:]:
        assert r.assign(s) == before[s]
    # Mọi session mới đi stable, kể cả bucket rất nhỏ.
    new = [s for s in SESSIONS[200:] if r.bucket(s) < 50]
    assert new and all(r.assign(s) == "stable" for s in new)


def test_reopened_ticket_is_reassigned_after_end_session():
    """Sau end_session, cùng session_id được gán lại theo trạng thái hiện tại (đã abort -> stable)."""
    r = StickyRouter()
    r.set_percent(100)
    assert r.assign("ticket-x") == "canary"
    r.end_session("ticket-x")
    r.abort()
    assert r.assign("ticket-x") == "stable"
