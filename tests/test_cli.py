from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from stamp.cli import app

runner = CliRunner()


def test_keygen_exit_code_zero(tmp_path: Path) -> None:
    result = runner.invoke(app, ["keygen", "--name", "Test", "--out-dir", str(tmp_path)])
    assert result.exit_code == 0
    assert (tmp_path / "org.key").exists()
    assert (tmp_path / "org.pub").exists()
    assert "SELF-SIGNED" in result.output


def test_sign_then_verify_exit_code_zero(tmp_path: Path) -> None:
    runner.invoke(app, ["keygen", "--name", "Test", "--out-dir", str(tmp_path)])
    doc = tmp_path / "report.txt"
    doc.write_text("hello")

    sign_result = runner.invoke(
        app,
        [
            "sign",
            str(doc),
            "--reviewer",
            "K. Gowda",
            "--ai",
            "Claude",
            "--key",
            str(tmp_path / "org.key"),
            "--cert",
            str(tmp_path / "org.pub"),
        ],
    )
    assert sign_result.exit_code == 0

    verify_result = runner.invoke(app, ["verify", str(doc)])
    assert verify_result.exit_code == 0
    assert "VALID" in verify_result.output


def test_verify_exit_code_one_when_tampered(tmp_path: Path) -> None:
    runner.invoke(app, ["keygen", "--name", "Test", "--out-dir", str(tmp_path)])
    doc = tmp_path / "report.txt"
    doc.write_text("hello")
    runner.invoke(
        app,
        [
            "sign",
            str(doc),
            "--reviewer",
            "K. Gowda",
            "--ai",
            "Claude",
            "--key",
            str(tmp_path / "org.key"),
            "--cert",
            str(tmp_path / "org.pub"),
        ],
    )

    doc.write_text("hello, tampered")
    result = runner.invoke(app, ["verify", str(doc)])
    assert result.exit_code == 1


def test_verify_exit_code_two_when_no_stamp(tmp_path: Path) -> None:
    doc = tmp_path / "unsigned.txt"
    doc.write_text("never signed")
    result = runner.invoke(app, ["verify", str(doc)])
    assert result.exit_code == 2


def test_verify_exit_code_two_when_document_missing(tmp_path: Path) -> None:
    result = runner.invoke(app, ["verify", str(tmp_path / "nonexistent.txt")])
    assert result.exit_code == 2


def test_sign_exit_code_two_for_unsupported_format(tmp_path: Path) -> None:
    runner.invoke(app, ["keygen", "--name", "Test", "--out-dir", str(tmp_path)])
    doc = tmp_path / "program.exe"
    doc.write_bytes(b"\x00\x01")

    result = runner.invoke(
        app,
        [
            "sign",
            str(doc),
            "--reviewer",
            "K. Gowda",
            "--ai",
            "Claude",
            "--key",
            str(tmp_path / "org.key"),
            "--cert",
            str(tmp_path / "org.pub"),
        ],
    )
    assert result.exit_code == 2


def test_verify_json_output_is_valid_json(tmp_path: Path) -> None:
    import json

    runner.invoke(app, ["keygen", "--name", "Test", "--out-dir", str(tmp_path)])
    doc = tmp_path / "report.txt"
    doc.write_text("hello")
    runner.invoke(
        app,
        [
            "sign",
            str(doc),
            "--reviewer",
            "K. Gowda",
            "--ai",
            "Claude",
            "--key",
            str(tmp_path / "org.key"),
            "--cert",
            str(tmp_path / "org.pub"),
        ],
    )

    result = runner.invoke(app, ["verify", str(doc), "--json"])
    assert result.exit_code == 0
    body = json.loads(result.output)
    assert body["valid"] is True
    assert body["self_signed"] is True
