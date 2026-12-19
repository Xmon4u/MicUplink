from pathlib import Path
import os
import pefile
import re
import uuid

root=Path(os.environ["SystemRoot"])/"System32"
base=Path(__file__).parent/"package"
driver=pefile.PE(str(base/"MicUplink.sys"))
assert driver.FILE_HEADER.Machine==0x8664 and driver.OPTIONAL_HEADER.Subsystem==1
inf=(base/"MicUplink.inf").read_text(encoding="utf-16")
minimum=int(re.search(r'NTamd64\.10\.0\.\.\.(\d+)',inf)[1])
assert minimum<=os.sys.getwindowsversion().build
assert 'ROOT\\MicUplink' in inf
print('Minimum build',minimum,'host',os.sys.getwindowsversion().build)
for mod in driver.DIRECTORY_ENTRY_IMPORT:
    path=root/mod.dll.decode()
    if not path.exists():path=root/'drivers'/mod.dll.decode()
    exports={e.name for e in pefile.PE(str(path)).DIRECTORY_ENTRY_EXPORT.symbols}
    missing=[a.name for a in mod.imports if a.name not in exports]
    if missing:raise RuntimeError((path.name,missing))
    print(path.name,len(mod.imports),'imports OK')
symbols=(base/'MicUplink.pdb').read_bytes()
cv=next(entry for entry in driver.DIRECTORY_ENTRY_DEBUG if entry.struct.Type==2)
rsds=driver.get_data(cv.struct.AddressOfRawData,cv.struct.SizeOfData)
assert rsds[:4]==b'RSDS' and rsds[4:20] in symbols
print('Matched symbol ID',uuid.UUID(bytes_le=rsds[4:20]))
