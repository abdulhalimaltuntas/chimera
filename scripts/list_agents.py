import asyncio 
import sys 
import time 
from pathlib import Path 


sys .path .append (str (Path (__file__ ).resolve ().parent .parent /"server"))

from chimera .database import Database 

async def main ():
    db_path =Path ("chimera.db").resolve ()
    if not db_path .exists ():

        db_path =Path ("../chimera.db").resolve ()
        if not db_path .exists ():
            print (f"Error: Database not found at {db_path }")
            sys .exit (1 )

    db =Database (db_path )
    await db .connect ()

    try :
        agents =await db .get_all_agents ()

        print (f"{'Agent ID':<20} {'Hostname':<20} {'IP Adress':<15} {'Last Seen':<20} {'Status'}")
        print ("-"*90 )

        if not agents :
            print ("No agents registered.")
            return 

        for agent in agents :
            last_seen_delta =time .time ()-agent .last_seen 
            status ="\033[92mOnline\033[0m"if agent .is_online else "\033[91mOffline\033[0m"


            last_seen_str =f"{int (last_seen_delta )}s ago"

            print (f"{agent .id :<20} {agent .hostname :<20} {agent .ip :<15} {last_seen_str :<20} {status }")

    finally :
        await db .close ()

if __name__ =="__main__":
    asyncio .run (main ())
