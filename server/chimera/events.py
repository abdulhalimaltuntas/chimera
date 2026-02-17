from __future__ import annotations 

import asyncio 
import logging 
from typing import Any ,Callable ,Coroutine 

logger =logging .getLogger (__name__ )

EventHandler =Callable [[str ,dict [str ,Any ]],Coroutine [Any ,Any ,None ]]


class EventBus :
    def __init__ (self )->None :
        self ._subscribers :dict [str ,list [EventHandler ]]={}

    def subscribe (self ,event_type :str ,handler :EventHandler )->None :
        if event_type not in self ._subscribers :
            self ._subscribers [event_type ]=[]
        self ._subscribers [event_type ].append (handler )

    async def publish (self ,event_type :str ,data :dict [str ,Any ])->None :
        if event_type in self ._subscribers :
            for handler in self ._subscribers [event_type ]:
                try :
                    await handler (event_type ,data )
                except Exception :
                    logger .exception (f"Error handling event {event_type }")

    def subscribe_all (self ,handler :EventHandler )->None :
        self .subscribe ("*",handler )

    async def publish_all (self ,event_type :str ,data :dict [str ,Any ])->None :
        await self .publish (event_type ,data )
        await self .publish ("*",data )
