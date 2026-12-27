@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul
cl /nologo /std:c++20 /EHsc /Od /W1 /utf-8 /DUNICODE /D_UNICODE /DWIN32_LEAN_AND_MEAN xaml.cpp /Fe:xaml.exe /link user32.lib gdi32.lib ole32.lib windowsapp.lib /MANIFEST:EMBED /MANIFESTINPUT:xaml.manifest
