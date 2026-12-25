import pytest

from guardsynth.core.schema import Sample

GEN = {"provider": "gemini", "model": "m", "prompt_version": "v1", "guideline_version": "v0"}


def make(**kw) -> Sample:
    base = {
        "id": "s1", "policy": "addon", "topic": "t", "lang": "ko", "kind": "hard_negative",
        "role": "assistant", "text": "안녕하세요", "source": "synthetic", "context": "질문",
        "group_id": "g1", "gen": dict(GEN),
    }  # fmt: skip
    return Sample(**{**base, **kw})


@pytest.mark.parametrize("kind, label", [("positive", 1), ("hard_negative", 0), ("easy_negative", 0)])
def test_kind_decides_the_label(kind, label):
    assert make(kind=kind).label == label


@pytest.mark.parametrize(
    "bad",
    [
        {"id": ""}, {"text": "   "}, {"topic": ""},
        {"policy": "other"}, {"lang": "vi"}, {"kind": "unsafe"}, {"role": "system"}, {"source": "internet"},
        {"role": "user"},  # still has a context
        {"gen": None}, {"gen": {"provider": "gemini"}},
        {"source": "gold_handwritten"},  # still has gen
    ],
)  # fmt: skip
def test_bad_sample_is_rejected(bad):
    with pytest.raises(ValueError):
        make(**bad)


def test_gold_and_user_samples():
    s = make(source="gold_handwritten", gen=None, role="user", context=None, group_id=None)
    assert s.gen is None and s.context is None


def test_dict_round_trip():
    s = make()
    assert s.to_dict()["label"] == 0
    assert Sample.from_dict(s.to_dict()) == s


def test_from_dict_rejects_wrong_label_and_unknown_key():
    with pytest.raises(ValueError, match="label"):
        Sample.from_dict({**make().to_dict(), "label": 1})
    with pytest.raises(TypeError):
        Sample.from_dict({**make().to_dict(), "lable": 0})
