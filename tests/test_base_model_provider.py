import pytest

from llmmon.models.providers.base import BaseModelProvider, Model


def test_base_model_provider_is_abstract():
    with pytest.raises(TypeError):
        BaseModelProvider()


def test_model_holds_name_and_source():
    model = Model(name="llama3:8b", source="Ollama")
    assert model.name == "llama3:8b"
    assert model.source == "Ollama"


def test_model_metrics_default_to_none():
    model = Model(name="llama3:8b", source="Ollama")
    assert model.size is None
    assert model.vram is None
    assert model.ram is None
    assert model.can_control is True


def test_model_fields_and_equality():
    model = Model(
        name="llama3:8b",
        source="Ollama",
        size=4_000_000_000,
        vram=2_000_000_000,
        ram=1_000_000_000,
    )
    assert model.size == 4_000_000_000
    assert model.vram == 2_000_000_000
    assert model.ram == 1_000_000_000
    assert model == Model(
        name="llama3:8b",
        source="Ollama",
        size=4_000_000_000,
        vram=2_000_000_000,
        ram=1_000_000_000,
    )
