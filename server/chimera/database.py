from __future__ import annotations 

import enum 
import time 
from dataclasses import dataclass ,field 
from pathlib import Path 
from typing import Optional 

import aiosqlite 

DB_PATH =Path (__file__ ).resolve ().parent .parent .parent /"chimera.db"


class TaskStatus (str ,enum .Enum ):
    PENDING ="PENDING"
    DISPATCHED ="DISPATCHED"
    ACKED ="ACKED"
    RUNNING ="RUNNING"
    COMPLETED ="COMPLETED"
    FAILED ="FAILED"
    TIMED_OUT ="TIMED_OUT"
    DEAD_LETTER ="DEAD_LETTER"


@dataclass 
class AgentRecord :
    id :str 
    hostname :str 
    ip :str 
    os :str ="unknown"
    first_seen :float =field (default_factory =time .time )
    last_seen :float =field (default_factory =time .time )

    @property 
    def is_online (self )->bool :
        return (time .time ()-self .last_seen )<30.0 

    @property 
    def is_new (self )->bool :
        return (time .time ()-self .first_seen )<10.0 


@dataclass 
class CommandRecord :
    id :int 
    agent_id :str 
    command :str 
    status :TaskStatus 
    created :float 
    idempotency_key :Optional [str ]=None 
    dispatched_at :Optional [float ]=None 
    lease_expires :Optional [float ]=None 
    completed_at :Optional [float ]=None 
    attempt_count :int =0 
    output :Optional [str ]=None 


