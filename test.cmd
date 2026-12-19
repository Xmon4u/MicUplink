@echo off
setlocal
cd /d "%~dp0"
call env64.cmd || exit /b 1
cl /nologo pipetest.cpp && pipetest.exe && echo Buffer tests passed
