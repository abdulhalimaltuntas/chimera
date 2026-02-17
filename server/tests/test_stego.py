"""Tests for the LSB steganography engine."""

import pytest 
from PIL import Image 
from chimera .stego import embed ,extract ,_capacity 


def _make_test_image (w :int =256 ,h :int =256 )->Image .Image :
    img =Image .new ("RGB",(w ,h ))
    pixels =[]
    for y in range (h ):
        for x in range (w ):
            pixels .append (((x +y )%256 ,(x *2 +y )%256 ,(y *2 +x )%256 ))
    img .putdata (pixels )
    return img 


def test_roundtrip ():
    img =_make_test_image ()
    original =b"Hello from Chimera! This is hidden data."
    stego_img =embed (img ,original )
    extracted =extract (stego_img )
    assert extracted ==original 


def test_capacity ():
    img =_make_test_image (100 ,100 )
    cap =_capacity (img )
    expected =(100 *100 *3 -32 )//8 
    assert cap ==expected 


def test_overflow ():
    img =_make_test_image (10 ,10 )
    with pytest .raises (ValueError ,match ="exceeds"):
        embed (img ,b"x"*1000 )


def test_empty_payload ():
    img =_make_test_image (64 ,64 )
    stego_img =embed (img ,b"")
    extracted =extract (stego_img )
    assert extracted ==b""


def test_binary_payload ():
    img =_make_test_image (256 ,256 )
    original =bytes (range (256 ))*10 
    stego_img =embed (img ,original )
    extracted =extract (stego_img )
    assert extracted ==original 


def test_from_file (tmp_path ):
    img =_make_test_image ()
    path =tmp_path /"test.png"
    img .save (path ,"PNG")

    original =b"File-based roundtrip test"
    stego_img =embed (str (path ),original )
    extracted =extract (stego_img )
    assert extracted ==original 