class Database :
    def __init__ (self ,path :Path =DB_PATH )->None :
        self ._path =path 
        self ._db :Optional [aiosqlite .Connection ]=None 

    async def connect (self )->None :
        self ._db =await aiosqlite .connect (str (self ._path ))
        self ._db .row_factory =aiosqlite .Row 
        await self ._db .execute ("PRAGMA journal_mode=WAL")
        await self ._db .execute ("PRAGMA synchronous=NORMAL")
        await self ._db .execute ("PRAGMA cache_size=-64000")
        await self ._db .execute ("PRAGMA foreign_keys=ON")
        await self ._db .execute ("PRAGMA busy_timeout=5000")

        await self ._migrate ()

    async def _migrate (self )->None :
        assert self ._db is not None 
        await self ._db .execute (
        "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY, applied_at REAL)"
        )

        async with self ._db .execute ("SELECT MAX(version) FROM schema_version")as cursor :
            row =await cursor .fetchone ()
            current_version =row [0 ]if row and row [0 ]is not None else 0 

        migrations_dir =Path (__file__ ).resolve ().parent /"migrations"
        if not migrations_dir .exists ():
            return 

        migration_files =sorted (migrations_dir .glob ("*.sql"))

        for file_path in migration_files :
            try :
                version =int (file_path .name .split ("_")[0 ])
            except ValueError :
                continue 

            if version >current_version :
                print (f"Applying migration {file_path .name }...")
                sql =file_path .read_text ()
                await self ._db .executescript (sql )
                await self ._db .execute (
                "INSERT INTO schema_version (version, applied_at) VALUES (?, ?)",
                (version ,time .time ())
                )
                await self ._db .commit ()

    async def close (self )->None :
        if self ._db :
            await self ._db .close ()

    async def register_agent (
    self ,
    agent_id :str ,
    hostname :str ,
    ip :str ,
    os_info :str ="unknown",
    )->AgentRecord :
        assert self ._db is not None 
        now =time .time ()
        await self ._db .execute (
        """
            INSERT INTO agents (id, hostname, ip, os, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                hostname  = excluded.hostname,
                ip        = excluded.ip,
                os        = excluded.os,
                last_seen = excluded.last_seen
            """,
        (agent_id ,hostname ,ip ,os_info ,now ,now ),
        )
        await self ._db .commit ()
        return AgentRecord (
        id =agent_id ,
        hostname =hostname ,
        ip =ip ,
        os =os_info ,
        first_seen =now ,
        last_seen =now ,
        )

    async def delete_agent (self ,agent_id :str )->bool :
        assert self ._db is not None 

        await self ._db .execute ("DELETE FROM command_queue WHERE agent_id = ?",(agent_id ,))
        cursor =await self ._db .execute ("DELETE FROM agents WHERE id = ?",(agent_id ,))
        await self ._db .commit ()
        return cursor .rowcount >0 

    async def update_heartbeat (self ,agent_id :str )->None :
        assert self ._db is not None 
        await self ._db .execute (
        "UPDATE agents SET last_seen = ? WHERE id = ?",
        (time .time (),agent_id ),
        )
        await self ._db .commit ()

    async def get_agent (self ,agent_id :str )->Optional [AgentRecord ]:
        assert self ._db is not None 
        async with self ._db .execute (
        "SELECT * FROM agents WHERE id = ?",(agent_id ,)
        )as cursor :
            row =await cursor .fetchone ()
            if row is None :
                return None 
            return AgentRecord (**dict (row ))

    async def get_all_agents (self )->list [AgentRecord ]:
        assert self ._db is not None 
        async with self ._db .execute (
        "SELECT * FROM agents ORDER BY last_seen DESC"
        )as cursor :
            rows =await cursor .fetchall ()
            return [AgentRecord (**dict (r ))for r in rows ]

    async def enqueue_command (
    self ,
    agent_id :str ,
    command :str ,
    idempotency_key :Optional [str ]=None ,
    )->int :
        assert self ._db is not None 
        cursor =await self ._db .execute (
        """INSERT INTO command_queue (agent_id, command, idempotency_key, status, created)
            VALUES (?, ?, ?, ?, ?)""",
        (agent_id ,command ,idempotency_key ,TaskStatus .PENDING .value ,time .time ()),
        )
        await self ._db .commit ()
        return cursor .lastrowid 

    async def lease_command (
    self ,
    agent_id :str ,
    lease_duration_s :int =30 ,
    )->Optional [tuple [int ,str ]]:
        assert self ._db is not None 
        now =time .time ()

        await self ._db .execute (
        """UPDATE command_queue SET status = ?, lease_expires = NULL
            WHERE status = ? AND lease_expires IS NOT NULL AND lease_expires < ?""",
        (TaskStatus .PENDING .value ,TaskStatus .DISPATCHED .value ,now ),
        )

        async with self ._db .execute (
        """SELECT id, command FROM command_queue
            WHERE agent_id = ? AND status = ?
            ORDER BY created ASC LIMIT 1""",
        (agent_id ,TaskStatus .PENDING .value ),
        )as cursor :
            row =await cursor .fetchone ()
            if row is None :
                await self ._db .commit ()
                return None 
            cmd_id ,command =row ["id"],row ["command"]

        lease_expires =now +lease_duration_s 
        await self ._db .execute (
        """UPDATE command_queue
            SET status = ?, dispatched_at = ?, lease_expires = ?, attempt_count = attempt_count + 1
            WHERE id = ? AND status = ?""",
        (TaskStatus .DISPATCHED .value ,now ,lease_expires ,cmd_id ,TaskStatus .PENDING .value ),
        )
        await self ._db .commit ()
        return (cmd_id ,command )

    async def ack_command (self ,cmd_id :int )->bool :
        assert self ._db is not None 
        cursor =await self ._db .execute (
        "UPDATE command_queue SET status = ? WHERE id = ? AND status = ?",
        (TaskStatus .ACKED .value ,cmd_id ,TaskStatus .DISPATCHED .value ),
        )
        await self ._db .commit ()
        return cursor .rowcount >0 

    async def start_command (self ,cmd_id :int )->bool :
        assert self ._db is not None 
        cursor =await self ._db .execute (
        "UPDATE command_queue SET status = ? WHERE id = ? AND status = ?",
        (TaskStatus .RUNNING .value ,cmd_id ,TaskStatus .ACKED .value ),
        )
        await self ._db .commit ()
        return cursor .rowcount >0 

    async def complete_command (self ,cmd_id :int ,output :str )->None :
        assert self ._db is not None 
        await self ._db .execute (
        "UPDATE command_queue SET status = ?, completed_at = ?, output = ? WHERE id = ?",
        (TaskStatus .COMPLETED .value ,time .time (),output ,cmd_id ),
        )
        await self ._db .commit ()

    async def fail_command (self ,cmd_id :int ,error :str ,max_attempts :int =3 )->None :
        assert self ._db is not None 
        async with self ._db .execute (
        "SELECT attempt_count FROM command_queue WHERE id = ?",(cmd_id ,)
        )as cursor :
            row =await cursor .fetchone ()
            if row is None :
                return 
            attempts =row ["attempt_count"]

        if attempts >=max_attempts :
            new_status =TaskStatus .DEAD_LETTER .value 
        else :
            new_status =TaskStatus .PENDING .value 

        await self ._db .execute (
        "UPDATE command_queue SET status = ?, output = ? WHERE id = ?",
        (new_status ,error ,cmd_id ),
        )
        await self ._db .commit ()

    async def expire_leases (self )->int :
        assert self ._db is not None 
        now =time .time ()
        cursor =await self ._db .execute (
        """UPDATE command_queue SET status = ?
            WHERE status = ? AND lease_expires IS NOT NULL AND lease_expires < ?""",
        (TaskStatus .PENDING .value ,TaskStatus .DISPATCHED .value ,now ),
        )
        await self ._db .commit ()
        return cursor .rowcount 

    async def pop_command (self ,agent_id :str )->Optional [tuple [int ,str ]]:
        return await self .lease_command (agent_id )

    async def get_queue_depth (self ,agent_id :Optional [str ]=None )->int :
        assert self ._db is not None 
        if agent_id :
            async with self ._db .execute (
            "SELECT COUNT(*) as cnt FROM command_queue WHERE agent_id = ? AND status IN (?, ?, ?)",
            (agent_id ,TaskStatus .PENDING .value ,TaskStatus .DISPATCHED .value ,TaskStatus .RUNNING .value ),
            )as cursor :
                row =await cursor .fetchone ()
                return row ["cnt"]if row else 0 
        async with self ._db .execute (
        "SELECT COUNT(*) as cnt FROM command_queue WHERE status IN (?, ?, ?)",
        (TaskStatus .PENDING .value ,TaskStatus .DISPATCHED .value ,TaskStatus .RUNNING .value ),
        )as cursor :
            row =await cursor .fetchone ()
            return row ["cnt"]if row else 0 

    async def get_dead_letters (self ,agent_id :Optional [str ]=None )->list [CommandRecord ]:
        assert self ._db is not None 
        if agent_id :
            query ="SELECT * FROM command_queue WHERE agent_id = ? AND status = ? ORDER BY created ASC"
            params :tuple =(agent_id ,TaskStatus .DEAD_LETTER .value )
        else :
            query ="SELECT * FROM command_queue WHERE status = ? ORDER BY created ASC"
            params =(TaskStatus .DEAD_LETTER .value ,)
        async with self ._db .execute (query ,params )as cursor :
            rows =await cursor .fetchall ()
            return [
            CommandRecord (
            id =r ["id"],
            agent_id =r ["agent_id"],
            command =r ["command"],
            status =TaskStatus (r ["status"]),
            created =r ["created"],
            idempotency_key =r ["idempotency_key"],
            dispatched_at =r ["dispatched_at"],
            lease_expires =r ["lease_expires"],
            completed_at =r ["completed_at"],
            attempt_count =r ["attempt_count"],
            output =r ["output"],
            )
            for r in rows 
            ]
