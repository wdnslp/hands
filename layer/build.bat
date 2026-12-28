@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul
cl /nologo /std:c++20 /EHsc /O1 /W3 /wd4996 /MT /utf-8 /DUNICODE /D_UNICODE /LD layer.cpp /Fe:hands64.dll /Fo:layer.obj /link /INCREMENTAL:NO /MAP:layer.map
if exist host.cpp cl /nologo /std:c++20 /EHsc /O1 /W3 /wd4996 /MT /utf-8 /DUNICODE /D_UNICODE host.cpp /Fe:host.exe /Fo:host.obj
