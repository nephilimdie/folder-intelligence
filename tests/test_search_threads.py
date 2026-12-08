from folder_intelligence.results.search_threads import SearchThreadRepository


def test_the_same_search_asked_again_is_listed_once(tmp_path):
    repo = SearchThreadRepository(tmp_path / "threads.enc")
    searches = (("a", ["le fatture del 2019"]), ("b", ["le fatture del 2019", "la più cara"]),
                ("c", ["Le fatture del 2019"]), ("d", ["il mio cv"]))
    for thread, questions in searches:
        for q in questions:
            repo.record(thread, q, total=3)
    threads = repo._load()
    for t in threads:   # one second apart, in the order they were asked
        t["updated"] = f"2026-12-08T10:00:0{'abcd'.index(t['id'])}"
    repo._save(threads)
    assert [t["id"] for t in repo.list()] == ["d", "c", "b"]   # "a" is "c" asked earlier
    assert len(repo._load()) == 4                               # nothing is deleted
