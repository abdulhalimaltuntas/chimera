from __future__ import annotations 

import time 

from chimera .middleware import NonceCache ,TokenBucket ,RateLimiter 


def test_nonce_cache_add_and_seen ():
    cache =NonceCache (max_size =100 )
    assert not cache .seen ("nonce-1")
    cache .add ("nonce-1")
    assert cache .seen ("nonce-1")


def test_nonce_cache_rejects_duplicate ():
    cache =NonceCache (max_size =100 )
    cache .add ("nonce-dup")
    assert cache .seen ("nonce-dup")


def test_nonce_cache_evicts_oldest ():
    cache =NonceCache (max_size =3 )
    cache .add ("a")
    cache .add ("b")
    cache .add ("c")
    cache .add ("d")
    assert not cache .seen ("a")
    assert cache .seen ("b")
    assert cache .seen ("c")
    assert cache .seen ("d")


def test_nonce_cache_empty_nonce ():
    cache =NonceCache ()
    assert not cache .seen ("")
    cache .add ("")
    assert not cache .seen ("")


def test_nonce_cache_evict_expired ():
    cache =NonceCache (max_size =100 )
    cache ._cache ["old-nonce"]=time .time ()-60 
    cache ._cache ["new-nonce"]=time .time ()
    cache .evict_expired (window_s =30 )
    assert not cache .seen ("old-nonce")
    assert cache .seen ("new-nonce")


def test_token_bucket_allows_initial ():
    bucket =TokenBucket (rate =10.0 ,capacity =10.0 )
    assert bucket .consume ()


def test_token_bucket_exhaustion ():
    bucket =TokenBucket (rate =1.0 ,capacity =2.0 )
    assert bucket .consume ()
    assert bucket .consume ()
    assert not bucket .consume ()


def test_rate_limiter_allows_first_request ():
    limiter =RateLimiter (rps =10.0 )
    assert limiter .allow ("1.2.3.4")


def test_rate_limiter_per_ip_isolation ():
    limiter =RateLimiter (rps =1.0 ,burst =1.0 )
    assert limiter .allow ("1.1.1.1")
    assert limiter .allow ("2.2.2.2")


def test_rate_limiter_blocks_burst ():
    limiter =RateLimiter (rps =1.0 ,burst =2.0 )
    assert limiter .allow ("3.3.3.3")
    assert limiter .allow ("3.3.3.3")
    assert not limiter .allow ("3.3.3.3")
