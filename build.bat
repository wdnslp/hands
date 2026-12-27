@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /std:c++20 /EHsc /O1 /W3 /utf-8 /DUNICODE /D_UNICODE %1.cpp /Fe:%1.exe /Fo:%1.obj /link user32.lib gdi32.lib ole32.lib oleaut32.lib shell32.lib shlwapi.lib comctl32.lib uuid.lib propsys.lib dwmapi.lib advapi32.lib
