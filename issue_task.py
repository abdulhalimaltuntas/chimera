import asyncio 
import argparse 
import sys 
from pathlib import Path 
from chimera .database import Database 

async def main ():
    parser =argparse .ArgumentParser (description ="Issue a command to an agent")
    parser .add_argument ("agent_id",help ="Target Agent ID")
    parser .add_argument ("command",help ="Command to execute (e.g. 'whoami')")
    args =parser .parse_args ()

    db_path =Path ("chimera.db")
    if not db_path .exists ():
        print (f"Error: Database not found at {db_path }")
        sys .exit (1 )

    db =Database (db_path )
    await db .connect ()

    try :

        agent =await db .get_agent (args .agent_id )
        if not agent :
            print (f"Warning: Agent '{args .agent_id }' not found in DB. Command will be queued anyway.")

        row_id =await db .enqueue_command (args .agent_id ,args .command )
        print (f"Command queued successfully! Task ID: {row_id }")
        print (f"Agent {args .agent_id } should pick it up on next beacon.")

    finally :
        await db .close ()

if __name__ =="__main__":
    asyncio .run (main ())
