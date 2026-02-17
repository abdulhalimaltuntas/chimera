import asyncio 
import sys 
import time 
from pathlib import Path 


sys .path .append (str (Path (__file__ ).resolve ().parent /"server"))

from chimera .database import Database 

async def main ():
    db_path =Path ("chimera.db").resolve ()
    if not db_path .exists ():
        print (f"Error: Database not found at {db_path }")
        sys .exit (1 )

    db =Database (db_path )
    await db .connect ()

    try :
        agents =await db .get_all_agents ()

        print (f"{'Agent ID':<15} {'IP Address':<15} {'Hostname':<20} {'OS':<10} {'Status':<10} {'Last Seen'}")
        print ("-"*90 )

        if not agents :
            print ("No agents registered.")
            return 

        for agent in agents :
            status ="Online"if agent .is_online else "Offline"
            last_seen_str =time .strftime ('%Y-%m-%d %H:%M:%S',time .localtime (agent .last_seen ))


            status_display =f"\033[32m{status }\033[0m"if status =="Online"else f"\033[31m{status }\033[0m"

            print (f"{agent .id :<15} {agent .ip :<15} {agent .hostname :<20} {agent .os :<10} {status_display :<19} {last_seen_str }")

    finally :
        await db .close ()

if __name__ =="__main__":
    asyncio .run (main ())
