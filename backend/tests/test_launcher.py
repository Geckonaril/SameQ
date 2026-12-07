import launcher


def test_selftest_starts_server_and_serves_api(tmp_path, monkeypatch):
    monkeypatch.setenv("SAMEQ_LOG_DIR", str(tmp_path / "SameQ"))
    port = launcher._free_port()
    # Arayüz derlenmemiş olabilir; yalnızca API'yi doğrula
    monkeypatch.setattr(launcher, "_selftest", lambda p: 0 if launcher._is_sameq(p) else 1)
    assert launcher.main(["--selftest", "--port", str(port)]) == 0
    assert (tmp_path / "SameQ" / "sameq.log").exists()


def test_port_helpers():
    port = launcher._free_port()
    assert launcher._port_free(port)
    assert not launcher._is_sameq(port)
