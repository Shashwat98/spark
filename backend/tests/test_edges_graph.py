"""The edges API and the local graph (P2-06, SCREENS §4.2, D-066, D-072)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import AsyncClient

from app.db import get_sessionmaker
from app.models import Edge
from tests.api import new_id

NOW = datetime.now(UTC)


async def node(client: AsyncClient, title: str, **fields: Any) -> str:
    body = {"id": new_id(), "type": "note", "title": title, "body": title} | fields
    response = await client.post("/api/nodes", json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


async def link(client: AsyncClient, src: str, dst: str, **fields: Any) -> dict[str, Any]:
    body = {"id": new_id(), "src": src, "dst": dst} | fields
    response = await client.post("/api/edges", json=body)
    assert response.status_code == 201, response.text
    return dict(response.json())


async def suggest(src: str, dst: str, score: float = 0.8, **fields: Any) -> str:
    """A link suggestion as the laptop writes it (P2-11)."""
    edge_id = uuid.uuid4()
    values: dict[str, Any] = {
        "id": edge_id,
        "src": uuid.UUID(src),
        "dst": uuid.UUID(dst),
        "type": "relates_to",
        "status": "suggested",
        "reason": "Both are about light pressure.",
        "score": score,
        "expires_at": NOW + timedelta(days=30),
        "created_at": NOW,
        "updated_at": NOW,
        "origin_device": "laptop",
    }
    async with get_sessionmaker()() as session, session.begin():
        session.add(Edge(**(values | fields)))
    return str(edge_id)


async def local(client: AsyncClient, node_id: str, **params: Any) -> dict[str, Any]:
    response = await client.get(f"/api/graph/local/{node_id}", params=params)
    assert response.status_code == 200, response.text
    return dict(response.json())


def titles(nodes: list[dict[str, Any]]) -> list[str]:
    return [n["title"] for n in nodes]


# ---------------------------------------------------------------- edges


async def test_link_list_and_unlink(auth_client: AsyncClient) -> None:
    a, b = await node(auth_client, "Sails"), await node(auth_client, "Lasers")
    edge = await link(auth_client, a, b)

    assert edge["status"] == "manual" and edge["type"] == "relates_to"
    listed = (await auth_client.get("/api/edges", params={"node_id": b})).json()
    assert [e["id"] for e in listed] == [edge["id"]]

    assert (await auth_client.delete(f"/api/edges/{edge['id']}")).status_code == 204
    assert (await auth_client.get("/api/edges", params={"node_id": b})).json() == []


async def test_keep_and_dismiss_and_undo(auth_client: AsyncClient) -> None:
    a = await node(auth_client, "Sails")
    b = await node(auth_client, "Lasers")
    c = await node(auth_client, "Mirrors")
    keep_me, drop_me = await suggest(a, b), await suggest(a, c)

    kept = (await auth_client.post(f"/api/edges/{keep_me}/keep")).json()
    dismissed = (await auth_client.post(f"/api/edges/{drop_me}/dismiss")).json()
    assert (kept["status"], dismissed["status"]) == ("kept", "dismissed")
    assert kept["reason"] == "Both are about light pressure."

    undo = await auth_client.patch(f"/api/edges/{keep_me}", json={"status": "suggested"})
    assert undo.json()["status"] == "suggested"
    again = await auth_client.post(f"/api/edges/{drop_me}/dismiss")
    assert again.status_code == 200 and again.json()["status"] == "dismissed"


async def test_a_manual_link_cant_be_kept_or_turned_into_a_suggestion(
    auth_client: AsyncClient,
) -> None:
    a, b = await node(auth_client, "Sails"), await node(auth_client, "Lasers")
    edge = await link(auth_client, a, b)

    keep = await auth_client.post(f"/api/edges/{edge['id']}/keep")
    back = await auth_client.patch(f"/api/edges/{edge['id']}", json={"status": "suggested"})

    assert (keep.status_code, back.status_code) == (422, 422)


async def test_links_need_two_live_nodes(auth_client: AsyncClient) -> None:
    a = await node(auth_client, "Sails")
    gone = await node(auth_client, "Gone")
    await auth_client.delete(f"/api/nodes/{gone}")

    to_self = await auth_client.post("/api/edges", json={"id": new_id(), "src": a, "dst": a})
    to_gone = await auth_client.post("/api/edges", json={"id": new_id(), "src": a, "dst": gone})

    assert to_self.json()["detail"] == "A note can't link to itself."
    assert to_gone.status_code == 422


# ---------------------------------------------------------------- the local graph


async def test_one_hop_around_a_node(auth_client: AsyncClient) -> None:
    center = await node(auth_client, "Sails")
    a, b = await node(auth_client, "Lasers"), await node(auth_client, "Mirrors")
    await link(auth_client, center, a)
    await link(auth_client, b, center)  # either direction counts

    graph = await local(auth_client, center)

    assert graph["center"]["title"] == "Sails"
    assert sorted(titles(graph["first"])) == ["Lasers", "Mirrors"]
    assert (graph["more"], graph["second"], graph["suggested"]) == (0, [], [])
    assert len(graph["edges"]) == 2


async def test_at_most_12_labelled_neighbours_then_more(auth_client: AsyncClient) -> None:
    center = await node(auth_client, "Hub")
    for i in range(15):
        await link(auth_client, center, await node(auth_client, f"N{i:02d}"))

    graph = await local(auth_client, center)

    assert len(graph["first"]) == 12
    assert graph["more"] == 3
    assert titles(graph["first"])[0] == "N14"  # most recent first
    assert len(graph["edges"]) == 12  # no edges to nodes that aren't shown


async def test_suggestions_come_first_best_score_first_at_most_three(
    auth_client: AsyncClient,
) -> None:
    center = await node(auth_client, "Idea")
    await link(auth_client, center, await node(auth_client, "Linked"))
    for i, score in enumerate([0.5, 0.9, 0.7, 0.6]):
        await suggest(center, await node(auth_client, f"S{i}"), score=score)

    graph = await local(auth_client, center)

    assert titles(graph["first"]) == ["S1", "S2", "S3", "Linked", "S0"]
    assert [n["title"] for n in graph["first"] if n["id"] in graph["suggested"]] == [
        "S1",
        "S2",
        "S3",
        "S0",
    ]


async def test_kept_links_rank_before_other_links(auth_client: AsyncClient) -> None:
    center = await node(auth_client, "Idea")
    kept = await node(auth_client, "Kept")
    edge = await suggest(center, kept)
    await auth_client.post(f"/api/edges/{edge}/keep")
    await link(auth_client, center, await node(auth_client, "Newer manual"))

    graph = await local(auth_client, center)

    assert titles(graph["first"]) == ["Kept", "Newer manual"]


async def test_dismissed_expired_archived_and_deleted_are_hidden(auth_client: AsyncClient) -> None:
    center = await node(auth_client, "Idea")
    dismissed = await suggest(center, await node(auth_client, "Dismissed"))
    await auth_client.post(f"/api/edges/{dismissed}/dismiss")
    await suggest(center, await node(auth_client, "Expired"), expires_at=NOW - timedelta(days=1))
    archived = await node(auth_client, "Archived")
    await link(auth_client, center, archived)
    await auth_client.patch(f"/api/nodes/{archived}", json={"status": "archived"})
    deleted = await node(auth_client, "Deleted")
    await link(auth_client, center, deleted)
    await auth_client.delete(f"/api/nodes/{deleted}")
    await link(auth_client, center, await node(auth_client, "Visible"))

    graph = await local(auth_client, center)

    assert titles(graph["first"]) == ["Visible"]


async def test_two_hops_reach_through_labelled_neighbours(auth_client: AsyncClient) -> None:
    center = await node(auth_client, "Idea")
    near = await node(auth_client, "Near")
    far = await node(auth_client, "Far")
    also_near = await node(auth_client, "Also near")
    await link(auth_client, center, near)
    await link(auth_client, center, also_near)
    await link(auth_client, near, far)
    await link(auth_client, also_near, far)
    await link(auth_client, near, also_near)  # 1-hop to 1-hop: not a 2-hop node

    one = await local(auth_client, center)
    two = await local(auth_client, center, hops=2)

    assert one["second"] == []
    [second] = two["second"]
    assert second["title"] == "Far"
    assert sorted(second["via"]) == sorted([near, also_near])
    assert len(two["edges"]) == 5


async def test_at_most_16_second_hop_nodes(auth_client: AsyncClient) -> None:
    center = await node(auth_client, "Idea")
    near = await node(auth_client, "Near")
    await link(auth_client, center, near)
    for i in range(20):
        await link(auth_client, near, await node(auth_client, f"F{i:02d}"))

    graph = await local(auth_client, center, hops=2)

    assert len(graph["second"]) == 16
    assert titles(graph["second"])[0] == "F19"


async def test_suggestions_dont_lead_to_second_hops(auth_client: AsyncClient) -> None:
    center = await node(auth_client, "Idea")
    paper = await node(auth_client, "Paper")
    await suggest(center, paper)
    await link(auth_client, paper, await node(auth_client, "Paper's friend"))

    graph = await local(auth_client, center, hops=2)

    assert titles(graph["first"]) == ["Paper"] and graph["second"] == []


async def test_filters_apply_to_both_hops_but_never_hide_the_center(
    auth_client: AsyncClient,
) -> None:
    center = await node(auth_client, "Idea", type="idea")
    note_near = await node(auth_client, "A note")
    idea_near = await node(auth_client, "An idea", type="idea")
    idea_far = await node(auth_client, "Far idea", type="idea")
    await link(auth_client, center, note_near)
    await link(auth_client, center, idea_near)
    await link(auth_client, idea_near, idea_far)

    ideas = await local(auth_client, center, hops=2, types=["idea"])
    notes = await local(auth_client, center, types=["note"])

    assert titles(ideas["first"]) == ["An idea"] and titles(ideas["second"]) == ["Far idea"]
    assert notes["center"]["title"] == "Idea" and titles(notes["first"]) == ["A note"]


async def test_mentions_show_in_the_graph(auth_client: AsyncClient) -> None:
    sails = await node(auth_client, "Solar sails")
    idea = await node(auth_client, "Idea", body="Uses [[Solar sails]]")

    graph = await local(auth_client, sails)

    assert titles(graph["first"]) == ["Idea"]
    assert graph["edges"][0]["type"] == "mentions"
    _ = idea


async def test_the_graph_of_a_missing_node_is_404(auth_client: AsyncClient) -> None:
    assert (await auth_client.get(f"/api/graph/local/{new_id()}")).status_code == 404
