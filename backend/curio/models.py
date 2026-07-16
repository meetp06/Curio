from pydantic import BaseModel, Field, model_validator


class Tier(BaseModel):
    """One rung of difficulty in a ladder. Carries no question yet."""

    index: int = Field(description="1-based difficulty rank. 1 is easiest.")
    focus: str = Field(
        description="One line naming exactly what this tier tests, e.g. "
        "'terminal value: exit multiple vs perpetuity growth'."
    )


class LadderSpec(BaseModel):
    """The plan for a ladder: ordered difficulty tiers, no questions."""

    topic: str = Field(description="The topic as the player phrased it.")
    tiers: list[Tier] = Field(
        description="Difficulty tiers in ascending order of difficulty."
    )

    @model_validator(mode="after")
    def tiers_are_contiguous_and_ordered(self):
        indices = [t.index for t in self.tiers]
        if indices != list(range(1, len(indices) + 1)):
            raise ValueError(f"tier indices must be 1..N in order, got {indices}")
        return self


class Rung(BaseModel):
    """A single playable question at one tier."""

    tier_index: int = Field(description="Which tier this question tests.")
    stem: str = Field(description="The question. Self-contained, no preamble.")
    options: list[str] = Field(
        description="Exactly four answer options. Distractors must be "
        "plausible to someone who half-knows the material."
    )
    correct_index: int = Field(description="0-based index of the correct option.")
    explanation: str = Field(
        description="One or two sentences on why the correct answer is correct. "
        "Shown after the player answers."
    )

    @model_validator(mode="after")
    def options_are_four_and_distinct(self):
        if len(self.options) != 4:
            raise ValueError(f"expected 4 options, got {len(self.options)}")
        if len(set(self.options)) != 4:
            raise ValueError(f"options must be distinct, got {self.options}")
        if not 0 <= self.correct_index < 4:
            raise ValueError(f"correct_index must be 0..3, got {self.correct_index}")
        return self
