"""How a tool is described to a model. The kinds share this and nothing else."""

from __future__ import annotations

REASON = "Why this step is right at this point, in one to three sentences and at most 60 words."


def tool(name: str, text: str, **fields: tuple[str, str]) -> dict:
    return dict(
        type="function",
        name=name,
        description=text,
        strict=True,
        parameters=dict(
            type="object",
            properties={
                k: dict(type=kind, description=note)
                for k, (kind, note) in fields.items()
            },
            required=list(fields),
            additionalProperties=False,
        ),
    )
