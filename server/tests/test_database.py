"""Tests for the async SQLite database layer."""

import asyncio 
import pytest 
import pytest_asyncio 
from pathlib import Path 

from chimera .database import Database ,AgentRecord 


@pytest_asyncio .fixture 
async def db (tmp_path ):
    d =Database (path =tmp_path /"test.db")
    await d .connect ()
    yield d 
    await d .close ()


@pytest .mark .asyncio 
async def test_register_agent (db ):
    agent =await db .register_agent ("id-001","host1","10.0.0.1","linux")
    assert agent .id =="id-001"
    assert agent .hostname =="host1"
    assert agent .ip =="10.0.0.1"
    assert agent .os =="linux"


@pytest .mark .asyncio 
async def test_get_agent (db ):
    await db .register_agent ("id-002","host2","10.0.0.2")
    agent =await db .get_agent ("id-002")
    assert agent is not None 
    assert agent .hostname =="host2"


@pytest .mark .asyncio 
async def test_get_missing_agent (db ):
    agent =await db .get_agent ("nonexistent")
    assert agent is None 


@pytest .mark .asyncio 
async def test_get_all_agents (db ):
    await db .register_agent ("a1","h1","1.1.1.1")
    await db .register_agent ("a2","h2","2.2.2.2")
    agents =await db .get_all_agents ()
    assert len (agents )==2 


@pytest .mark .asyncio 
async def test_upsert (db ):
    await db .register_agent ("id-003","old-host","10.0.0.3")
    await db .register_agent ("id-003","new-host","10.0.0.4")
    agent =await db .get_agent ("id-003")
    assert agent is not None 
    assert agent .hostname =="new-host"
    assert agent .ip =="10.0.0.4"


@pytest .mark .asyncio 
async def test_heartbeat (db ):
    agent =await db .register_agent ("id-004","host4","10.0.0.4")
    old_seen =agent .last_seen 
    await asyncio .sleep (0.05 )
    await db .update_heartbeat ("id-004")
    updated =await db .get_agent ("id-004")
    assert updated is not None 
    assert updated .last_seen >old_seen 


@pytest .mark .asyncio 
async def test_command_queue (db ):
    await db .register_agent ("id-005","host5","10.0.0.5")
    cmd_id =await db .enqueue_command ("id-005","whoami")
    assert cmd_id is not None 

    result =await db .pop_command ("id-005")
    assert result is not None 
    assert result [1 ]=="whoami"

    await db .complete_command (result [0 ],"root")


@pytest .mark .asyncio 
async def test_empty_queue (db ):
    await db .register_agent ("id-006","host6","10.0.0.6")
    result =await db .pop_command ("id-006")
    assert result is None 
