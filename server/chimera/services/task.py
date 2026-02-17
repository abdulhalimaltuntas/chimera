from __future__ import annotations 

import logging 
from typing import Any ,Optional 

from chimera .events import EventBus 
from chimera .database import Database 

logger =logging .getLogger (__name__ )


class TaskService :
    def __init__ (self ,db :Database ,bus :EventBus )->None :
        self ._db =db 
        self ._bus =bus 

    async def lease_task (self ,agent_id :str )->Optional [tuple [int ,str ]]:
        await self ._db .update_heartbeat (agent_id )
        cmd =await self ._db .pop_command (agent_id )

        if cmd :
            cmd_id ,command =cmd 
            await self ._bus .publish ("task.sent",{
            "agent_id":agent_id ,
            "cmd_id":cmd_id ,
            "command":command ,
            })
            return cmd 

        return None 

    async def ack_task (self ,agent_id :str ,cmd_id :int )->None :
        success =await self ._db .ack_command (cmd_id )
        if success :
             await self ._db .update_heartbeat (agent_id )
             await self ._bus .publish ("task.acked",{
             "agent_id":agent_id ,
             "cmd_id":cmd_id ,
             })

    async def start_task (self ,agent_id :str ,cmd_id :int )->None :
        success =await self ._db .start_command (cmd_id )
        if success :
             await self ._db .update_heartbeat (agent_id )
             await self ._bus .publish ("task.started",{
             "agent_id":agent_id ,
             "cmd_id":cmd_id ,
             })

    async def submit_result (self ,agent_id :str ,cmd_id :int ,output :str )->None :
        await self ._db .complete_command (cmd_id ,output )
        await self ._db .update_heartbeat (agent_id )

        await self ._bus .publish ("task.result",{
        "agent_id":agent_id ,
        "cmd_id":cmd_id ,
        "output":output ,
        "output_len":len (output ),
        })

    async def queue_depth (self )->int :
        return await self ._db .get_queue_depth ()
