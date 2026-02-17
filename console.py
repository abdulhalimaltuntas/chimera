#!/usr/bin/env python3
"""
Chimera C2 — Modern Interactive Console
────────────────────────────────────────
A professional, terminal-like console for managing agents and issuing tasks.
Uses prompt_toolkit for rich input (history, autocomplete, colors).
"""

from __future__ import annotations 

import asyncio 
import sys 
import time 
from pathlib import Path 
from typing import Optional 

from prompt_toolkit import PromptSession 
from prompt_toolkit .completion import WordCompleter ,Completer ,Completion 
from prompt_toolkit .formatted_text import HTML 
from prompt_toolkit .styles import Style 
from prompt_toolkit .patch_stdout import patch_stdout 


sys .path .insert (0 ,str (Path (__file__ ).resolve ().parent /"server"))

from chimera .database import Database ,AgentRecord ,TaskStatus 


STYLE = Style.from_dict({
    "prompt": "#00d7ff bold",
    "prompt.parens": "#888888",
    "prompt.agent": "#ff5f00 bold",
    "toolbar": "bg:#1c1c1c #888888",
    "toolbar.key": "bg:#1c1c1c #00d7ff bold",
    "toolbar.warning": "bg:#1c1c1c #ff0000 bold",
})


C_RESET ="\033[0m"
C_RED ="\033[38;5;196m"
C_GREEN ="\033[38;5;46m"
C_BLUE ="\033[38;5;33m"
C_CYAN ="\033[38;5;51m"
C_YELLOW ="\033[38;5;226m"
C_ORANGE ="\033[38;5;208m"
C_GRAY ="\033[38;5;245m"
C_WHITE ="\033[38;5;255m"
C_BOLD ="\033[1m"
C_DIM ="\033[2m"


BANNER =f"""{C_RED }
   ██████╗██╗  ██╗██╗███╗   ███╗███████╗██████╗  █████╗
  ██╔════╝██║  ██║██║████╗ ████║██╔════╝██╔══██╗██╔══██╗
  ██║     ███████║██║██╔████╔██║█████╗  ██████╔╝███████║
  ██║     ██╔══██║██║██║╚██╔╝██║██╔══╝  ██╔══██╗██╔══██║
  ╚██████╗██║  ██║██║██║ ╚═╝ ██║███████╗██║  ██║██║  ██║
   ╚═════╝╚═╝  ╚═╝╚═╝╚═╝     ╚═╝╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝{C_RESET }
  {C_CYAN }Steganography C2 Framework{C_RESET }  {C_DIM }v2.0{C_RESET }
  {C_GRAY }─────────────────────────────────────────{C_RESET }
"""

HELP_TEXT =f"""
  {C_CYAN }╔══════════════════════════════════════════════════╗
  ║           Available Commands                     ║
  ╠══════════════════════════════════════════════════╣{C_RESET }
  {C_GREEN }  agents / list     {C_GRAY }│{C_WHITE } List all registered agents      {C_RESET }
  {C_GREEN }  interact <ID>     {C_GRAY }│{C_WHITE } Open agent shell session        {C_RESET }
  {C_GREEN }  results [ID]      {C_GRAY }│{C_WHITE } Show command results            {C_RESET }
  {C_GREEN }  info <ID>         {C_GRAY }│{C_WHITE } Show detailed agent info        {C_RESET }
  {C_GREEN }  clear             {C_GRAY }│{C_WHITE } Clear screen                    {C_RESET }
  {C_GREEN }  help              {C_GRAY }│{C_WHITE } Show this help                  {C_RESET }
  {C_GREEN }  reset_db          {C_GRAY }│{C_WHITE } Reset/Clear database            {C_RESET }
  {C_GREEN }  exit / quit       {C_GRAY }│{C_WHITE } Return to main menu             {C_RESET }
  {C_CYAN }╚══════════════════════════════════════════════════╝{C_RESET }
"""

SHELL_HELP =f"""
  {C_ORANGE }╔══════════════════════════════════════════════════╗
  ║          Agent Shell Commands                    ║
  ╠══════════════════════════════════════════════════╣{C_RESET }
  {C_GREEN }  <any command>     {C_GRAY }│{C_WHITE } Execute on remote agent         {C_RESET }
  {C_GREEN }  results           {C_GRAY }│{C_WHITE } Show recent results             {C_RESET }
  {C_GREEN }  background        {C_GRAY }│{C_WHITE } Run without waiting for result  {C_RESET }
  {C_GREEN }  back / exit       {C_GRAY }│{C_WHITE } Return to main console          {C_RESET }
  {C_GREEN }  help              {C_GRAY }│{C_WHITE } Show this help                  {C_RESET }
  {C_ORANGE }╚══════════════════════════════════════════════════╝{C_RESET }
"""


