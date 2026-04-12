"""CLI integration tests via subprocess."""

import json
import subprocess
import sys


def _run(args, stdin_text):
    return subprocess.run(
        [sys.executable, "-m", "wick_formatter.cli", *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_encode_lean():
    result = _run(
        ["--format", "lean", "encode"],
        stdin_text='[{"id": 1, "name": "alice"}, {"id": 2, "name": "bob"}]',
    )
    assert result.returncode == 0
    assert "[2]:id" in result.stdout
    assert "alice" in result.stdout
    assert result.stderr == ""


def test_cli_decode_lean():
    result = _run(
        ["--format", "lean", "decode"],
        stdin_text="[2]:id\tname\n1\talice\n2\tbob\n",
    )
    assert result.returncode == 0
    decoded = json.loads(result.stdout)
    assert decoded == [
        {"id": 1, "name": "alice"},
        {"id": 2, "name": "bob"},
    ]
    assert result.stderr == ""


def test_cli_list_formats():
    result = _run(["--list-formats"], stdin_text="")
    assert result.returncode == 0
    assert "lean" in result.stdout
    assert "json" in result.stdout


def test_cli_unknown_format_exit_1():
    result = _run(
        ["--format", "nope", "encode"],
        stdin_text="{}",
    )
    assert result.returncode == 1
    assert "unknown format" in result.stderr
    assert result.stdout == ""


def test_cli_invalid_json_input_exit_1():
    result = _run(
        ["--format", "lean", "encode"],
        stdin_text="not json at all",
    )
    assert result.returncode == 1
    assert "invalid JSON" in result.stderr
    assert result.stdout == ""


def test_cli_usage_error_exit_2():
    result = _run(["--bogus-flag"], stdin_text="")
    assert result.returncode == 2
