@echo off
setlocal
set "ROOT=%~dp0"
set "BACKEND=%ROOT%build-your-pc-backend"
set "FRONTEND=%ROOT%build-your-pc-main"
set "PYTHON=%ROOT%.venv\Scripts\python.exe"
set "FRONTEND_URL=http://127.0.0.1:5500/html/login.html"

if not exist "%PYTHON%" set "PYTHON=%BACKEND%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=%BACKEND%\venv\Scripts\python.exe"

if not exist "%PYTHON%" (
	echo Python do ambiente virtual nao encontrado. Crie .venv na raiz ou dentro de build-your-pc-backend.
	pause
	exit /b 1
)

if not exist "%FRONTEND%\html\login.html" (
	echo Pagina de login nao encontrada: "%FRONTEND%\html\login.html"
	pause
	exit /b 1
)

pushd "%BACKEND%"
"%PYTHON%" -c "from config import DATABASE_URL; from sqlalchemy.engine import make_url; from database import engine; url=make_url(DATABASE_URL); assert url.get_backend_name() == 'postgresql', 'DATABASE_URL nao esta configurada para PostgreSQL'; connection=engine.connect(); print('PostgreSQL conectado: ' + str(url.host) + ':' + str(url.port) + '/' + str(url.database)); connection.close()"
if errorlevel 1 (
	echo Nao foi possivel conectar ao PostgreSQL. Confira o servico e o arquivo .env.docker.
	popd
	pause
	exit /b 1
)
popd

pushd "%BACKEND%"
"%PYTHON%" migrar_banco.py
if errorlevel 1 (
	echo Nao foi possivel aplicar a migracao do banco de dados.
	popd
	pause
	exit /b 1
)
popd

powershell -NoProfile -Command "try { $response = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8002/openapi.json' -TimeoutSec 3; if ($response.StatusCode -eq 200) { exit 0 } } catch {}; exit 1"
if errorlevel 1 (
	powershell -NoProfile -Command "if (Get-NetTCPConnection -State Listen -LocalPort 8002 -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
	if errorlevel 1 (
		start "BYP Backend" /D "%BACKEND%" "%PYTHON%" -m uvicorn main:app --host 127.0.0.1 --port 8002
	) else (
		echo A porta 8002 esta ocupada, mas a API nao respondeu. Feche o processo que usa essa porta e tente novamente.
		pause
		exit /b 1
	)
) else (
	echo API ja esta ativa em http://127.0.0.1:8002
)

powershell -NoProfile -Command "$ready = $false; for ($i = 0; $i -lt 30; $i++) { try { $response = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8002/openapi.json' -TimeoutSec 2; if ($response.StatusCode -eq 200) { $ready = $true; break } } catch {}; Start-Sleep -Seconds 1 }; if ($ready) { exit 0 }; exit 1"
if errorlevel 1 (
	echo A API nao ficou pronta em 30 segundos. Confira a janela do backend para ver o erro.
	pause
	exit /b 1
)

powershell -NoProfile -Command "try { $response = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:5500/html/login.html' -TimeoutSec 3; if ($response.StatusCode -eq 200) { exit 0 } } catch {}; exit 1"
if errorlevel 1 (
	powershell -NoProfile -Command "try { $response = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:5500/build-your-pc-main/html/login.html' -TimeoutSec 3; if ($response.StatusCode -eq 200) { exit 0 } } catch {}; exit 1"
	if errorlevel 1 (
		powershell -NoProfile -Command "if (Get-NetTCPConnection -State Listen -LocalPort 5500 -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
		if errorlevel 1 (
			start "BYP Frontend" /D "%FRONTEND%" "%PYTHON%" -m http.server 5500 --bind 127.0.0.1
		) else (
			echo A porta 5500 esta ocupada, mas o site nao respondeu. Feche o processo que usa essa porta e tente novamente.
			pause
			exit /b 1
		)
	) else (
		set "FRONTEND_URL=http://127.0.0.1:5500/build-your-pc-main/html/login.html"
		echo Site ja esta ativo na raiz antiga do projeto.
	)
) else (
	echo Site ja esta ativo em http://127.0.0.1:5500
)

powershell -NoProfile -Command "$ready = $false; for ($i = 0; $i -lt 15; $i++) { try { $response = Invoke-WebRequest -UseBasicParsing -Uri '%FRONTEND_URL%' -TimeoutSec 2; if ($response.StatusCode -eq 200) { $ready = $true; break } } catch {}; Start-Sleep -Seconds 1 }; if ($ready) { exit 0 }; exit 1"
if errorlevel 1 (
	echo O site nao ficou pronto em 15 segundos. Confira a janela do servidor frontend.
	pause
	exit /b 1
)

start "" "%FRONTEND_URL%"
exit /b 0
