
import re 
import os 
from pathlib import Path 

def remove_comments_python (content :str )->str :
    lines =content .split ('\n')
    cleaned =[]
    for line in lines :
        if line .strip ().startswith ('#'):
            continue 
        if '#'in line :
            if '"'in line or "'"in line :
                cleaned .append (line )
            else :
                cleaned .append (line .split ('#')[0 ].rstrip ())
        else :
            cleaned .append (line )
    return '\n'.join (cleaned )

def remove_comments_go (content :str )->str :
    lines =content .split ('\n')
    cleaned =[]
    for line in lines :
        stripped =line .strip ()
        if stripped .startswith ('//'):
            continue 
        if '//'in line :
             if '"'in line or '`'in line :
                 cleaned .append (line )
             else :
                 cleaned .append (line .split ('//')[0 ].rstrip ())
        else :
            cleaned .append (line )
    return '\n'.join (cleaned )

def process_file (path :Path ):
    print (f"Processing {path }")
    content =path .read_text ()
    if path .suffix =='.py':
        new_content =remove_comments_python (content )
    elif path .suffix =='.go':
        new_content =remove_comments_go (content )
    else :
        return 

    path .write_text (new_content )

def main ():
    root =Path ('.')
    for path in root .rglob ('*'):
        if path .is_file ()and not '.venv'in str (path )and not '.git'in str (path ):
            if path .suffix in ['.py','.go']:
                process_file (path )

if __name__ =='__main__':
    main ()
