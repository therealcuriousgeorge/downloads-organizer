import tempfile
from pathlib import Path

from organizer import sanitize_name, generate_summary


def test_sanitize_name():
    assert sanitize_name(" my file (1).txt ") == "my_file_(1).txt" or sanitize_name(" my file (1).txt ") == "my_file_(1).txt"


def test_generate_summary_text():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        p = td / "example.txt"
        p.write_text("First line summary\nSecond line")
        s = generate_summary(p)
        assert "First" in s or "First_line" in s
