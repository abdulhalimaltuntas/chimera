import asyncio 
import sys 
import argparse 
from pathlib import Path 


sys .path .append (str (Path (__file__ ).resolve ().parent .parent /"server"))

from chimera .database import Database 

async def main ():
    parser =argparse .ArgumentParser (description ="Remove an agent from the database")
    parser .add_argument ("agent_id",help ="The ID of the agent to remove")
    args =parser .parse_args ()

    db_path =Path ("chimera.db").resolve ()
    if not db_path .exists ():

        db_path =Path ("../chimera.db").resolve ()
        if not db_path .exists ():
            print (f"Error: Database not found at {db_path }")
            sys .exit (1 )

    db =Database (db_path )
    await db .connect ()

    try :
        if await db .delete_agent (args .agent_id ):
            print (f"Successfully removed agent: {args .agent_id }")
        else :
            print (f"Agent not found: {args .agent_id }")
            sys .exit (1 )
    finally :
        await db .close ()

if __name__ =="__main__":
    asyncio .run (main ())
