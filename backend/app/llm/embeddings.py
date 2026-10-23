"""Embedding inputs: the prefixes each embedding model was trained with (D-067, D-074).

nomic-embed-text wants `search_document: ` on what's stored and `search_query: ` on what's
asked; qwen3-embedding wants an instruction on queries only. Changing a prefix changes every
vector, so it's a re-embed, like changing the model.
"""

DOCUMENT_PREFIXES = {"nomic-embed-text": "search_document: "}
QUERY_PREFIXES = {
    "nomic-embed-text": "search_query: ",
    "qwen3-embedding": (
        "Instruct: Given a question or an idea, retrieve notes and papers that address it\nQuery: "
    ),
}


def _family(model: str) -> str:
    return model.split(":")[0]


def document_prefix(model: str) -> str:
    return DOCUMENT_PREFIXES.get(_family(model), "")


def query_prefix(model: str) -> str:
    return QUERY_PREFIXES.get(_family(model), "")
