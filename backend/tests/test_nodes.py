"""Nodes API (P1-07): thoughts and links captured as unprocessed nodes."""

from typing import Any

import pytest
from httpx import AsyncClient

from tests.api import make_area, new_id


async def capture(client: AsyncClient, **fields: Any) -> Any:
    return await client.post("/api/nodes", json={"id": new_id()} | fields)


async def make_node(client: AsyncClient, **fields: Any) -> dict[str, Any]:
    response = await capture(client, **fields)
    assert response.status_code == 201, response.text
    return dict(response.json())


# ---------------------------------------------------------------- the ticket's acceptance test


async def test_a_thought_can_be_created_edited_and_tombstoned(auth_client: AsyncClient) -> None:
    thought = await make_node(
        auth_client, type="idea", body="Solar sails powered by lasers\n\nWhat about heat?"
    )
    path = f"/api/nodes/{thought['id']}"

    edited = await auth_client.patch(path, json={"body": "Laser-pushed light sails"})
    deleted = await auth_client.delete(path)

    assert thought["title"] == "Solar sails powered by lasers"
    assert thought["metadata"] == {"processed": False}
    assert edited.json()["body"] == "Laser-pushed light sails"
    assert edited.json()["metadata"] == {"processed": False}
    assert deleted.status_code == 204
    assert (await auth_client.get(path)).status_code == 404


async def test_a_link_can_be_created_edited_and_tombstoned(auth_client: AsyncClient) -> None:
    link = await make_node(
        auth_client,
        type="source",
        source_url="https://example.com/fusion-update",
        title="Fusion milestone",
        body="Shared from Chrome: worth reading later",
    )
    path = f"/api/nodes/{link['id']}"

    edited = await auth_client.patch(path, json={"title": "Fusion milestone (NIF)"})
    deleted = await auth_client.delete(path)

    assert link["source_url"] == "https://example.com/fusion-update"
    assert link["body"] == "Shared from Chrome: worth reading later"
    assert link["metadata"] == {"processed": False, "kind": "web"}
    assert edited.json()["title"] == "Fusion milestone (NIF)"
    assert deleted.status_code == 204
    assert (await auth_client.get("/api/nodes")).json() == []


# ---------------------------------------------------------------- thoughts


async def test_title_comes_from_the_first_line(auth_client: AsyncClient) -> None:
    node = await make_node(auth_client, type="note", body="\n\n# Dark matter halos \nnotes")

    assert node["title"] == "Dark matter halos"
    assert node["body"] == "# Dark matter halos \nnotes"


async def test_long_first_lines_are_shortened_for_the_title(auth_client: AsyncClient) -> None:
    node = await make_node(auth_client, type="note", body="word " * 60)

    assert len(node["title"]) == 120
    assert node["title"].endswith("…")


async def test_an_explicit_title_wins(auth_client: AsyncClient) -> None:
    node = await make_node(auth_client, type="idea", title="Sails", body="Long text")

    assert node["title"] == "Sails"


async def test_switch_between_note_and_idea(auth_client: AsyncClient) -> None:
    node = await make_node(auth_client, type="idea", body="Maybe just a note")

    response = await auth_client.patch(f"/api/nodes/{node['id']}", json={"type": "note"})

    assert response.json()["type"] == "note"


async def test_thought_with_area(auth_client: AsyncClient) -> None:
    area = await make_area(auth_client, name="Learning")

    node = await make_node(auth_client, type="idea", body="Spectroscopy", area_id=area["id"])

    assert node["area_id"] == area["id"]
    listed = (await auth_client.get("/api/nodes", params={"area_id": area["id"]})).json()
    assert [n["id"] for n in listed] == [node["id"]]


# ---------------------------------------------------------------- links


@pytest.mark.parametrize(
    ("url", "metadata"),
    [
        ("https://www.youtube.com/watch?v=abc", {"kind": "video"}),
        ("https://youtu.be/abc", {"kind": "video"}),
        ("https://arxiv.org/abs/2410.12345v2", {"kind": "paper", "arxiv_id": "2410.12345"}),
        ("https://arxiv.org/pdf/2410.12345", {"kind": "paper", "arxiv_id": "2410.12345"}),
        ("https://arxiv.org/list/astro-ph/new", {"kind": "paper"}),
        ("https://example.org/paper.PDF", {"kind": "pdf"}),
        ("http://example.org/post", {"kind": "web"}),
    ],
)
async def test_link_kind_is_read_from_the_url(
    auth_client: AsyncClient, url: str, metadata: dict[str, Any]
) -> None:
    node = await make_node(auth_client, type="source", source_url=url)

    assert node["metadata"] == {"processed": False} | metadata
    assert node["title"] == url


