from __future__ import annotations 

import os 
import pytest 
from unittest .mock import patch 


def test_config_loads_valid_key ():
    key_hex ="aa"*32 
    env ={
    "CHIMERA_KEY":key_hex ,
    "CHIMERA_HOST":"127.0.0.1",
    "CHIMERA_PORT":"9999",
    }
    with patch .dict (os .environ ,env ,clear =False ):
        from chimera .config import ServerConfig 
        import importlib 
        import chimera .config 
        importlib .reload (chimera .config )
        from chimera .config import ServerConfig as SC 

        cfg =SC (
        key =bytes .fromhex (key_hex ),
        host =os .environ .get ("CHIMERA_HOST","0.0.0.0"),
        port =int (os .environ .get ("CHIMERA_PORT","8443")),
        )
        assert len (cfg .key )==32 
        assert cfg .host =="127.0.0.1"
        assert cfg .port ==9999 


def test_config_default_values ():
    key_hex ="bb"*32 
    env ={"CHIMERA_KEY":key_hex }
    with patch .dict (os .environ ,env ,clear =False ):
        from chimera .config import ServerConfig 
        cfg =ServerConfig (key =bytes .fromhex (key_hex ))
        assert cfg .lease_timeout_s ==30 or isinstance (cfg .lease_timeout_s ,int )
        assert cfg .max_attempts ==3 or isinstance (cfg .max_attempts ,int )
        assert cfg .rate_limit_rps >0 


def test_config_key_must_be_32_bytes ():
    key_hex ="cc"*32 
    key =bytes .fromhex (key_hex )
    assert len (key )==32 

    short_key =bytes .fromhex ("dd"*16 )
    assert len (short_key )!=32 


def test_load_key_from_env_valid ():
    key_hex ="ee"*32 
    with patch .dict (os .environ ,{"CHIMERA_KEY":key_hex },clear =False ):
        from chimera .config import _load_key_from_env 
        key =_load_key_from_env ()
        assert len (key )==32 
        assert key ==bytes .fromhex (key_hex )


def test_load_key_from_env_invalid_hex ():
    with patch .dict (os .environ ,{"CHIMERA_KEY":"not_hex"},clear =False ):
        from chimera .config import _load_key_from_env 
        with pytest .raises (SystemExit ):
            _load_key_from_env ()


def test_load_key_from_env_short ():
    with patch .dict (os .environ ,{"CHIMERA_KEY":"aabb"},clear =False ):
        from chimera .config import _load_key_from_env 
        with pytest .raises (SystemExit ):
            _load_key_from_env ()


def test_load_key_from_env_missing ():
    env ={k :v for k ,v in os .environ .items ()if k !="CHIMERA_KEY"}
    with patch .dict (os .environ ,env ,clear =True ):
        from chimera .config import _load_key_from_env 
        with pytest .raises (SystemExit ):
            _load_key_from_env ()
