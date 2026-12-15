from llmmon.models.models_renderer import ModelsRenderer
from llmmon.models.providers.base import Model


def test_merge_puts_running_first_and_fills_size():
    installed = [Model(name="a", source="Ollama", size=100)]
    running = [Model(name="a", source="Ollama", vram=60, ram=40)]
    assert ModelsRenderer._merge(installed, running) == [
        (Model(name="a", source="Ollama", size=100, vram=60, ram=40), True)
    ]


def test_merge_running_first_regardless_of_source():
    installed = [
        Model(name="a", source="Ollama", size=100),
        Model(name="b", source="llama.cpp", size=200),
    ]
    running = [Model(name="b", source="llama.cpp", vram=120, ram=80)]
    assert ModelsRenderer._merge(installed, running) == [
        (Model(name="b", source="llama.cpp", size=200, vram=120, ram=80), True),
        (Model(name="a", source="Ollama", size=100), False),
    ]


def test_merge_keeps_stopped_models_after_running():
    installed = [
        Model(name="a", source="Ollama", size=100),
        Model(name="b", source="Ollama", size=200),
    ]
    running = [Model(name="b", source="Ollama", vram=120, ram=80)]
    assert ModelsRenderer._merge(installed, running) == [
        (Model(name="b", source="Ollama", size=200, vram=120, ram=80), True),
        (Model(name="a", source="Ollama", size=100), False),
    ]


def test_merge_running_model_without_installed_size():
    installed = []
    running = [Model(name="a", source="Ollama", vram=60, ram=40)]
    assert ModelsRenderer._merge(installed, running) == [
        (Model(name="a", source="Ollama", vram=60, ram=40), True)
    ]


def test_merge_preserves_uncontrollable_flag():
    installed = [Model(name="a", source="llama.cpp", size=100, can_control=False)]
    running = [Model(name="a", source="llama.cpp", vram=60, can_control=False)]
    assert ModelsRenderer._merge(installed, running) == [
        (
            Model(
                name="a",
                source="llama.cpp",
                size=100,
                vram=60,
                can_control=False,
            ),
            True,
        )
    ]
