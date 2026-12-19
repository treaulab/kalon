import types

import pytest

from kalon.cli import main


def chunk(text):
    return types.SimpleNamespace(
        choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content=text))]
    )


def fake_stream(*texts):
    return iter([chunk(text) for text in texts])


def test_cli_prints_version(capsys):
    main([])
    assert capsys.readouterr().out.startswith("kalon ")


def test_chat_streams_reply(monkeypatch, capsys):
    calls = {}

    def completion(**kwargs):
        calls.update(kwargs)
        return fake_stream("Hello", ", ", "world")

    monkeypatch.setattr("litellm.completion", completion)
    main(["chat", "Say hi", "--model", "test/model"])

    captured = capsys.readouterr()
    assert captured.out == "Hello, world\n"
    assert calls["model"] == "test/model"
    assert calls["messages"] == [{"role": "user", "content": "Say hi"}]
    assert calls["stream"] is True


def test_chat_uses_model_from_env(monkeypatch, capsys):
    monkeypatch.setenv("KALON_MODEL", "env/model")
    seen = {}

    def completion(**kwargs):
        seen.update(kwargs)
        return fake_stream("ok")

    monkeypatch.setattr("litellm.completion", completion)
    main(["chat", "hi"])

    assert seen["model"] == "env/model"
    assert capsys.readouterr().out == "ok\n"


def test_chat_requires_model(monkeypatch, capsys):
    monkeypatch.delenv("KALON_MODEL", raising=False)

    with pytest.raises(SystemExit) as exc_info:
        main(["chat", "hi"])

    assert exc_info.value.code == 2
    assert "KALON_MODEL" in capsys.readouterr().err


def test_chat_includes_system_prompt(monkeypatch, capsys):
    seen = {}

    def completion(**kwargs):
        seen.update(kwargs)
        return fake_stream("ok")

    monkeypatch.setattr("litellm.completion", completion)
    main(["chat", "hi", "--model", "test/model", "--system", "Be brief."])

    assert seen["messages"] == [
        {"role": "system", "content": "Be brief."},
        {"role": "user", "content": "hi"},
    ]
    assert capsys.readouterr().out == "ok\n"


def test_chat_reports_errors(monkeypatch, capsys):
    def completion(**kwargs):
        raise RuntimeError("bad api key")

    monkeypatch.setattr("litellm.completion", completion)

    with pytest.raises(SystemExit) as exc_info:
        main(["chat", "hi", "--model", "test/model"])

    assert exc_info.value.code == 1
    assert "bad api key" in capsys.readouterr().err
