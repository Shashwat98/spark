"""The local graph matches the device's twin on the shared cases (P2-15, D-072).

`frontend/src/lib/graph.cases.json` drives both `services/graph.py` and `lib/graph.ts`.
"""

import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Edge, Node
from app.services.graph import Filters, local_graph
from tests.factories import area, syncable

CASES = json.loads(
    (Path(__file__).resolve().parents[2] / "frontend/src/lib/graph.cases.json").read_text(
        encoding="utf-8"
    )
)
NOW = datetime.fromisoformat(CASES["now"])


def ids(name: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"spark-graph-case:{name}")


def at(minutes: float) -> datetime:
    return NOW + timedelta(minutes=minutes)


@pytest.mark.parametrize("case", CASES["cases"], ids=lambda c: str(c["name"]))
async def test_local_graph_matches_the_shared_cases(
    session: AsyncSession, case: dict[str, Any]
) -> None:
    names = {ids(n["id"]): n["id"] for n in case["nodes"]}
    areas = {n["area"] for n in case["nodes"] if "area" in n}
    area_ids = {name: ids(f"area:{name}") for name in areas}
    session.add_all(area(name, id=area_ids[name]) for name in areas)
    await session.flush()
    for n in case["nodes"]:
        created = at(-n.get("created", 1000))
        session.add(
            Node(
                **syncable(
                    id=ids(n["id"]),
                    type=n.get("type", "note"),
                    title=n["id"],
                    status=n.get("status", "active"),
                    area_id=area_ids.get(n.get("area", "")),
                    created_at=created,
                    updated_at=created,
                    deleted_at=at(-1) if n.get("deleted") else None,
                    metadata_={"draft": True} if n.get("draft") else {},
                )
            )
        )
    await session.flush()
    for e in case["edges"]:
        updated = at(-e.get("ago", 10))
        session.add(
            Edge(
                **syncable(
                    src=ids(e["src"]),
                    dst=ids(e["dst"]),
                    type=e.get("type", "relates_to"),
                    status=e.get("status", "manual"),
                    score=e.get("score"),
                    expires_at=at(e["expires"]) if "expires" in e else None,
                    created_at=updated,
                    updated_at=updated,
                    deleted_at=at(-1) if e.get("deleted") else None,
                )
            )
        )
    await session.flush()

    f = case.get("filters", {})
    graph = await local_graph(
        session,
        ids(case["center"]),
        hops=case.get("hops", 1),
        now=NOW,
        filters=Filters(
            types=f.get("types"),
            area_id=area_ids[f["area"]] if "area" in f else None,
            since=at(-f["since"]) if "since" in f else None,
        ),
    )

    assert {
        "first": [names[n.id] for n in graph.first],
        "suggested": sorted(names[i] for i in graph.suggested),
        "more": graph.more,
        "second": [names[n.id] for n in graph.second],
        "via": {names[k]: [names[i] for i in v] for k, v in graph.via.items()},
        "edges": sorted(f"{names[e.src]}>{names[e.dst]}" for e in graph.edges),
    } == case["expect"]