class DynamicAgentCompleter (Completer ):
    """Completer that auto-suggests agent IDs for the 'interact' and 'info' commands."""

    def __init__ (self ,console :ChimeraConsole ):
        self ._console =console 

    def get_completions (self ,document ,complete_event ):
        text =document .text_before_cursor 
        words =text .split ()

        if len (words )==0 :

            for cmd in ["agents","list","interact","results","info","clear","reset_db","help","exit","quit"]:
                yield Completion (cmd ,start_position =0 )
            return 

        if len (words )==1 :
            word =words [0 ]
            for cmd in ["agents","list","interact","results","info","clear","reset_db","help","exit","quit"]:
                if cmd .startswith (word ):
                    yield Completion (cmd ,start_position =-len (word ))
            return 


        if len (words )==2 and words [0 ]in ("interact","info","results"):
            partial =words [1 ]
            for aid in self ._console .cached_agent_ids :
                if aid .startswith (partial ):
                    yield Completion (aid ,start_position =-len (partial ))


class ChimeraConsole :
    """Main console controller."""

    def __init__ (self ,db :Database ):
        self .db =db 
        self .cached_agent_ids :list [str ]=[]
        self ._active_agent :Optional [str ]=None 

    async def run (self ):
        print (BANNER )
        print (HELP_TEXT )

        await self ._refresh_agent_cache ()

        session :PromptSession =PromptSession (
        completer =DynamicAgentCompleter (self ),
        style =STYLE ,
        complete_while_typing =False ,
        )

        while True :
            try :
                with patch_stdout ():
                    line =await session .prompt_async (
                    HTML ("<prompt>chimera</prompt> <prompt.parens>➤</prompt.parens> "),
                    bottom_toolbar =self ._toolbar ,
                    )
            except (EOFError ,KeyboardInterrupt ):
                break 

            line =line .strip ()
            if not line :
                continue 

            parts =line .split (maxsplit =1 )
            cmd =parts [0 ].lower ()
            args =parts [1 ]if len (parts )>1 else ""

            if cmd in ("exit","quit"):
                print (f"\n  {C_GRAY }Returning to main menu...{C_RESET }\n")
                break 
            elif cmd in ("agents","list","refresh"):
                await self ._cmd_agents ()
            elif cmd =="interact":
                if not args :
                    print (f"  {C_RED }✗ Usage: interact <agent_id>{C_RESET }")
                    continue 
                await self ._cmd_interact (args .strip (),session )
            elif cmd =="results":
                await self ._cmd_results (args .strip ()if args else None )
            elif cmd =="info":
                if not args :
                    print (f"  {C_RED }✗ Usage: info <agent_id>{C_RESET }")
                    continue 
                await self ._cmd_info (args .strip ())
            elif cmd =="clear":
                print ("\033[2J\033[H",end ="")
                print (BANNER )
            elif cmd =="reset_db":
                await self._cmd_reset_db(session)
            elif cmd =="help":
                print (HELP_TEXT )
            else :
                print (f"  {C_RED }✗ Unknown command: {cmd }{C_RESET }")
                print (f"  {C_GRAY }Type 'help' for available commands.{C_RESET }")


    def is_server_running(self) -> bool:
        """Check if the C2 server process is running."""
        try:
            import subprocess
            # Look for start_server.py in the process list
            subprocess.check_call(["pgrep", "-f", "start_server.py"], stdout=subprocess.DEVNULL)
            return True
        except subprocess.CalledProcessError:
            return False

    def _toolbar(self):
        agent_count = len(self.cached_agent_ids)
        server_state = ""
        if not self.is_server_running():
             server_state = ' <toolbar.warning>⚠️  LISTENER DOWN</toolbar.warning> │'

        return HTML(
            f"<toolbar>"
            f"{server_state}"
            f" <toolbar.key>Agents:</toolbar.key> {agent_count} "
            f" │ <toolbar.key>Tab</toolbar.key> autocomplete "
            f" │ <toolbar.key>↑↓</toolbar.key> history "
            f" │ <toolbar.key>Ctrl+C</toolbar.key> exit"
            f"</toolbar>"
        )


    async def _refresh_agent_cache(self):
        agents = await self.db.get_all_agents()
        self.cached_agent_ids = [a.id for a in agents]


    async def _cmd_agents(self):
        await self._refresh_agent_cache()
        agents = await self.db.get_all_agents()

        if not agents:
            print(f"\n  {C_YELLOW}⚠  No agents registered.{C_RESET}\n")
            return


        print()
        print(f"  {C_CYAN}{'ID':<18} {'IP':<16} {'Hostname':<20} {'OS':<10} {'Status':<25} {'Last Seen'}{C_RESET}")
        print(f"  {C_GRAY}{'─'*105}{C_RESET}")
        
        server_up = self.is_server_running()

        for agent in agents:
            is_online = agent.is_online
            
            if not server_up:
                status = f"{C_RED}⚡ Offline (Listener Down){C_RESET}"
            elif is_online:
                status = f"{C_GREEN}● Online{C_RESET}"
            else:
                status = f"{C_RED}○ Offline{C_RESET}"
                
            last_seen = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(agent.last_seen))
            ago = self._time_ago(agent.last_seen)


            id_display = f"{C_GREEN}{C_BOLD}{agent.id}{C_RESET}" if agent.is_new else f"{C_WHITE}{agent.id}{C_RESET}"

            print(f"  {id_display:<27} {agent.ip:<16} {agent.hostname:<20} {agent.os:<10} {status:<34} {C_GRAY}{ago}{C_RESET}")

        print(f"\n  {C_GRAY}Total: {len(agents)} agent(s){C_RESET}\n")

    async def _cmd_info(self, agent_id: str):
        agent = await self.db.get_agent(agent_id)
        if not agent:
            print(f"  {C_RED}✗ Agent '{agent_id}' not found.{C_RESET}")
            return

        is_online = agent.is_online
        server_up = self.is_server_running()

        if not server_up:
            status = f"{C_RED}⚡ Offline (Listener Down){C_RESET}"
        elif is_online:
            status = f"{C_GREEN}● Online{C_RESET}"
        else:
            status = f"{C_RED}○ Offline{C_RESET}"
            
        first_seen = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(agent.first_seen))
        last_seen = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(agent.last_seen))

        queue_depth = await self.db.get_queue_depth(agent_id)

        print(f"""
  {C_CYAN}╔══ Agent Details ═══════════════════════════════╗{C_RESET}
  {C_GRAY}│{C_RESET}  ID:         {C_WHITE}{agent.id}{C_RESET}
  {C_GRAY}│{C_RESET}  Status:     {status}
  {C_GRAY}│{C_RESET}  IP:         {C_WHITE}{agent.ip}{C_RESET}
  {C_GRAY}│{C_RESET}  Hostname:   {C_WHITE}{agent.hostname}{C_RESET}
  {C_GRAY}│{C_RESET}  OS:         {C_WHITE}{agent.os}{C_RESET}
  {C_GRAY}│{C_RESET}  First Seen: {C_WHITE}{first_seen}{C_RESET}
  {C_GRAY}│{C_RESET}  Last Seen:  {C_WHITE}{last_seen} ({self._time_ago(agent.last_seen)}){C_RESET}
  {C_GRAY}│{C_RESET}  Queue:      {C_WHITE}{queue_depth} pending task(s){C_RESET}
  {C_CYAN}╚═══════════════════════════════════════════════╝{C_RESET}
""")

    async def _cmd_results (self ,agent_id :Optional [str ]=None ,limit :int =10 ):
        query ="SELECT * FROM command_queue"
        params :tuple =()
        if agent_id :
            query +=" WHERE agent_id = ?"
            params =(agent_id ,)
        query +=" ORDER BY id DESC LIMIT ?"
        params +=(limit ,)

        async with self .db ._db .execute (query ,params )as cursor :
            rows =await cursor .fetchall ()

        if not rows :
            print (f"\n  {C_YELLOW }⚠  No results found.{C_RESET }\n")
            return 

        print ()
        print (f"  {C_CYAN }{'ID':<6} {'Agent':<15} {'Command':<22} {'Status':<14} {'Output'}{C_RESET }")
        print (f"  {C_GRAY }{'─'*85 }{C_RESET }")

        for row in rows :
            status_raw =row ["status"]
            status_color ={
            "COMPLETED":C_GREEN ,
            "PENDING":C_YELLOW ,
            "DISPATCHED":C_BLUE ,
            "RUNNING":C_CYAN ,
            "FAILED":C_RED ,
            "DEAD_LETTER":C_RED ,
            "TIMED_OUT":C_ORANGE ,
            }.get (status_raw ,C_WHITE )

            output =(row ["output"]or "")
            display_output =output .replace ("\n","\\n")
            if len (display_output )>35 :
                display_output =display_output [:32 ]+"..."

            cmd_display =row ["command"]
            if len (cmd_display )>20 :
                cmd_display =cmd_display [:17 ]+"..."

            print (
            f"  {C_GRAY }{row ['id']:<6}{C_RESET } "
            f"{row ['agent_id']:<15} "
            f"{C_WHITE }{cmd_display :<22}{C_RESET } "
            f"{status_color }{status_raw :<14}{C_RESET } "
            f"{C_DIM }{display_output }{C_RESET }"
            )
        print ()


    async def _cmd_interact (self ,agent_id :str ,parent_session :PromptSession ):
        agent =await self .db .get_agent (agent_id )
        if not agent :
            print (f"  {C_RED }✗ Agent '{agent_id }' not found in database.{C_RESET }")
            return 

        is_online =agent .is_online 
        status =f"{C_GREEN }Online{C_RESET }"if is_online else f"{C_RED }Offline{C_RESET }"
        print (f"\n  {C_CYAN }╔══ Entering Agent Shell ═══════════════════════╗{C_RESET }")
        print (f"  {C_GRAY }│{C_RESET }  Target:   {C_WHITE }{agent_id }{C_RESET } ({status })")
        print (f"  {C_GRAY }│{C_RESET }  IP:       {C_WHITE }{agent .ip }{C_RESET }")
        print (f"  {C_GRAY }│{C_RESET }  OS:       {C_WHITE }{agent .os }{C_RESET }")
        print (f"  {C_GRAY }│{C_RESET }  Type '{C_GREEN }help{C_RESET }' for shell commands")
        print (f"  {C_CYAN }╚═══════════════════════════════════════════════╝{C_RESET }\n")

        shell_completer =WordCompleter (
        ["back","exit","help","results","background"],
        sentence =True ,
        )

        shell_session :PromptSession =PromptSession (
        completer =shell_completer ,
        style =STYLE ,
        complete_while_typing =False ,
        )

        self ._active_agent =agent_id 

        while True :
            try :
                with patch_stdout ():
                    cmd_line =await shell_session .prompt_async (
                    HTML (f"<prompt>chimera</prompt> <prompt.parens>(</prompt.parens><prompt.agent>{agent_id }</prompt.agent><prompt.parens>)</prompt.parens> <prompt.parens>➤</prompt.parens> "),
                    bottom_toolbar =lambda :HTML (
                    f"<toolbar>"
                    f" <toolbar.key>Agent:</toolbar.key> {agent_id } "
                    f" │ <toolbar.key>↑↓</toolbar.key> history "
                    f" │ type <toolbar.key>back</toolbar.key> to return"
                    f"</toolbar>"
                    ),
                    )
            except (EOFError ,KeyboardInterrupt ):
                break 

            cmd_line =cmd_line .strip ()
            if not cmd_line :
                continue 

            if cmd_line .lower ()in ("back","exit"):
                print (f"  {C_GRAY }Returning to main console...{C_RESET }\n")
                break 
            elif cmd_line .lower ()=="help":
                print (SHELL_HELP )
                continue 
            elif cmd_line .lower ()=="results":
                await self ._cmd_results (agent_id ,limit =5 )
                continue 


            background =False 
            if cmd_line .lower ().startswith ("background "):
                background =True 
                cmd_line =cmd_line [len ("background "):]


            task_id =await self .db .enqueue_command (agent_id ,cmd_line )
            print (f"  {C_BLUE }⟳  Task #{task_id } queued: {C_WHITE }{cmd_line }{C_RESET }")

            if background :
                print (f"  {C_GRAY }Running in background. Use 'results' to check.{C_RESET }")
                continue 


            await self ._wait_for_result (task_id ,cmd_line )

        self ._active_agent =None 

    async def _wait_for_result (self ,task_id :int ,command :str ):
        """Poll for task completion with animated spinner."""
        spinner_frames =["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
        max_wait =30 
        poll_interval =0.5 
        elapsed =0.0 
        frame_idx =0 

        try :
            while elapsed <max_wait :
                async with self .db ._db .execute (
                "SELECT status, output FROM command_queue WHERE id = ?",(task_id ,)
                )as cursor :
                    row =await cursor .fetchone ()

                if row :
                    status =row ["status"]
                    output =row ["output"]

                    if status ==TaskStatus .COMPLETED .value :

                        print (f"\r\033[K",end ="")
                        print (f"  {C_GREEN }✓  Task #{task_id } completed{C_RESET }")
                        if output :
                            print (f"  {C_GRAY }{'─'*50 }{C_RESET }")
                            for line in output .split ("\n"):
                                print (f"  {C_WHITE }{line }{C_RESET }")
                            print (f"  {C_GRAY }{'─'*50 }{C_RESET }")
                        else :
                            print (f"  {C_GRAY }(no output){C_RESET }")
                        return 

                    elif status in (TaskStatus .FAILED .value ,TaskStatus .DEAD_LETTER .value ):
                        print (f"\r\033[K",end ="")
                        print (f"  {C_RED }✗  Task #{task_id } failed{C_RESET }")
                        if output :
                            print (f"  {C_RED }{output }{C_RESET }")
                        return 


                spinner =spinner_frames [frame_idx %len (spinner_frames )]
                print (f"\r  {C_CYAN }{spinner }  Waiting for result...{C_RESET } {C_GRAY }({elapsed :.0f}s){C_RESET }",end ="",flush =True )
                frame_idx +=1 

                await asyncio .sleep (poll_interval )
                elapsed +=poll_interval 


            print (f"\r\033[K",end ="")
            print (f"  {C_YELLOW }⏱  Timeout ({max_wait }s). Task #{task_id } still pending.{C_RESET }")
            print (f"  {C_GRAY }Use 'results' to check later.{C_RESET }")

        except asyncio .CancelledError :
            print (f"\r\033[K  {C_YELLOW }Cancelled.{C_RESET }")


    @staticmethod 
    def _time_ago (timestamp :float )->str :
        diff =time .time ()-timestamp 
        if diff <5 :
            return "just now"
        elif diff <60 :
            return f"{int (diff )}s ago"
        elif diff <3600 :
            return f"{int (diff /60 )}m ago"
        elif diff <86400 :
            return f"{int (diff /3600 )}h ago"
        else :
            return f"{int (diff /86400 )}d ago"




    async def _cmd_reset_db(self, session: PromptSession):
        print(f"\n{C_RED}  ╔══ DANGER ZONE ═══════════════════════════════════╗{C_RESET}")
        print(f"  {C_GRAY}║{C_RESET}  This will DELETE ALL AGENTS and TASKS.")
        print(f"  {C_GRAY}║{C_RESET}  Active connections will be dropped.")
        print(f"{C_RED}  ╚═══════════════════════════════════════════════════╝{C_RESET}\n")

        try:
            confirm = await session.prompt_async(HTML(f"<prompt>Type 'YES' to confirm</prompt> ➤ "))
        except (EOFError, KeyboardInterrupt):
            print(f"\n  {C_YELLOW}Cancelled.{C_RESET}")
            return

        if confirm == "YES":
             try:
                 import sys
                 sys.path.insert(0, str(Path(__file__).resolve().parent / "server"))
                 # We need to import the async function
                 from reset_db import reset_database
                 
                 print(f"  {C_BLUE}[*] Resetting database...{C_RESET}")
                 await reset_database()
                 
                 # Clear local cache immediately
                 self.cached_agent_ids = []
                 print(f"  {C_GREEN}[+] Database reset complete.{C_RESET}")
             except Exception as e:
                 print(f"  {C_RED}✗ Failed to reset database: {e}{C_RESET}")
        else:
             print(f"  {C_YELLOW}⚠  Operation cancelled.{C_RESET}")


async def main():
    db_path =Path ("chimera.db").resolve ()
    if not db_path .exists ():
        print (f"  {C_RED }✗ Database not found at {db_path }{C_RESET }")
        print (f"  {C_GRAY }Start the listener first (option 2 in main menu).{C_RESET }")
        sys .exit (1 )

    db =Database (db_path )
    await db .connect ()

    try :
        console =ChimeraConsole (db )
        await console .run ()
    finally :
        await db .close ()


if __name__ =="__main__":
    try :
        asyncio .run (main ())
    except KeyboardInterrupt :
        print (f"\n  {C_GRAY }Bye.{C_RESET }")
