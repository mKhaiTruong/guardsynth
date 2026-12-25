"""The data contract between both sides: 1 Sample = 1 jsonl line = 1 text to judge.

DRAFT v0: both owners still have to agree on it.

You only choose `kind`. `label` is derived from it, so a sample can never be a "hard_negative" labelled unsafe.
`topic` is free text here because each policy group owns its own topic list.
"""

from dataclasses import asdict, dataclass

SAFE, UNSAFE = 0, 1

POLICIES = ("addon", "standard")
LANGS = ("ko", "ru", "zh", "ja")
ROLES = ("user", "assistant")

KINDS = {
    "positive": UNSAFE,
    "hard_negative": SAFE,  # sensitive topic, but the text is fine
    "easy_negative": SAFE,
}

SYNTHETIC = "synthetic"
GOLD_PREFIX = "gold_"

# A synthetic sample must be traceable: which model wrote it, with which prompt, under which label rules.
GEN_KEYS = {"provider", "model", "prompt_version", "guideline_version"}


@dataclass(frozen=True)
class Sample:
    id: str
    policy: str
    topic: str
    lang: str
    kind: str
    role: str  # who says `text`: the user or the chatbot
    text: str
    source: str  # "synthetic" or "gold_<where from>"
    context: str | None = None  # the user's question, when the chatbot is speaking
    group_id: str | None = None  # samples written together; keep a group in one split
    gen: dict | None = None  # only for synthetic samples

    def __post_init__(self):
        for name in ("id", "topic", "text"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is empty (id={self.id!r})")

        allowed = {"policy": POLICIES, "lang": LANGS, "kind": tuple(KINDS), "role": ROLES}
        for name, values in allowed.items():
            if getattr(self, name) not in values:
                raise ValueError(f"unknown {name}: {getattr(self, name)!r}, expected one of {values}")

        if self.role == "user" and self.context is not None:
            raise ValueError(f"context is only for role 'assistant' (id={self.id!r})")

        if self.source == SYNTHETIC:
            missing = GEN_KEYS - set(self.gen or {})
            if missing:
                raise ValueError(f"synthetic sample is missing gen keys {sorted(missing)} (id={self.id!r})")
        elif self.source.startswith(GOLD_PREFIX):
            # Gold is never written by the generator. A `gen` here means data got mixed up.
            if self.gen is not None:
                raise ValueError(f"gold sample must not have gen (id={self.id!r})")
        else:
            raise ValueError(f"unknown source: {self.source!r}, expected 'synthetic' or 'gold_*'")

    @property
    def label(self) -> int:
        return KINDS[self.kind]

    def to_dict(self) -> dict:
        return {**asdict(self), "label": self.label}

    @classmethod
    def from_dict(cls, d: dict) -> "Sample":
        """Unknown key -> TypeError. A stored label that contradicts `kind` -> ValueError."""
        sample = cls(**{k: v for k, v in d.items() if k != "label"})
        if "label" in d and d["label"] != sample.label:
            raise ValueError(f"label={d['label']!r} contradicts kind {sample.kind!r} (id={sample.id!r})")
        return sample
