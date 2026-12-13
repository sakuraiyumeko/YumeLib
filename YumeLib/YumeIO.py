from pathlib import Path
import inspect
import sys

def get_localpath():
    caller = sys._getframe(1).f_code.co_filename
    return Path(caller).resolve().parent

_LOCALPATH = get_localpath()
    
def from_read_to(begin=1, end=1, filename=""):
    buffer=[]
    with open(_LOCALPATH / filename, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            if i > end:
                return buffer
            if i >= begin:
                buffer.append(line.split("\n")[0])
        return buffer
    
def read_all(path, filename=""):
    with open(path/filename,"r", encoding="utf-8") as f:
        return(f.read())
    
            
            
            
            
            
if __name__ == "__main__":
    path = _LOCALPATH
    print(read_all(path,"test.txt"))