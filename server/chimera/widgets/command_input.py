from __future__ import annotations 

from dataclasses import dataclass 

from textual .app import ComposeResult 
from textual .message import Message 
from textual .widgets import Input ,Static 
from textual .containers import Vertical 


class CommandInputWidget (Vertical ):
    DEFAULT_CSS ="""
    CommandInputWidget {
        height: auto;
        max-height: 5;
        dock: bottom;
        border-top: solid $accent;
        background: $surface;
        padding: 0 1;
    }

    CommandInputWidget Input {
        width: 100%;
        border: none;
        background: $surface;
    }
    """

    @dataclass 
    class CommandSubmitted (Message ):
        command :str 

    def compose (self )->ComposeResult :
        yield Input (
        placeholder ="Type a command… (help for usage)",
        id ="cmd-input",
        )

    def on_input_submitted (self ,event :Input .Submitted )->None :
        raw =event .value .strip ()
        if raw :
            self .post_message (self .CommandSubmitted (command =raw ))
            event .input .value =""