async def test_changing_the_url_updates_the_kind(auth_client: AsyncClient) -> None:
    node = await make_node(auth_client, type="source", source_url="https://youtu.be/abc")

    response = await auth_client.patch(
        f"/api/nodes/{node['id']}", json={"source_url": "https://arxiv.org/abs/2401.00001"}
    )

    assert response.json()["metadata"] == {
        "processed": False,
        "kind": "paper",
        "arxiv_id": "2401.00001",
    }


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"type": "note"}, "A thought needs some text."),
        ({"type": "note", "body": "   "}, "A thought needs some text."),
        ({"type": "source"}, "A PDF needs a title, such as its file name."),
        (
            {"type": "source", "source_url": "example.com"},
            "A link needs a full web address starting with http:// or https://.",
        ),
        (
            {"type": "source", "source_url": "ftp://example.com/x"},
            "A link needs a full web address starting with http:// or https://.",
        ),
        (
            {"type": "idea", "body": "x", "source_url": "https://a.b"},
            "Only links have a source_url.",
        ),
        (
            {"type": "idea", "body": "x", "area_id": "00000000-0000-0000-0000-000000000000"},
            "Area 00000000-0000-0000-0000-000000000000 doesn't exist.",
        ),
    ],
)
async def test_invalid_captures(
    auth_client: AsyncClient, fields: dict[str, Any], message: str
) -> None:
    response = await capture(auth_client, **fields)

    assert response.status_code == 422
    assert response.json()["detail"] == message


@pytest.mark.parametrize("node_type", ["topic", "person", "goal", "journal_entry", "review"])
async def test_every_node_type_can_be_made(auth_client: AsyncClient, node_type: str) -> None:
    """Phase 2 (P2-06, D-072): every type; Phase 1 made captures only."""
    response = await capture(auth_client, type=node_type, body="Orbital mechanics")

    assert response.status_code == 201
    assert response.json()["type"] == node_type


async def test_journal_entries_are_private_unless_said_otherwise(auth_client: AsyncClient) -> None:
    entry = (await capture(auth_client, type="journal_entry", body="Tonight")).json()
    shared = (await capture(auth_client, type="journal_entry", body="x", private=False)).json()
    note = (await capture(auth_client, type="note", body="x")).json()

    assert (entry["private"], shared["private"], note["private"]) == (True, False, False)


async def test_an_unknown_type_is_refused(auth_client: AsyncClient) -> None:
    assert (await capture(auth_client, type="planet", body="x")).status_code == 422


async def test_topics_and_people_can_change_type_but_goals_cant(auth_client: AsyncClient) -> None:
    topic = await make_node(auth_client, type="topic", body="Plasma physics")
    goal = await make_node(auth_client, type="goal", body="Run 10 km")

    assert (
        await auth_client.patch(f"/api/nodes/{topic['id']}", json={"type": "note"})
    ).status_code == 200
    refused = await auth_client.patch(f"/api/nodes/{goal['id']}", json={"type": "idea"})
    assert refused.status_code == 422
    assert "keep theirs" in refused.json()["detail"]


@pytest.mark.parametrize(
    ("start", "patch"),
    [
        ({"type": "idea", "body": "x"}, {"type": "source"}),
        ({"type": "source", "source_url": "https://a.b"}, {"type": "note"}),
        ({"type": "source", "source_url": "https://a.b"}, {"source_url": None}),
        ({"type": "idea", "body": "x"}, {"title": None}),
    ],
)
async def test_invalid_edits(
    auth_client: AsyncClient, start: dict[str, Any], patch: dict[str, Any]
) -> None:
    node = await make_node(auth_client, **start)

    response = await auth_client.patch(f"/api/nodes/{node['id']}", json=patch)

    assert response.status_code == 422


# ---------------------------------------------------------------- listing and status


async def test_list_newest_first_and_by_type(auth_client: AsyncClient) -> None:
    first = await make_node(auth_client, type="idea", body="first")
    second = await make_node(auth_client, type="note", body="second")
    link = await make_node(auth_client, type="source", source_url="https://a.b")

    everything = [n["id"] for n in (await auth_client.get("/api/nodes")).json()]
    ideas = [n["id"] for n in (await auth_client.get("/api/nodes?type=idea")).json()]

    assert everything == [link["id"], second["id"], first["id"]]
    assert ideas == [first["id"]]


async def test_archived_nodes_are_listed_separately(auth_client: AsyncClient) -> None:
    node = await make_node(auth_client, type="note", body="old thought")
    await auth_client.patch(f"/api/nodes/{node['id']}", json={"status": "archived"})

    active = (await auth_client.get("/api/nodes")).json()
    archived = (await auth_client.get("/api/nodes?status=archived")).json()

    assert active == []
    assert [n["id"] for n in archived] == [node["id"]]


async def test_private_flag(auth_client: AsyncClient) -> None:
    node = await make_node(auth_client, type="note", body="just for me", private=True)

    assert node["private"] is True
