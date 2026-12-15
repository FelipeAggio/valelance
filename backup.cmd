@echo off
rem Backup do Vale Lance para o OneDrive. Copia so o que mudou e NUNCA apaga no destino:
rem se algo for apagado ou corrompido aqui, a copia antiga continua la.
rem Agendado no Windows como "Vale Lance - backup".

set "DESTINO=%OneDrive%\Vale Lance - backup"
if not exist "%DESTINO%" mkdir "%DESTINO%"

robocopy "%~dp0." "%DESTINO%" /S /XD .git __pycache__ /XF *.log vale-lance.html dados.js /R:1 /W:2 /NFL /NDL /NP /LOG+:"%DESTINO%\_backup.log"

rem robocopy usa 0-7 para sucesso e 8+ para erro; normaliza para o agendador nao acusar falha
if %ERRORLEVEL% GEQ 8 exit /b %ERRORLEVEL%
exit /b 0
