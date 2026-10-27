"""Edges and attachments join sync (P2-02, D-045's list grows)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select

from app.db import get_sessionmaker
from app.models import Attachment, Edge, Node
from tests.api import new_id
from tests.test_sync import at, change, conflicts, pull, push

SHA = "b" * 64


def node_row(title: str, **fields: Any) -> dict[str, Any]:
    return {
        "id": new_id(),
        "type": "idea",
        "title": title,
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    } | fields


def edge_row(src: str, dst: str, *, minute: int = 1, **fields: Any) -> dict[str, Any]:
    return {
        "id": new_id(),
        "src": src,
        "dst": dst,
        "type": "relates_to",
        "created_at": at(minute),
        "updated_at": at(minute),
        "origin_device": "phone",
    } | fields


def attachment_row(node_id: str, *, minute: int = 1, **fields: Any) -> dict[str, Any]:
    return {
        "id": new_id(),
        "node_id": node_id,
        "filename": "sails.pdf",
        "mime_type": "application/pdf",
        "size_bytes": 2_000_000,
        "sha256": SHA,
        "created_at": at(minute),
        "updated_at": at(minute),
        "origin_device": "phone",
    } | fields


async def two_nodes(client: AsyncClient) -> tuple[str, str]:
    a, b = node_row("Solar sails"), node_row("Photon pressure")
    result = await push(client, change("nodes", a), change("nodes", b))
    assert len(result["accepted"]) == 2
    return a["id"], b["id"]


async def suggest(src: str, dst: str) -> Edge:
    """The laptop's link suggestion, written directly as the worker will (P2-11)."""
    edge = Edge(
        id=uuid.uuid4(),
        src=uuid.UUID(src),
        dst=uuid.UUID(dst),
        type="relates_to",
        status="suggested",
        reason="Both are about pushing a craft with light.",
        score=0.82,
        expires_at=datetime.now(UTC) + timedelta(days=30),
        created_at=datetime.fromisoformat(at(2)),
        updated_at=datetime.fromisoformat(at(2)),
        origin_device="laptop",
    )
    async with get_sessionmaker()() as session:
        session.add(edge)
        await session.commit()
    return edge


async def stored_edge(edge_id: str | uuid.UUID) -> Edge:
    async with get_sessionmaker()() as session:
        edge = await session.get(Edge, uuid.UUID(str(edge_id)))
        assert edge is not None
        return edge


def rows_of(pulled: dict[str, Any], table: str) -> list[dict[str, Any]]:
    return [c["row"] for c in pulled["changes"] if c["table"] == table]


# ---------------------------------------------------------------- edges


async def test_a_manual_link_made_on_the_phone_syncs(auth_client: AsyncClient) -> None:
    a, b = await two_nodes(auth_client)
    link = edge_row(a, b)

    result = await push(auth_client, change("edges", link))

    assert result == {"accepted": [link["id"]], "rejected": []}
    [row] = rows_of(await pull(auth_client), "edges")
    assert (row["src"], row["dst"], row["status"]) == (a, b, "manual")


async def test_nodes_and_their_link_in_one_batch_apply_parents_first(
    auth_client: AsyncClient,
) -> None:
    a, b = node_row("Sails"), node_row("Lasers")
    link = edge_row(a["id"], b["id"])

    result = await push(auth_client, change("edges", link), change("nodes", a), change("nodes", b))

    assert result["rejected"] == []
    assert len(result["accepted"]) == 3


async def test_keeping_a_suggestion_offline_keeps_the_laptops_reason(
    auth_client: AsyncClient,
) -> None:
    a, b = await two_nodes(auth_client)
    suggestion = await suggest(a, b)
    [pulled] = rows_of(await pull(auth_client), "edges")
    assert pulled["status"] == "suggested" and pulled["reason"]

    # The phone keeps it while offline and pushes its copy later, server fields and all.
    kept = pulled | {"status": "kept", "updated_at": at(5), "reason": "edited", "score": 0}
    result = await push(auth_client, change("edges", kept))

    assert result["accepted"] == [str(suggestion.id)]
    edge = await stored_edge(suggestion.id)
    assert edge.status == "kept"
    assert edge.reason == "Both are about pushing a craft with light."
    assert edge.score is not None and abs(edge.score - 0.82) < 1e-6
    assert edge.expires_at == suggestion.expires_at


