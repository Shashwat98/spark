"""[[Wikilinks]] become mentions edges (P2-06, D-072)."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.db import get_sessionmaker
from app.models import Edge, Node
from app.services.wikilinks import mention_edge_id, normalise, parse
from tests.api import new_id
from tests.test_sync import at, change, conflicts, push

CASES = json.loads(
    (Path(__file__).resolve().parents[2] / "frontend/src/lib/wikilinks.cases.json").read_text(
        encoding="utf-8"
    )
)


# ---------------------------------------------------------------- the shared fixture


@pytest.mark.parametrize("case", CASES["parse"], ids=lambda c: str(c["body"])[:30])
def test_parse_matches_the_shared_cases(case: dict[str, Any]) -> None:
    assert parse(case["body"]) == case["links"]


@pytest.mark.parametrize("case", CASES["normalise"], ids=lambda c: c["key"])
def test_normalise_matches_the_shared_cases(case: dict[str, Any]) -> None:
    assert normalise(case["title"]) == case["key"]


def test_mention_ids_match_the_shared_cases() -> None:
    for case in CASES["ids"]:
        assert str(mention_edge_id(case["src"], case["dst"])) == case["id"]


# ---------------------------------------------------------------- through the API


async def note(client: AsyncClient, body: str, **fields: Any) -> dict[str, Any]:
    response = await client.post(
        "/api/nodes", json={"id": new_id(), "type": "note", "body": body} | fields
    )
    assert response.status_code == 201, response.text
    return dict(response.json())


async def mentions(src: str | None = None) -> list[Edge]:
    async with get_sessionmaker()() as session:
        query = select(Edge).where(Edge.type == "mentions", Edge.deleted_at.is_(None))
        if src:
            query = query.where(Edge.src == src)
        return list((await session.scalars(query)).all())


async def metadata(node_id: str) -> dict[str, Any]:
    async with get_sessionmaker()() as session:
        node = await session.get(Node, node_id)
        assert node is not None
        return dict(node.metadata_)


async def test_a_link_to_an_existing_page_becomes_a_mention(auth_client: AsyncClient) -> None:
    sails = await note(auth_client, "Solar sails")
    idea = await note(auth_client, "Push probes with [[solar SAILS]] and [[Lasers]].")

    [edge] = await mentions(idea["id"])
    assert (str(edge.dst), edge.status, str(edge.id)) == (
        sails["id"],
        "manual",
        str(mention_edge_id(idea["id"], sails["id"])),
    )
    assert edge.updated_at.isoformat().startswith(idea["updated_at"][:19])
    assert (await metadata(idea["id"]))["unresolved_links"] == ["lasers"]


async def test_backlinks_come_from_edges(auth_client: AsyncClient) -> None:
    sails = await note(auth_client, "Solar sails")
    first = await note(auth_client, "See [[Solar sails]]")
    second = await note(auth_client, "Also [[Solar sails]]")

    response = await auth_client.get("/api/edges", params={"dst": sails["id"]})

    assert {e["src"] for e in response.json()} == {first["id"], second["id"]}


async def test_a_page_made_later_picks_up_waiting_links(auth_client: AsyncClient) -> None:
    idea = await note(auth_client, "Push probes with [[Lasers]]")
    assert await mentions() == []

    lasers = await note(auth_client, "Lasers")

    [edge] = await mentions(idea["id"])
    assert str(edge.dst) == lasers["id"]
    assert "unresolved_links" not in await metadata(idea["id"])


async def test_removing_the_link_from_the_text_removes_the_mention(
    auth_client: AsyncClient,
) -> None:
    await note(auth_client, "Solar sails")
    idea = await note(auth_client, "Uses [[Solar sails]]")

    await auth_client.patch(f"/api/nodes/{idea['id']}", json={"body": "No links now"})
    assert await mentions() == []

    await auth_client.patch(f"/api/nodes/{idea['id']}", json={"body": "Back to [[Solar sails]]"})
    [edge] = await mentions()
    assert edge.id == mention_edge_id(idea["id"], edge.dst)  # the same row, restored


async def test_renaming_a_page_unlinks_text_that_used_the_old_title(
    auth_client: AsyncClient,
) -> None:
    sails = await note(auth_client, "Solar sails")
    idea = await note(auth_client, "Uses [[Solar sails]]")

    await auth_client.patch(f"/api/nodes/{sails['id']}", json={"title": "Light sails"})

    assert await mentions() == []
    assert (await metadata(idea["id"]))["unresolved_links"] == ["solar sails"]


async def test_deleting_a_page_unlinks_it_and_its_own_links(auth_client: AsyncClient) -> None:
    sails = await note(auth_client, "Solar sails")
    lasers = await note(auth_client, "Lasers and [[Solar sails]]")
    await note(auth_client, "Uses [[Lasers]]")

    await auth_client.delete(f"/api/nodes/{lasers['id']}")

    assert await mentions() == []
    _ = sails


async def test_a_note_never_mentions_itself_and_links_go_to_the_oldest_page(
    auth_client: AsyncClient,
) -> None:
    older = await note(auth_client, "Twins", created_at=at(0))
    await note(auth_client, "Twins", created_at=at(5))
    selfish = await note(auth_client, "Twins and [[Twins]]", title="Twins", created_at=at(9))

    [edge] = await mentions(selfish["id"])
    assert str(edge.dst) == older["id"]


async def test_radar_papers_arent_link_targets(auth_client: AsyncClient) -> None:
    async with get_sessionmaker()() as session, session.begin():
        session.add(
            Node(
                id=new_id(),
                type="source",
                title="Unkept paper",
                status="suggested",
                created_at=datetime.fromisoformat(at(0)),
                updated_at=datetime.fromisoformat(at(0)),
                origin_device="laptop",
                metadata_={},
            )
        )
    idea = await note(auth_client, "Is [[Unkept paper]] good?")

    assert await mentions(idea["id"]) == []


async def test_device_cant_hand_make_a_mention(auth_client: AsyncClient) -> None:
    a = await note(auth_client, "A")
    b = await note(auth_client, "B")

    response = await auth_client.post(
        "/api/edges", json={"id": new_id(), "src": a["id"], "dst": b["id"], "type": "mentions"}
    )

    assert response.status_code == 422
    assert "edit the text" in response.json()["detail"]


# ---------------------------------------------------------------- through sync, from a device


def node_row(body: str, **fields: Any) -> dict[str, Any]:
    return {
        "id": new_id(),
        "type": "note",
        "body": body,
        "created_at": at(0),
        "updated_at": at(0),
        "origin_device": "phone",
    } | fields


async def test_a_device_and_the_laptop_derive_the_same_mention(auth_client: AsyncClient) -> None:
    """The phone derives the mention offline; the laptop derives it too: one row, no conflict."""
    sails = node_row("Solar sails")
    idea = node_row("Uses [[Solar sails]]", updated_at=at(3))
    device_edge = {
        "id": str(mention_edge_id(idea["id"], sails["id"])),
        "src": idea["id"],
        "dst": sails["id"],
        "type": "mentions",
        "status": "manual",
        "created_at": at(3),
        "updated_at": at(3),
        "origin_device": "phone",
    }

    result = await push(
        auth_client, change("nodes", sails), change("nodes", idea), change("edges", device_edge)
    )

    assert result["rejected"] == []
    assert [str(e.id) for e in await mentions()] == [device_edge["id"]]
    assert await conflicts() == []


async def test_the_laptop_derives_mentions_for_text_synced_without_them(
    auth_client: AsyncClient,
) -> None:
    sails = node_row("Solar sails")
    idea = node_row("Uses [[Solar sails]]")

    await push(auth_client, change("nodes", sails), change("nodes", idea))

    [edge] = await mentions()
    assert (str(edge.src), str(edge.dst), edge.origin_device) == (idea["id"], sails["id"], "phone")


async def test_a_mention_with_a_made_up_id_is_refused(auth_client: AsyncClient) -> None:
    sails, idea = node_row("Solar sails"), node_row("Uses [[Solar sails]]")
    await push(auth_client, change("nodes", sails), change("nodes", idea))
    fake = {
        "id": new_id(),
        "src": idea["id"],
        "dst": sails["id"],
        "type": "mentions",
        "created_at": at(1),
        "updated_at": at(1),
        "origin_device": "phone",
    }

    result = await push(auth_client, change("edges", fake))

    assert "edit the text" in result["rejected"][0]["reason"]


async def test_a_device_can_remove_a_mention_it_derived(auth_client: AsyncClient) -> None:
    sails, idea = node_row("Solar sails"), node_row("Uses [[Solar sails]]")
    await push(auth_client, change("nodes", sails), change("nodes", idea))
    edge_id = str(mention_edge_id(idea["id"], sails["id"]))
    edited = idea | {"body": "No link", "updated_at": at(4)}
    tombstone = {
        "id": edge_id,
        "src": idea["id"],
        "dst": sails["id"],
        "type": "mentions",
        "created_at": at(0),
        "updated_at": at(4),
        "deleted_at": at(4),
        "origin_device": "phone",
    }

    result = await push(auth_client, change("nodes", edited), change("edges", tombstone))

    assert result["rejected"] == []
    assert await mentions() == []
