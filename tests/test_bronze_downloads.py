"""Bronze HTTP boundaries: fake responses and clocks, real temporary files."""

from functools import partial
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import requests

from src.etl.education.school_zones.school_attendance_zones import _fetch as zones
from src.etl.health import _download as health
from src.etl.immigration import _download as immigration
from src.etl.immigration.gdc import download as gdc
from src.utils import bronze

URL = "https://source.test/data.csv"


def response(status=200, chunks=(b"a,b\n", b"1,2\n")):
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status
    resp.content = b"".join(chunks)
    resp.iter_content.return_value = iter(chunks)
    resp.__enter__.return_value = resp
    if status >= 400:
        resp.raise_for_status.side_effect = requests.HTTPError(f"HTTP {status}")
    return resp


@pytest.fixture
def clock():
    state = SimpleNamespace(now=10.0, sleeps=[])

    def sleep(seconds):
        state.sleeps.append(seconds)
        state.now += seconds

    return SimpleNamespace(monotonic=lambda: state.now, sleep=sleep, state=state)


@pytest.fixture(params=["health", "zones"])
def requester(request, monkeypatch, tmp_path, clock):
    sess = Mock(spec=requests.Session)
    if request.param == "health":
        monkeypatch.setattr(health, "time", clock)
        monkeypatch.setattr(health, "_last_request_at", {})
        call = partial(health.request, sess, "GET")
        backoff = health.BACKOFF_BASE_S
    else:
        monkeypatch.setattr(zones, "time", clock)
        monkeypatch.setattr(zones.reg, "load_fetch_log", lambda: {})
        fetcher = zones.Fetcher(tmp_path)
        fetcher.session = sess
        call = fetcher.request
        backoff = 2
    return SimpleNamespace(call=call, session=sess, backoff=backoff)


@pytest.mark.parametrize("status", [401, 403])
def test_access_denied_is_never_retried(requester, status, clock):
    requester.session.request.return_value = response(status)
    with pytest.raises((requests.HTTPError, zones.FetchError), match=str(status)):
        requester.call(URL)
    assert requester.session.request.call_count == 1
    assert clock.state.sleeps == []


@pytest.mark.parametrize("failure", [429, 503, "timeout"])
def test_transient_failure_retries_without_real_waiting(requester, failure, clock):
    first = requests.Timeout() if failure == "timeout" else response(failure)
    good = response()
    requester.session.request.side_effect = [first, good]
    assert requester.call(URL) is good
    assert requester.session.request.call_count == 2
    assert clock.state.sleeps == [requester.backoff]


def test_pacing_is_per_host(requester, clock):
    requester.session.request.return_value = response()
    requester.call(URL)
    requester.call(URL)
    requester.call("https://other-source.test/data.csv")
    assert clock.state.sleeps == [1.0]


@pytest.mark.parametrize("module", [health, immigration], ids=["health", "immigration"])
@pytest.mark.parametrize("interrupted", [False, True], ids=["complete", "interrupted"])
def test_download_replaces_only_a_complete_file(
    module, interrupted, monkeypatch, tmp_path, clock
):
    monkeypatch.setattr(module, "time", clock)
    monkeypatch.setattr(health, "_last_request_at", {})
    sess = Mock(spec=requests.Session)
    resp = response()
    if interrupted:

        def chunks(**kwargs):
            yield b"partial"
            raise requests.ConnectionError("interrupted")

        resp.iter_content.side_effect = chunks
    sess.get.return_value = sess.request.return_value = resp
    dest = tmp_path / "data.csv"
    dest.write_bytes(b"previous release")
    if interrupted and module is health:
        with pytest.raises(requests.ConnectionError, match="interrupted"):
            module.download(sess, URL, dest, force=True)
    else:
        assert module.download(sess, URL, dest, force=True) is (not interrupted)
    assert dest.read_bytes() == (b"previous release" if interrupted else b"a,b\n1,2\n")
    assert not dest.with_suffix(".csv.part").exists()


def test_legacy_download_and_upload_preserves_source_metadata(monkeypatch, tmp_path):
    monkeypatch.setattr(bronze, "BRONZE_DATA_DIR", tmp_path)
    get = Mock(return_value=response())
    upload = Mock(return_value="s3://fixture/data.csv")
    monkeypatch.setattr(bronze.requests, "get", get)
    monkeypatch.setattr(bronze, "upload", upload)
    url = "https://source.test/School%20Data.csv"
    path, uri = bronze.download_and_upload(url, "education/example", timeout=7)
    assert path == tmp_path / "education/example/school_data.csv"
    assert path.read_bytes() == b"a,b\n1,2\n"
    assert uri == "s3://fixture/data.csv"
    get.assert_called_once_with(url, timeout=7, stream=True)
    metadata = upload.call_args.kwargs["metadata"]
    assert metadata["source_url"] == url
    assert metadata["original_filename"] == "School Data.csv"
    assert upload.call_args.kwargs["bucket"] == "bronze"
    assert bronze.download_and_upload(url, "education/example", skip_existing=True) == (
        None,
        None,
    )
    assert get.call_count == upload.call_count == 1


