from __future__ import annotations 

import fnmatch 
import logging 
from dataclasses import dataclass ,field 

logger =logging .getLogger ("chimera.policy")


@dataclass (frozen =True )
class CommandPolicy :
    allowlist :list [str ]=field (default_factory =list )
    denylist :list [str ]=field (default_factory =lambda :[
    "rm -rf /*",
    "mkfs.*",
    "dd if=/dev/*",
    ":(){:|:&};:",
    ])
    max_output_bytes :int =524288 
    max_command_length :int =4096 
    execution_timeout_s :int =300 

    def evaluate (self ,command :str )->PolicyResult :
        if not command or not command .strip ():
            return PolicyResult (allowed =False ,reason ="empty command")

        if len (command )>self .max_command_length :
            return PolicyResult (
            allowed =False ,
            reason =f"command exceeds max length ({len (command )} > {self .max_command_length })",
            )

        for pattern in self .denylist :
            if fnmatch .fnmatch (command .strip (),pattern ):
                logger .warning ("command_denied pattern=%s command=%s",pattern ,command [:80 ])
                return PolicyResult (allowed =False ,reason =f"matches deny pattern: {pattern }")

        if self .allowlist :
            base_cmd =command .strip ().split ()[0 ]if command .strip ()else ""
            if not any (fnmatch .fnmatch (base_cmd ,pat )for pat in self .allowlist ):
                logger .warning ("command_not_allowed command=%s",command [:80 ])
                return PolicyResult (
                allowed =False ,
                reason =f"command '{base_cmd }' not in allowlist",
                )

        return PolicyResult (allowed =True ,reason ="")


@dataclass (frozen =True )
class PolicyResult :
    allowed :bool 
    reason :str 
