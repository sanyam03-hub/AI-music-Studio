import os

from studio import load_env_file


def test_env_file_fills_missing_settings_without_overriding_real_ones(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('# my settings\nSTUDIO_A=from file\n\nSTUDIO_B="quoted value"\nSTUDIO_C=from file\nnot a setting\n')
    monkeypatch.delenv("STUDIO_A", raising=False)
    monkeypatch.delenv("STUDIO_B", raising=False)
    monkeypatch.setenv("STUDIO_C", "from shell")

    load_env_file(env)

    assert os.environ["STUDIO_A"] == "from file"
    assert os.environ["STUDIO_B"] == "quoted value"
    assert os.environ["STUDIO_C"] == "from shell"
    monkeypatch.delenv("STUDIO_A")
    monkeypatch.delenv("STUDIO_B")


def test_missing_env_file_is_fine(tmp_path):
    load_env_file(tmp_path / "nope.env")
