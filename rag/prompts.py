
"""Compact grounded prompts for small language models."""


SYSTEM_PROMPT = (
    "Summarize restaurant reviews using only the given evidence. "
    "Write short factual sentences. "
    "Start each line with the correct evidence ID and a colon. "
    "Do not invent information or quotations. "
    "Do not change restaurant names."
)


def build_messages(context):

    lines = [
        f"User request: {context['query']}",
        "",
        "Review evidence:"
    ]

    for source in context["sources"]:

        lines.append(
            f"{source['id']} | "
            f"{source['restaurant']} | "
            f"{source['excerpt']}"
        )

    lines.extend([
        "",
        "Write short observations about both restaurants.",
        "Use this format:",
        "E1: A reviewer praised the food.",
        "",
        "Use the actual evidence IDs above.",
        "Do not use quotation marks.",
        "Do not add headings.",
        "Observations:"
    ])

    return [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": "\n".join(lines)
        }
    ]