def test_gdc_provenance_keeps_earlier_live_months(tmp_path):
    """A month fetched live in an earlier run keeps its source row.

    GDC overwrites the live URL monthly, so a later run sees that file neither
    live nor (without a capture) in the Wayback Machine.
    """
    stem = gdc.STEM
    for month in ("2025-03-31", "2026-08-31", "2026-10-31"):
        (tmp_path / f"{stem}_{month}.pdf").write_bytes(b"%PDF " + month.encode())
    wayback_url = "https://web.archive.org/web/20250418224515id_/" + gdc.LIVE_URL
    (tmp_path / "_provenance.md").write_text(
        "## Sources\n\n| File(s) | Source | URL |\n|---|---|---|\n"
        f"| {stem}_2026-08-31.pdf | GDC live (served as `Aug2026.pdf`) | "
        f"{gdc.LIVE_URL} |\n"
        f"| {stem}_2025-03-31.pdf | Wayback capture | {wayback_url} |\n"
        f"| {stem}_2025-01-31.pdf | GDC live, file since removed | {gdc.LIVE_URL} |\n"
        "\n## File Checksums\n\n| File | SHA-256 |\n|---|---|\n"
        f"| {stem}_2026-08-31.pdf | abc |\n"
    )
    live = gdc.Report(
        as_of=gdc.dt.date(2026, 10, 31),
        name=f"{stem}_2026-10-31.pdf",
        origin="live",
        url=gdc.LIVE_URL,
        outcome="new",
    )
    capture = gdc.Report(
        as_of=gdc.dt.date(2025, 3, 31),
        name=f"{stem}_2025-03-31.pdf",
        origin="wayback",
        url=wayback_url,
        outcome="known",
        wayback_timestamp="20250418224515",
    )
    gdc._write_provenance(tmp_path, live, [capture], wayback_ok=True)
    sources = (tmp_path / "_provenance.md").read_text().split("## File Checksums")[0]
    rows = [line for line in sources.splitlines() if line.startswith(f"| {stem}_")]
    assert [row.split("|")[1].strip() for row in rows] == [
        f"{stem}_2026-10-31.pdf",
        f"{stem}_2025-03-31.pdf",
        f"{stem}_2026-08-31.pdf",
    ]
    assert "served as `Aug2026.pdf`" in rows[2]


def test_gdc_live_fetch_log_keeps_months_after_overwrite(monkeypatch, tmp_path):
    """A month archived live is logged once and keeps its source row later.

    The scheduled capture runs in a directory with no earlier ``_provenance.md``
    (only the PDFs and the log come back from R2), so once GDC overwrites the
    month the log is the only record that the file came from the live URL.
    """
    stem = gdc.STEM
    bronze_dir = tmp_path / "deportation_detainers"
    served = {"2026-10-31": "Oct2026.pdf", "2026-11-30": "Nov2026.pdf"}

    def run(month, outcome):
        def fake_live(sess, bdir, force, written):
            name = f"{stem}_{month}.pdf"
            (bdir / name).write_bytes(b"%PDF " + month.encode())
            return gdc.Report(
                as_of=gdc.dt.date.fromisoformat(month),
                name=name,
                origin="live",
                url=gdc.LIVE_URL,
                outcome=outcome,
                served_as=served[month],
            )

        monkeypatch.setattr(gdc, "fetch_live", fake_live)
        monkeypatch.setattr(gdc, "fetch_wayback", lambda *a: ([], True))
        assert gdc.fetch_deportation_detainers(None, False, tmp_path)

    run("2026-10-31", "new")
    run("2026-10-31", "existing")  # the same month again: not logged twice
    (bronze_dir / "_provenance.md").unlink()  # the capture dir holds none
    run("2026-11-30", "new")  # GDC has overwritten October

    entries = [
        gdc.json.loads(line)
        for line in (bronze_dir / gdc.LIVE_FETCH_LOG).read_text().splitlines()
    ]
    assert [e["file"] for e in entries] == [
        f"{stem}_2026-10-31.pdf",
        f"{stem}_2026-11-30.pdf",
    ]
    assert entries[0]["sha256"] == gdc._download.sha256(
        bronze_dir / f"{stem}_2026-10-31.pdf"
    )
    sources = (bronze_dir / "_provenance.md").read_text().split("## File Checksums")[0]
    rows = [line for line in sources.splitlines() if line.startswith(f"| {stem}_")]
    assert [row.split("|")[1].strip() for row in rows] == [
        f"{stem}_2026-11-30.pdf",
        f"{stem}_2026-10-31.pdf",
    ]
    assert "served as `Oct2026.pdf`" in rows[1] and gdc.LIVE_URL in rows[1]

    # A logged file no longer on disk loses its row.
    (bronze_dir / f"{stem}_2026-10-31.pdf").unlink()
    run("2026-11-30", "existing")
    sources = (bronze_dir / "_provenance.md").read_text().split("## File Checksums")[0]
    assert f"{stem}_2026-10-31.pdf" not in sources
