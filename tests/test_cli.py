import json
import subprocess
import sys

from urdu_itn.cli import main


def test_cli_text_argument(capsys):
    assert main(["پچیس", "ہزار", "روپے"]) == 0
    assert capsys.readouterr().out.strip() == "25000 روپے"


def test_cli_stdin(monkeypatch, capsys):
    import io

    monkeypatch.setattr(sys, "stdin", io.StringIO("ڈھائی سو روپے\nاسی لیے\n"))
    main([])
    assert capsys.readouterr().out.splitlines() == ["250 روپے", "اسی لیے"]


def test_cli_json_lists_changes(capsys):
    main(["--json", "ساڑھے", "تین", "بجے"])
    data = json.loads(capsys.readouterr().out)
    assert data[0]["replacement"] == "3:30 بجے"
    assert data[0]["rule"] == "clock"


def test_cli_options(capsys):
    main(["--digits", "urdu", "--group", "international", "پچیس", "ہزار", "روپے"])
    assert capsys.readouterr().out.strip() == "۲۵,۰۰۰ روپے"


def test_module_entry_point():
    out = subprocess.run(
        [sys.executable, "-m", "urdu_itn", "دو", "سو", "روپے"],
        capture_output=True, text=True, check=True,
        env={"PYTHONPATH": str(__import__("pathlib").Path(__file__).resolve().parents[1] / "src"), "PATH": ""},
    ).stdout.strip()
    assert out == "200 روپے"
