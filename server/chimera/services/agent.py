from __future__ import annotations 

import logging 
from typing import Any 

from chimera .events import EventBus 
from chimera .database import Database ,AgentRecord 

logger =logging .getLogger (__name__ )


class AgentService :
    def __init__ (self ,db :Database ,bus :EventBus )->None :
        self ._db =db 
        self ._bus =bus 

    async def register (self ,agent_id :str ,hostname :str ,ip :str ,os_info :str )->bool :
        """Register a new agent or update existing one. Returns True if new."""
        existing =await self ._db .get_agent (agent_id )
        await self ._db .register_agent (agent_id ,hostname ,ip ,os_info )

        event_data ={
        "agent_id":agent_id ,
        "hostname":hostname ,
        "ip":ip ,
        "os":os_info ,
        }

        if existing is None :
            await self ._bus .publish ("agent.created",event_data )
            return True 
        else :
            await self ._bus .publish ("agent.heartbeat",{"agent_id":agent_id })
            return False 

    async def get_all (self )->list [AgentRecord ]:
        return await self ._db .get_all_agents ()
