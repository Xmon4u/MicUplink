import os,ctypes as c,pathlib
folder=pathlib.Path(os.environ["LOCALAPPDATA"])/"MicUplink"
folder.mkdir(exist_ok=True)
file=folder/"phone.dat"
class Blob(c.Structure):
 _fields_=[("size",c.c_uint32),("ptr",c.c_void_p)]
def dp(data,save):
 buf=c.create_string_buffer(data)
 inp=Blob(len(data),c.addressof(buf));out=Blob()
 f=c.windll.crypt32.CryptProtectData if save else c.windll.crypt32.CryptUnprotectData
 if not f(c.byref(inp),None,None,None,None,1,c.byref(out)):raise c.WinError()
 try:return c.string_at(out.ptr,out.size)
 finally:c.windll.kernel32.LocalFree(c.c_void_p(out.ptr))
def store(ip,key):file.write_bytes(dp((ip+" "+key).encode(),True))
def load():
 try:return dp((file if file.exists() else folder.parent/"ClearTake"/"phone.dat").read_bytes(),False).decode().split()
 except Exception:return ["",""]

