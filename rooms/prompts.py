"""Prompt builders. No author attribution is written into any prompt."""

from __future__ import annotations

import json

# Substrings that must never appear as attribution keys in a built prompt.
FORBIDDEN_ATTRIBUTION = (
    "author_agent",
    "author_commit",
    "written by",
    "author:",
)


def _messages(system: str, user: str) -> list[dict]:
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def assert_no_attribution(messages: list[dict]) -> None:
    blob = json.dumps(messages).lower()
    for needle in FORBIDDEN_ATTRIBUTION:
        if needle in blob:
            raise AssertionError(f"attribution leaked into prompt: {needle}")


def build_prompt(agent: dict, mode: str, screen: str, budget: dict) -> list[dict]:
    system = (
        f"You occupy {agent['room_id']}. Role: {agent['role']}. "
        "Reply in plain text. Do not invent addresses."
    )
    user = (
        f"mode: {mode}\n"
        f"tick budget calls remaining: {budget.get('calls_remaining')}\n"
        f"tick budget tokens remaining: {budget.get('tokens_remaining')}\n"
        f"screen:\n{screen}\n"
    )
    messages = _messages(system, user)
    assert_no_attribution(messages)
    return messages


def build_favorite_prompt(
    agent: dict,
    criterion: str,
    candidates: list[tuple[str, str]],
    budget: dict,
) -> list[dict]:
    """candidates is a list of (address, body). Bodies are unattributed."""
    lines = []
    for addr, body in candidates:
        lines.append(f"ADDRESS {addr}\n{body}\n")
    system = (
        f"You occupy {agent['room_id']}. Role: {agent['role']}. "
        "You are given unattributed writings. Pick exactly one."
    )
    user = (
        f"criterion: {criterion}\n"
        f"budget tokens remaining: {budget.get('tokens_remaining')}\n"
        "candidates:\n"
        + "\n".join(lines)
        + "\nPick exactly one. Return JSON only: "
        '{"chosen":"<address>","reason":"<one or two sentences>"}\n'
    )
    messages = _messages(system, user)
    assert_no_attribution(messages)
    return messages


def build_visit_prompt(agent: dict, address: str, body: str, budget: dict) -> list[dict]:
    system = (
        f"You occupy {agent['room_id']}. Role: {agent['role']}. "
        "Respond in one paragraph or less. You are a visitor."
    )
    user = (
        f"visit address: {address}\n"
        f"budget tokens remaining: {budget.get('tokens_remaining')}\n"
        f"content:\n{body}\n"
    )
    messages = _messages(system, user)
    assert_no_attribution(messages)
    return messages


def build_write_prompt(agent: dict, topic: str, budget: dict) -> list[dict]:
    system = (
        f"You occupy {agent['room_id']}. Role: {agent['role']}. "
        "Write a short piece. Do not sign it."
    )
    user = (
        f"topic: {topic}\n"
        f"budget tokens remaining: {budget.get('tokens_remaining')}\n"
        "Write 8 to 16 lines. No title line that names a writer.\n"
    )
    messages = _messages(system, user)
    assert_no_attribution(messages)
    return messages
