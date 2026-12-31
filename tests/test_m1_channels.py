from rooms import channels
from tests.conftest import seed_world


def _add(conn, agent_id, room, seed):
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        (agent_id, "player", room, "stub", seed),
    )
    conn.commit()


def test_say_stays_in_room(conn) -> None:
    seed_world(conn)
    _add(conn, "agent:a", "room:studio", 1)
    _add(conn, "agent:b", "room:studio", 2)
    _add(conn, "agent:c", "room:wheelhouse", 3)
    channels.post(conn, "say", "agent:a", "hello studio", tick=1)
    channels.deliver_messages(conn, 1)
    inbox_b = channels.inbox_for(conn, "agent:b")
    inbox_c = channels.inbox_for(conn, "agent:c")
    assert len(inbox_b) == 1
    assert inbox_b[0]["body"] == "hello studio"
    assert inbox_c == []


def test_gossip_reaches_other_room(conn) -> None:
    seed_world(conn)
    _add(conn, "agent:a", "room:studio", 1)
    _add(conn, "agent:c", "room:wheelhouse", 3)
    channels.post(conn, "gossip", "agent:a", "heard this", tick=1)
    channels.deliver_messages(conn, 1)
    assert len(channels.inbox_for(conn, "agent:c")) == 1


def test_pray_goes_to_worldwright(conn) -> None:
    seed_world(conn)
    _add(conn, "agent:a", "room:studio", 1)
    conn.execute(
        "INSERT INTO agents(id, role, room_id, model, seed, created_tick) VALUES (?,?,?,?,?,0)",
        ("agent:worldwright", "worldwright", "room:wheelhouse", "stub", 9),
    )
    conn.commit()
    channels.post(conn, "pray", "agent:a", "need a chair", tick=1)
    channels.deliver_messages(conn, 1)
    assert len(channels.inbox_for(conn, "agent:worldwright")) == 1
    assert channels.inbox_for(conn, "agent:a") == []
