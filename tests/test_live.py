import re

from app.live import LiveStore, group_answers, normalize
from tests.test_app import STUDENT, TEACHER, app, client, csrf, login, start_session  # noqa: F401


def test_normalize_ignores_case_spacing_and_punctuation():
    assert normalize("  Ohm's  Law! ") == normalize("ohms law") == "ohmslaw"
    assert normalize("กฎของโอห์ม") == normalize("กฎ ของ โอห์ม")
    assert normalize("ＡＢＣ") == "abc"  # full-width


def test_group_answers():
    texts = ["Ohm's law", "ohms law", "Ohm law", "OHMS LAW", "resistor", "resistors", "5V", "9V", "กฎของโอห์ม",
             "กฎ ของโอห์ม", "C++", "c"]
    groups = {g["text"]: g["count"] for g in group_answers(texts)}
    assert sum(groups.values()) == len(texts)
    ohm = [g for g in group_answers(texts) if "law" in g["text"].lower()]
    assert len(ohm) == 1 and ohm[0]["count"] == 4
    assert any(c == 2 and t.startswith("resistor") for t, c in groups.items())
    assert groups["5V"] == 1 and groups["9V"] == 1          # different numbers stay apart
    assert sum(c for t, c in groups.items() if "โอห์ม" in t) == 2
    assert groups["C++"] == 1 and groups["c"] == 1          # short answers are never fuzzy-merged
    assert group_answers([]) == []


def test_opposites_and_typos():
    def merged(a, b):
        return len(group_answers([a, b])) == 1
    for a, b in [("stable", "unstable"), ("correct", "incorrect"), ("symmetric", "asymmetric"),
                 ("possible", "impossible"), ("เป็นไปได้", "เป็นไปไม่ได้"), ("increase", "decrease"), ("5V", "9V")]:
        assert not merged(a, b), (a, b)
    for a, b in [("resistor", "resistors"), ("Thevenin", "Thevenim"), ("capacitor", "capasitor"),
                 ("superposition", "superpositon"), ("Kirchhoff", "Kirchoff")]:
        assert merged(a, b), (a, b)


