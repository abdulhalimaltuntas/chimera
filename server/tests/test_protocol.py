from __future__ import annotations 

import json 
import time 

from chimera .protocol import (
Envelope ,
MessageType ,
is_valid_envelope ,
parse_legacy_or_v1 ,
validate_timestamp ,
)


def test_envelope_roundtrip ():
    env =Envelope .create (
    msg_type =MessageType .BEACON ,
    payload ={"id":"agent-1","hostname":"host1","os":"linux"},
    )
    data =env .to_bytes ()
    parsed =Envelope .from_bytes (data )
    assert parsed .version ==1 
    assert parsed .msg_type ==MessageType .BEACON 
    assert parsed .payload ["id"]=="agent-1"
    assert parsed .nonce ==env .nonce 
    assert parsed .timestamp_ms ==env .timestamp_ms 


def test_envelope_all_message_types ():
    for mt in MessageType :
        env =Envelope .create (msg_type =mt ,payload ={"key":"value"})
        data =env .to_bytes ()
        parsed =Envelope .from_bytes (data )
        assert parsed .msg_type ==mt 


def test_envelope_nonce_uniqueness ():
    env1 =Envelope .create (msg_type =MessageType .BEACON ,payload ={})
    env2 =Envelope .create (msg_type =MessageType .BEACON ,payload ={})
    assert env1 .nonce !=env2 .nonce 


def test_envelope_timestamp_recent ():
    env =Envelope .create (msg_type =MessageType .BEACON ,payload ={})
    now_ms =int (time .time ()*1000 )
    assert abs (now_ms -env .timestamp_ms )<2000 


def test_is_valid_envelope ():
    env =Envelope .create (msg_type =MessageType .TASK ,payload ={"cmd_id":1 })
    assert is_valid_envelope (env .to_bytes ())


def test_is_valid_envelope_rejects_legacy ():
    legacy =json .dumps ({"id":"agent-1"}).encode ()
    assert not is_valid_envelope (legacy )


def test_is_valid_envelope_rejects_garbage ():
    assert not is_valid_envelope (b"not json")


def test_validate_timestamp_within_window ():
    now_ms =int (time .time ()*1000 )
    assert validate_timestamp (now_ms ,window_s =30 )


def test_validate_timestamp_outside_window ():
    old_ms =int ((time .time ()-60 )*1000 )
    assert not validate_timestamp (old_ms ,window_s =30 )


def test_validate_timestamp_future ():
    future_ms =int ((time .time ()+60 )*1000 )
    assert not validate_timestamp (future_ms ,window_s =30 )


def test_parse_legacy_or_v1_with_v1 ():
    env =Envelope .create (
    msg_type =MessageType .RESULT ,
    payload ={"cmd_id":42 ,"output":"hello"},
    )
    version ,payload ,nonce =parse_legacy_or_v1 (env .to_bytes ())
    assert version ==1 
    assert payload ["cmd_id"]==42 
    assert nonce ==env .nonce 


def test_parse_legacy_or_v1_with_legacy ():
    legacy =json .dumps ({"id":"agent-1","hostname":"h"}).encode ()
    version ,payload ,nonce =parse_legacy_or_v1 (legacy )
    assert version ==0 
    assert payload ["id"]=="agent-1"
    assert nonce ==""
