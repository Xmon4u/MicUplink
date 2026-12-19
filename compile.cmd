@echo off
setlocal
cd /d "%~dp0"
call env64.cmd || exit /b 1
set K=%~dp0wdk\c
set V=10.0.26100.0
set S=C:\Program Files (x86)\Windows Kits\10
if not exist obj mkdir obj
if not exist package mkdir package
copy /y driver\MicUplink.inf package\MicUplink.inf >nul || exit /b 1
cd obj
rc /nologo /fo MicUplink.res ..\driver\MicUplink.rc || exit /b 1
cl /nologo /c /kernel /Z7 /O2 /Zl /GR- /GS /W2 /D_AMD64_ /DAMD64 /D_NEW_DELETE_OPERATORS_ /I"%K%\Include\wdf\kmdf\1.31" /DKMDF_VERSION_MAJOR=1 /DKMDF_VERSION_MINOR=31 /DNTDDI_VERSION=0x0A000008 /D_WIN32_WINNT=0x0A00 /DUNICODE /D_UNICODE /DPC_IMPLEMENTATION /DDEBUG_LEVEL=DEBUGLVL_TERSE /I..\driver /I..\driver\Inc /I..\driver\Main /I..\driver\Filters /I..\driver\Utilities /I"%K%\Include\%V%\km" /I"%K%\Include\%V%\km\crt" /I"%K%\Include\%V%\shared" /I"%S%\Include\%V%\shared" ..\driver\Main\*.cpp ..\driver\Filters\*.cpp ..\driver\Utilities\hw.cpp ..\driver\Utilities\kshelper.cpp || exit /b 1
link /nologo /driver /debug:full /opt:ref /opt:icf /pdbaltpath:MicUplink.pdb /integritycheck /subsystem:native /entry:FxDriverEntry /nodefaultlib /out:..\package\MicUplink.sys /libpath:"%K%\Lib\%V%\km\x64" /libpath:"%K%\Lib\wdf\kmdf\x64\1.31" MicUplink.res adapter.obj basetopo.obj common.obj mintopo.obj minwavert.obj minwavertstream.obj NewDelete.obj micarraytopo.obj speakertopo.obj hw.obj kshelper.obj WdfLdr.lib WdfDriverEntry.lib ntoskrnl.lib hal.lib wmilib.lib portcls.lib stdunk.lib libcntpr.lib BufferOverflowFastFailK.lib ks.lib