def _refused(fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        return str(exc)
    raise AssertionError(f"accepted: {args}")


def test_store_vote_and_limits():
    store = LiveStore()
    r = store.start(1, "vote", "Pick one", ["A", "B", " ", "C"])
    assert [o["label"] for o in r["options"]] == ["A", "B", "C"]
    assert r["seconds"] == 0 and r["ends_at"] is None and r["open"] and not r["time_up"]
    store.vote(1, r["id"], "a@x", 0)
    assert _refused(store.vote, 1, r["id"], "a@x", 2) == "You have already answered."  # a vote is final
    r = store.vote(1, r["id"], "b@x", 2)
    assert [o["count"] for o in r["options"]] == [1, 0, 1] and r["people"] == 2
    assert store.for_student(1, "a@x")["activity"]["mine"] == 0
    store.update(1, open=False)
    assert _refused(store.vote, 1, r["id"], "c@x", 0) == "Answers are closed."
    store.update(1, open=True)  # reopening doesn't let anyone answer twice
    assert _refused(store.vote, 1, r["id"], "a@x", 1) == "You have already answered."
    store.vote(1, r["id"], "c@x", 1)

    t = store.start(1, "text", "One word", [])
    store.answer(1, t["id"], "a@x", "word")
    assert _refused(store.answer, 1, t["id"], "a@x", "another") == "You have already answered."
    store.answer(1, t["id"], "b@x", "Word!")
    assert store.for_student(1, "a@x")["activity"]["mine"] == "word"
    assert store.for_student(1, "z@x")["activity"]["mine"] is None
    assert store.results(1)["groups"] == [{"text": "word", "count": 2}]
    store.end_session(1)
    assert store.for_student(1, "a@x") == {"ended": True}


def test_store_time_limit(monkeypatch):
    import app.live as live
    clock = [1000.0]
    monkeypatch.setattr(live.time, "time", lambda: clock[0])
    store = LiveStore()
    for bad in (1, 4, 601):
        assert _refused(store.start, 1, "vote", "", ["A", "B"], "bar", bad) == "A time limit is 5 seconds to 10 minutes."
    r = store.start(1, "vote", "", ["A", "B"], "bar", 30)
    assert r["seconds"] == 30 and r["ends_at"] == 1030.0 and r["now"] == 1000.0 and r["open"]
    clock[0] = 1029.0
    store.vote(1, r["id"], "a@x", 0)
    clock[0] = 1030.0                       # time is up: closed without anyone pressing a button
    view = store.for_student(1, "b@x")["activity"]
    assert not view["open"] and view["time_up"]
    assert store.results(1)["time_up"] and not store.results(1)["open"]
    assert _refused(store.vote, 1, r["id"], "b@x", 1) == "Time's up."
    # Reopening by hand drops the time limit; students who answered stay answered.
    r = store.update(1, open=True)
    assert r["open"] and r["ends_at"] is None and not r["time_up"]
    clock[0] = 5000.0
    store.vote(1, r["id"], "b@x", 1)
    assert _refused(store.vote, 1, r["id"], "a@x", 1) == "You have already answered."
    # Stopping early also drops it, so the question shows as stopped, not timed out.
    t = store.start(1, "text", "", [], "bar", 10)
    r = store.update(1, open=False)
    assert not r["open"] and not r["time_up"] and r["ends_at"] is None
    # A chart switch doesn't touch the timer.
    v = store.start(1, "vote", "", ["A", "B"], "bar", 60)
    assert store.update(1, chart="pie")["ends_at"] == v["ends_at"]
    assert t["seconds"] == 10


def test_live_flow(app):  # noqa: F811
    with client(app) as t:
        login(app, t, TEACHER, "Dr Teacher")
        sid, _ = start_session(app, t)
        h = {"X-CSRF-Token": csrf(t, "/attendance/")}
        report = t.get(f"/attendance/sessions/{sid}/report").text
        assert 'id="btn-ask"' in report and 'id="composer"' in report
        info = t.get(f"/attendance/sessions/{sid}/live").json()
        assert info["activity"] is None and "<svg" in info["join_qr"]
        join = re.sub(r"^http://testserver", "", info["join_url"])

        r = t.post(f"/attendance/sessions/{sid}/live", headers=h,
                   data={"kind": "vote", "question": "Best?", "option": ["Red", "Blue"], "chart": "pie"})
        act = r.json()["activity"]
        assert act["chart"] == "pie" and act["total"] == 0

        with client(app) as s:
            assert "Sign in" in s.get(join).text
            login(app, s, STUDENT)
            assert "live.js" in s.get(join).text
            assert s.get(join[:-2] + "zz/poll").status_code == 404
            view = s.get(join + "/poll").json()["activity"]
            assert view["options"] == ["Red", "Blue"] and view["mine"] is None
            sh = {"X-CSRF-Token": re.search(r'data-csrf="([^"]+)"', s.get(join).text).group(1)}
            assert s.post(join + "/vote", headers=sh, data={"activity": act["id"], "option": 1}).json()["activity"]["mine"] == 1
            again = s.post(join + "/vote", headers=sh, data={"activity": act["id"], "option": 0})
            assert again.status_code == 400 and "already answered" in again.text
            res = t.get(f"/attendance/sessions/{sid}/live").json()["activity"]
            assert [o["count"] for o in res["options"]] == [0, 1]
            assert STUDENT not in str(res)  # the screen is anonymous

            # Short answers, grouped; the question text is optional.
            r = t.post(f"/attendance/sessions/{sid}/live", headers=h, data={"kind": "text", "question": ""})
            assert r.status_code == 200 and r.json()["activity"]["question"] == ""
            act = r.json()["activity"]
            mine = s.post(join + "/answer", headers=sh, data={"activity": act["id"], "text": "Voltage"}).json()
            assert mine["activity"]["mine"] == "Voltage"
            assert s.post(join + "/answer", headers=sh, data={"activity": act["id"], "text": "voltage!"}).status_code == 400
            res = t.get(f"/attendance/sessions/{sid}/live").json()["activity"]
            assert res["groups"] == [{"text": "Voltage", "count": 1}] and res["people"] == 1

            # A time limit: given in seconds, refused when out of range or not a number.
            for bad in ("3", "601", "abc", "-5"):
                r = t.post(f"/attendance/sessions/{sid}/live", headers=h, data={"kind": "text", "seconds": bad})
                assert r.status_code == 400, bad
            act = t.post(f"/attendance/sessions/{sid}/live", headers=h,
                         data={"kind": "vote", "option": ["A", "B"], "seconds": "20"}).json()["activity"]
            assert act["seconds"] == 20 and round(act["ends_at"] - act["now"]) == 20
            view = s.get(join + "/poll").json()["activity"]
            assert view["open"] and round(view["ends_at"] - view["now"]) <= 20
            reopened = t.post(f"/attendance/sessions/{sid}/live/open", headers=h).json()["activity"]
            assert reopened["ends_at"] is None and reopened["open"]

            # Students can't drive the teacher controls.
            assert s.post(f"/attendance/sessions/{sid}/live/stop", headers=sh).status_code == 403

            t.post(f"/attendance/sessions/{sid}/close", data={"csrf": h["X-CSRF-Token"]})
            assert s.get(join + "/poll").json() == {"ended": True}


def test_break_store():
    import time as _time

    from app.breaks import BreakStore
    store = BreakStore()
    assert store.get(1) is None
    for bad in (0, 121):
        try:
            store.start(1, bad)
            raise AssertionError(f"{bad} minutes accepted")
        except ValueError:
            pass
    b = store.start(1, 10)
    assert round(b["ends_at"] - b["started_at"]) == 600
    assert round(store.adjust(1, 1)["ends_at"] - b["started_at"]) == 660
    for _ in range(15):
        b = store.adjust(1, -1)
    assert b["ends_at"] >= b["started_at"] and b["ends_at"] <= _time.time()  # never before now
    assert round(store.adjust(1, 1)["ends_at"] - _time.time()) == 60       # extra time counts from now
    store.end(1)
    assert store.get(1) is None and store.adjust(1, 1) is None


def test_break_flow(app):  # noqa: F811
    with client(app) as t:
        login(app, t, TEACHER, "Dr Teacher")
        sid, _ = start_session(app, t)
        h = {"X-CSRF-Token": csrf(t, "/attendance/")}
        report = t.get(f"/attendance/sessions/{sid}/report").text
        assert 'id="btn-break"' in report and 'id="break-overlay"' in report
        assert "break" not in t.get(f"/attendance/sessions/{sid}").text  # not on the class screen
        assert t.get(f"/attendance/sessions/{sid}/break").json() == {"break": None}
        assert t.post(f"/attendance/sessions/{sid}/break", headers=h, data={"minutes": 0}).status_code == 400
        b = t.post(f"/attendance/sessions/{sid}/break", headers=h, data={"minutes": 15}).json()["break"]
        assert round(b["ends_at"] - b["started_at"]) == 900
        more = t.post(f"/attendance/sessions/{sid}/break/more", headers=h).json()["break"]
        assert round(more["ends_at"] - b["ends_at"]) == 60
        assert t.post(f"/attendance/sessions/{sid}/break/bogus", headers=h).status_code == 404
        assert t.post(f"/attendance/sessions/{sid}/break/end", headers=h).json() == {"break": None}

        # Students can't start a break, and closing the session ends it.
        with client(app) as s:
            login(app, s, STUDENT)
            join = re.sub(r"^http://testserver", "", t.get(f"/attendance/sessions/{sid}/live").json()["join_url"])
            sh = {"X-CSRF-Token": re.search(r'data-csrf="([^"]+)"', s.get(join).text).group(1)}
            assert s.post(f"/attendance/sessions/{sid}/break", headers=sh, data={"minutes": 5}).status_code == 403
        t.post(f"/attendance/sessions/{sid}/break", headers=h, data={"minutes": 5})
        t.post(f"/attendance/sessions/{sid}/close", data={"csrf": h["X-CSRF-Token"]})
        assert t.get(f"/attendance/sessions/{sid}/break").json() == {"break": None}