async def test_a_dismissed_suggestion_stays_as_a_dismissed_row(auth_client: AsyncClient) -> None:
    a, b = await two_nodes(auth_client)
    suggestion = await suggest(a, b)
    [pulled] = rows_of(await pull(auth_client), "edges")

    await push(auth_client, change("edges", pulled | {"status": "dismissed", "updated_at": at(5)}))

    # The live, dismissed row is the memory that this pair is never suggested again.
    edge = await stored_edge(suggestion.id)
    assert (edge.status, edge.deleted_at) == ("dismissed", None)


async def test_undo_of_a_keep_puts_the_suggestion_back(auth_client: AsyncClient) -> None:
    a, b = await two_nodes(auth_client)
    suggestion = await suggest(a, b)
    [pulled] = rows_of(await pull(auth_client), "edges")
    await push(auth_client, change("edges", pulled | {"status": "kept", "updated_at": at(5)}))

    result = await push(
        auth_client, change("edges", pulled | {"status": "suggested", "updated_at": at(6)})
    )

    assert result["rejected"] == []
    edge = await stored_edge(suggestion.id)
    assert (edge.status, edge.reason) == ("suggested", suggestion.reason)


async def test_a_manual_link_cant_become_a_suggestion(auth_client: AsyncClient) -> None:
    a, b = await two_nodes(auth_client)
    link = edge_row(a, b)
    await push(auth_client, change("edges", link))

    result = await push(
        auth_client, change("edges", link | {"status": "suggested", "updated_at": at(6)})
    )

    assert result["rejected"][0]["reason"] == "Only the laptop suggests links."


async def test_a_device_cant_invent_a_suggestion(auth_client: AsyncClient) -> None:
    a, b = await two_nodes(auth_client)

    result = await push(auth_client, change("edges", edge_row(a, b, status="suggested")))

    assert result["rejected"][0]["reason"] == "Only the laptop suggests links."


async def test_a_note_cant_link_to_itself(auth_client: AsyncClient) -> None:
    a, _ = await two_nodes(auth_client)

    result = await push(auth_client, change("edges", edge_row(a, a)))

    assert result["rejected"][0]["reason"] == "A note can't link to itself."


async def test_a_links_ends_cant_change(auth_client: AsyncClient) -> None:
    a, b = await two_nodes(auth_client)
    link = edge_row(a, b)
    await push(auth_client, change("edges", link))

    result = await push(
        auth_client, change("edges", link | {"src": b, "dst": a, "updated_at": at(9)})
    )

    assert "can't change" in result["rejected"][0]["reason"]


async def test_the_same_link_twice_is_refused_kindly(auth_client: AsyncClient) -> None:
    a, b = await two_nodes(auth_client)
    await push(auth_client, change("edges", edge_row(a, b)))

    result = await push(auth_client, change("edges", edge_row(a, b, minute=3)))

    assert result["rejected"][0]["reason"] == "Those two are already linked that way."


async def test_unlinking_is_a_tombstone_and_a_new_link_can_follow(
    auth_client: AsyncClient,
) -> None:
    a, b = await two_nodes(auth_client)
    link = edge_row(a, b)
    await push(auth_client, change("edges", link))

    await push(auth_client, change("edges", link | {"deleted_at": at(4), "updated_at": at(4)}))
    again = await push(auth_client, change("edges", edge_row(a, b, minute=5)))

    assert again["rejected"] == []
    assert (await stored_edge(link["id"])).deleted_at is not None


async def test_an_older_edge_edit_loses_and_is_logged(auth_client: AsyncClient) -> None:
    a, b = await two_nodes(auth_client)
    suggestion = await suggest(a, b)
    [pulled] = rows_of(await pull(auth_client), "edges")
    await push(auth_client, change("edges", pulled | {"status": "kept", "updated_at": at(9)}))

    await push(auth_client, change("edges", pulled | {"status": "dismissed", "updated_at": at(7)}))

    assert (await stored_edge(suggestion.id)).status == "kept"
    assert [c.table_name for c in await conflicts()] == ["edges"]


# ---------------------------------------------------------------- attachments


async def test_an_attachment_row_syncs_without_its_file(auth_client: AsyncClient) -> None:
    a, _ = await two_nodes(auth_client)
    row = attachment_row(a, storage_path="C:/sneaky/path.pdf")

    result = await push(auth_client, change("attachments", row))

    assert result == {"accepted": [row["id"]], "rejected": []}
    [pulled] = rows_of(await pull(auth_client), "attachments")
    assert pulled["node_id"] == a and pulled["sha256"] == SHA
    assert pulled["storage_path"] is None  # the laptop sets it when the file arrives


