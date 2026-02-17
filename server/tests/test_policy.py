from chimera .policy import CommandPolicy ,PolicyResult 


def test_allow_all_by_default ()->None :
    policy =CommandPolicy ()
    result =policy .evaluate ("whoami")
    assert result .allowed is True 


def test_deny_empty_command ()->None :
    policy =CommandPolicy ()
    result =policy .evaluate ("")
    assert result .allowed is False 
    assert "empty"in result .reason 


def test_deny_whitespace_command ()->None :
    policy =CommandPolicy ()
    result =policy .evaluate ("   ")
    assert result .allowed is False 


def test_command_length_limit ()->None :
    policy =CommandPolicy (max_command_length =10 )
    result =policy .evaluate ("a"*20 )
    assert result .allowed is False 
    assert "max length"in result .reason 


def test_denylist_blocks ()->None :
    policy =CommandPolicy (denylist =["rm -rf /*"])
    result =policy .evaluate ("rm -rf /*")
    assert result .allowed is False 
    assert "deny"in result .reason 


def test_allowlist_permits ()->None :
    policy =CommandPolicy (allowlist =["whoami","ls","cat"])
    result =policy .evaluate ("whoami")
    assert result .allowed is True 


def test_allowlist_blocks_unlisted ()->None :
    policy =CommandPolicy (allowlist =["whoami","ls"])
    result =policy .evaluate ("rm -rf /")
    assert result .allowed is False 
    assert "allowlist"in result .reason 


def test_allowlist_checks_base_command ()->None :
    policy =CommandPolicy (allowlist =["ls"])
    result =policy .evaluate ("ls -la /tmp")
    assert result .allowed is True 


def test_policy_result_dataclass ()->None :
    result =PolicyResult (allowed =True ,reason ="ok")
    assert result .allowed is True 
    assert result .reason =="ok"


def test_default_denylist_forkbomb ()->None :
    policy =CommandPolicy ()
    result =policy .evaluate (":(){:|:&};:")
    assert result .allowed is False 
