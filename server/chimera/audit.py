from __future__ import annotations 

import hashlib 
import json 
import logging 
import time 
from dataclasses import dataclass 
from typing import Any 

from .database import Database 

logger =logging .getLogger (__name__ )


@dataclass 
class AuditRecord :
    id :int 
    timestamp :float 
    event_type :str 
    agent_id :str 
    data :str 
    prev_hash :str 
    curr_hash :str 


class AuditLogger :
    def __init__ (self ,db :Database )->None :
        self ._db =db 

    async def _get_last_hash (self )->str :
        genesis_hash ="0"*64 

        async with self ._db ._db .execute (
        "SELECT curr_hash FROM audit_log ORDER BY id DESC LIMIT 1"
        )as cursor :
            row =await cursor .fetchone ()
            if row :
                return row ["curr_hash"]
        return genesis_hash 

    def _compute_hash (self ,prev_hash :str ,timestamp :float ,event_type :str ,agent_id :str ,data :str )->str :
        payload =f"{prev_hash }|{timestamp }|{event_type }|{agent_id }|{data }"
        return hashlib .sha256 (payload .encode ()).hexdigest ()

    async def log_event (self ,event_type :str ,agent_id :str ,data :dict [str ,Any ]|str )->None :
        if not self ._db ._db :
            logger .error ("AuditLogger: Database not connected")
            return 

        timestamp =time .time ()
        json_data =json .dumps (data ,sort_keys =True )if isinstance (data ,dict )else str (data )

        prev_hash =await self ._get_last_hash ()
        curr_hash =self ._compute_hash (prev_hash ,timestamp ,event_type ,agent_id ,json_data )

        await self ._db ._db .execute (
        """
            INSERT INTO audit_log (timestamp, event_type, agent_id, data, prev_hash, curr_hash)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
        (timestamp ,event_type ,agent_id ,json_data ,prev_hash ,curr_hash ),
        )
        await self ._db ._db .commit ()
        logger .info (f"AUDIT [{event_type }] Agent:{agent_id } Hash:{curr_hash [:8 ]}...")

    async def verify_integrity (self )->bool :
        if not self ._db ._db :
            return False 

        logger .info ("Starting audit log integrity check...")
        valid =True 
        prev_hash ="0"*64 
        count =0 

        async with self ._db ._db .execute ("SELECT * FROM audit_log ORDER BY id ASC")as cursor :
            async for row in cursor :
                count +=1 
                curr_hash =row ["curr_hash"]
                calculated_hash =self ._compute_hash (
                prev_hash ,
                row ["timestamp"],
                row ["event_type"],
                row ["agent_id"],
                row ["data"]
                )

                if curr_hash !=calculated_hash :
                    logger .error (f"Integrity failure at ID {row ['id']}: Expected {calculated_hash }, got {curr_hash }")
                    valid =False 

                prev_hash =curr_hash 

        if valid :
            logger .info (f"Audit log integrity verified ({count } records)")
        else :
            logger .error ("Audit log integrity check FAILED")

        return valid 
