from __future__ import annotations 

import logging 
import ssl 
from typing import Awaitable ,Callable 

from aiohttp import web 

from chimera .database import Database 

logger =logging .getLogger ("chimera.auth")

Handler =Callable [[web .Request ],Awaitable [web .StreamResponse ]]


def get_peer_cert_cn (request :web .Request )->str |None :
    """Extracts the Common Name (CN) from the client certificate."""
    transport =request .transport 
    if not transport :
        return None 

    peercert =transport .get_extra_info ("peercert")
    if not peercert :
        return None 

    for sub in peercert .get ("subject",()):
        for key ,value in sub :
            if key =="commonName":
                return value 
    return None 


def audit_middleware ()->web .middleware :
    @web .middleware 
    async def middleware (request :web .Request ,handler :Handler )->web .StreamResponse :
        cn =get_peer_cert_cn (request )or "unknown"


        logger .info (
        "AUDIT request client_cn=%s method=%s path=%s client_ip=%s",
        cn ,request .method ,request .path ,request .remote 
        )

        try :
            response =await handler (request )

            logger .info (
            "AUDIT response client_cn=%s method=%s path=%s status=%d",
            cn ,request .method ,request .path ,response .status 
            )
            return response 
        except web .HTTPException as exc :
            logger .warning (
            "AUDIT response client_cn=%s method=%s path=%s status=%d error=%s",
            cn ,request .method ,request .path ,exc .status ,exc .reason 
            )
            raise 
        except Exception :
            logger .exception (
            "AUDIT error client_cn=%s method=%s path=%s",
            cn ,request .method ,request .path 
            )
            raise 

    return middleware 



class AccessControlMiddleware :
    def __init__ (self ,db :Database )->None :
        self ._db =db 

    def middleware (self )->Callable [[web .Request ,Handler ],Awaitable [web .StreamResponse ]]:
        @web .middleware 
        async def _middleware (request :web .Request ,handler :Handler )->web .StreamResponse :






            parts =request .path .split ("/")



            target_agent_id =None 
            if len (parts )>=3 :
                if parts [1 ]in ("task","result"):
                    target_agent_id =parts [2 ]

            if target_agent_id :
                cn =get_peer_cert_cn (request )
                if not cn :
                     logger .error ("ACCESS_DENIED: No client certificate CN (path=%s)",request .path )
                     return web .Response (status =401 ,text ="Certificate Required")


                if cn !=target_agent_id :
                    logger .warning (
                    "ACCESS_DENIED: Identity Mismatch. CN=%s tried to access AgentID=%s",
                    cn ,target_agent_id 
                    )
                    return web .Response (status =403 ,text ="Identity Mismatch")

            return await handler (request )

        return _middleware 

