@echo off
rem Compiles the project, makes the assets and starts the game. Needs Unreal Engine 5.8 and Visual Studio with "Game development with C++".
setlocal
cd /d "%~dp0"
if not defined UE_ROOT set "UE_ROOT=%ProgramFiles%\Epic Games\UE_5.8"
if not exist "%UE_ROOT%\Engine\Build\BatchFiles\Build.bat" (
  echo Unreal Engine 5.8 was not found in "%UE_ROOT%".
  echo If it is somewhere else:  set UE_ROOT=D:\Epic\UE_5.8   and start this file again.
  pause
  exit /b 1
)
set "P=%~dp0Ayutthaya.uproject"
echo [1/3] Compiling
call "%UE_ROOT%\Engine\Build\BatchFiles\Build.bat" AyutthayaEditor Win64 Development -Project="%P%" -WaitMutex || goto bad
echo [2/3] Making meshes, pictures and materials (the first time takes long)
"%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%P%" -run=AyuBuild -AllowCommandletRendering -unattended -nopause || goto bad
echo [3/3] Starting
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%P%" -game -windowed -ResX=1600 -ResY=900
exit /b 0
:bad
echo Something went wrong. The last lines above say what; the whole story is in Saved\Logs.
pause
exit /b 1
