:: ----------------------------- ::
:: VDB Tools Launcher File       ::
::    for Visual-Environment     ::
:: ----------------------------- ::
@echo off
setlocal

set EXENAME=datacast

:: ------------------------- ::
:: Binary directory name and ::
::  BatchTool to execute     ::
:: ------------------------- ::
set DIRNAME=%~dp0

if EXIST "%DIRNAME%%EXENAME%.exe" goto vistaenv

:: ----------------------------------- ::
:: Check if binary is in PATH variable ::
:: ----------------------------------- ::
for %%I in ( %0 ) do set DIRNAME=%%~dp$PATH:I
if "%DIRNAME%" EQU "" for %%I in ( %0.cmd ) do set DIRNAME=%%~dp$PATH:I

if NOT EXIST "%DIRNAME%%EXENAME%.exe" goto error

:: ------------------------- ::
:: Varialbles for BatchTools ::
:: ------------------------- ::
:vistaenv
set VISTA_APPL_DIR=%DIRNAME%
set VISTA_RES_DIR=%DIRNAME%
set UNIT_RES_DIR=%DIRNAME%

if "%~1" EQU "-cmd" start cmd.exe /K & goto end

:: ------------- ::
:: Launch binary ::
:: ------------- ::
call "%DIRNAME%Depends\Depends.exe" "%DIRNAME%%EXENAME%.exe" %*
goto end

:error
rem --- If binary does not exist, display message
echo Cannot find %EXENAME% executable !
echo %DIRNAME%%EXENAME%.exe does not exist
pause

:end
endlocal
@echo on