async def test_the_laptops_storage_path_survives_a_rename(auth_client: AsyncClient) -> None:
    a, _ = await two_nodes(auth_client)
    row = attachment_row(a)
    await push(auth_client, change("attachments", row))
    async with get_sessionmaker()() as session:
        stored = await session.get(Attachment, uuid.UUID(row["id"]))
        assert stored is not None
        stored.storage_path = "attachments/bb/sails.pdf"
        await session.commit()

    await push(
        auth_client,
        change("attachments", row | {"filename": "Solar sails.pdf", "updated_at": at(4)}),
    )

    async with get_sessionmaker()() as session:
        renamed = await session.scalar(select(Attachment))
        assert renamed is not None
        assert (renamed.filename, renamed.storage_path) == (
            "Solar sails.pdf",
            "attachments/bb/sails.pdf",
        )


async def test_attachments_over_50_mb_are_refused(auth_client: AsyncClient) -> None:
    a, _ = await two_nodes(auth_client)

    result = await push(
        auth_client, change("attachments", attachment_row(a, size_bytes=50 * 1024 * 1024 + 1))
    )

    assert result["accepted"] == []
    assert result["rejected"][0]["reason"].startswith("size_bytes")


async def test_an_attachments_file_cant_change(auth_client: AsyncClient) -> None:
    a, _ = await two_nodes(auth_client)
    row = attachment_row(a)
    await push(auth_client, change("attachments", row))

    result = await push(
        auth_client, change("attachments", row | {"sha256": "c" * 64, "updated_at": at(4)})
    )

    assert "can't change" in result["rejected"][0]["reason"]


async def test_removing_an_attachment_is_a_tombstone(auth_client: AsyncClient) -> None:
    a, _ = await two_nodes(auth_client)
    row = attachment_row(a)
    await push(auth_client, change("attachments", row))

    await push(auth_client, change("attachments", row | {"deleted_at": at(4), "updated_at": at(4)}))

    [pulled] = rows_of(await pull(auth_client), "attachments")
    assert pulled["deleted_at"] is not None


# ---------------------------------------------------------------- research matches (P2-16)


async def radar_paper(idea: str) -> tuple[str, Edge]:
    """A paper the radar found and its match to the idea, as the worker writes them (D-079)."""
    paper = Node(
        id=uuid.uuid4(),
        type="source",
        title="Magnetic sail thrust in a variable solar wind",
        source_url="https://arxiv.org/abs/2601.00001",
        status="suggested",
        metadata_={"kind": "paper", "site": "arXiv", "year": 2026, "radar": {"ideas": [idea]}},
        created_at=datetime.fromisoformat(at(2)),
        updated_at=datetime.fromisoformat(at(2)),
        origin_device="laptop",
    )
    async with get_sessionmaker()() as session:
        session.add(paper)
        await session.commit()
    return str(paper.id), await suggest(str(paper.id), idea)


async def stored_node(node_id: str) -> Node:
    async with get_sessionmaker()() as session:
        node = await session.get(Node, uuid.UUID(node_id))
        assert node is not None
        return node


async def test_keeping_a_research_match_brings_the_paper_in_and_undo_puts_it_back(
    auth_client: AsyncClient,
) -> None:
    idea, _ = await two_nodes(auth_client)
    paper_id, match = await radar_paper(idea)
    pulled = await pull(auth_client)
    [paper] = [r for r in rows_of(pulled, "nodes") if r["id"] == paper_id]
    [edge] = rows_of(pulled, "edges")

    kept = await push(
        auth_client,
        change("nodes", paper | {"status": "active", "updated_at": at(5)}),
        change("edges", edge | {"status": "kept", "updated_at": at(5)}),
    )
    assert kept["rejected"] == []
    assert (await stored_node(paper_id)).status == "active"
    assert (await stored_edge(match.id)).status == "kept"

    # Undo after the keep has synced: the paper is a suggestion again.
    undone = await push(
        auth_client,
        change("nodes", paper | {"status": "suggested", "updated_at": at(6)}),
        change("edges", edge | {"status": "suggested", "updated_at": at(6)}),
    )
    assert undone["rejected"] == []
    assert (await stored_node(paper_id)).status == "suggested"
    assert (await stored_edge(match.id)).status == "suggested"


async def test_only_a_radar_paper_can_be_put_back_as_a_suggestion(auth_client: AsyncClient) -> None:
    a, _ = await two_nodes(auth_client)
    [mine] = [r for r in rows_of(await pull(auth_client), "nodes") if r["id"] == a]

    result = await push(
        auth_client, change("nodes", mine | {"status": "suggested", "updated_at": at(6)})
    )

    assert result["accepted"] == []
    assert "Only the research radar suggests papers." in str(result["rejected"])
