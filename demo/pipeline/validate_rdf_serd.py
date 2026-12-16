"""Optional independent syntax validation using installed libserd.
Does not validate SHACL or SPARQL semantics.
"""
import ctypes as c
import ctypes.util
import sys
from pathlib import Path
lib=c.CDLL(ctypes.util.find_library("serd-0") or "libserd-0.so.0")
SINK=c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_uint,*([c.c_void_p]*6))
lib.serd_reader_new.argtypes=[c.c_int,c.c_void_p,c.c_void_p,c.c_void_p,c.c_void_p,SINK,c.c_void_p]
lib.serd_reader_new.restype=c.c_void_p
lib.serd_reader_read_file.argtypes=[c.c_void_p,c.c_char_p]
lib.serd_reader_read_file.restype=c.c_int
lib.serd_reader_free.argtypes=[c.c_void_p]
lib.serd_reader_set_strict.argtypes=[c.c_void_p,c.c_bool]
for arg in sys.argv[1:]:
    path=Path(arg).resolve()
    count=[0]
    @SINK
    def sink(*_):count[0]+=1;return 0
    reader=lib.serd_reader_new(2 if path.suffix==".nt" else 1,None,None,None,None,sink,None)
    if not reader:raise RuntimeError("Could not initialize parser")
    lib.serd_reader_set_strict(reader,True)
    status=lib.serd_reader_read_file(reader,path.as_uri().encode())
    lib.serd_reader_free(reader)
    if status:raise SystemExit(f"FAIL {path.name}: status {status}")
    print(f"PASS {path.name}: {count[0]} RDF statements")
