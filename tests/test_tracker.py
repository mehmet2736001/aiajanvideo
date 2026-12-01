from core.production_tracker import ProductionTracker, tracker


def test_singleton_and_lifecycle():
    assert ProductionTracker() is tracker
    tracker.reset()
    assert tracker.get_status()["status"] == "IDLE" and not tracker.busy

    tracker.start("Deneme", "dervis", 3)
    assert tracker.busy
    tracker.update_step(2, "Ses", "detay", 30, 40)
    s = tracker.get_status()
    assert s["status"] == "VOICE_SYNTHESIS" and s["progress_percent"] == 30
    # sorgu sayısı kalan süreyi değiştirmemeli
    a = tracker.get_status()["estimated_remaining_seconds"]
    b = tracker.get_status()["estimated_remaining_seconds"]
    assert abs(a - b) <= 1

    tracker.fail("patladı")
    assert tracker.get_status()["status"] == "ERROR" and not tracker.busy
    assert "patladı" in tracker.get_director_summary()

    tracker.start("Yeni", "dervis", 1)
    tracker.complete({"ok": True})
    assert tracker.get_status()["progress_percent"] == 100
    tracker.reset()


def test_k73_tracker_thread_safety_clamping_and_snapshot_isolation():
    import threading

    tracker.reset()
    tracker.start("Siyer K-73", "10kalp", 15)
    assert tracker.busy is True

    tracker.update_step(99, "Aşırı Adım", "sınır", 150, -10)
    st = tracker.get_status()
    assert st["step"] == 5 and st["progress_percent"] == 100 and st["estimated_remaining_seconds"] == 0

    tracker.complete({"slug": "k73", "score": 98})
    snap = tracker.get_status()
    snap["recent_logs"].append({"step": 0, "message": "mutated"})
    snap["result_package"]["score"] = -1
    assert tracker.get_status()["result_package"]["score"] == 98
    assert all(item.get("message") != "mutated" for item in tracker.get_status()["recent_logs"])

    errors = []

    def _worker(tid: int):
        try:
            for j in range(15):
                tracker.update_step((j % 4) + 1, f"W{tid}", f"detay-{j}", (j * 7) % 105, 10)
                tracker.log(f"thread-{tid}-{j}")
                _ = tracker.busy
                s = tracker.get_status()
                assert 0 <= s["progress_percent"] <= 100
                assert 1 <= s["step"] <= 5
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=_worker, args=(k,)) for k in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5.0)
    assert not errors
    tracker.reset()
    assert tracker.busy is False and tracker.get_status()["status"] == "IDLE"
