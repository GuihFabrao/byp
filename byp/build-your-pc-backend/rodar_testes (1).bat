@echo off
REM Coloque este arquivo dentro da pasta build-your-pc-backend e de dois cliques.
REM As saidas ficam na pasta "resultados" para voce colar nos relatorios.
REM Usa "python -m ..." para nao depender do PATH do Windows.

if not exist resultados mkdir resultados

echo Versao do Python:
python --version
python --version > resultados\instalacao.txt 2>&1

echo Instalando dependencias e ferramentas (pode demorar)...
python -m pip install -r requirements.txt >> resultados\instalacao.txt 2>&1
python -m pip install flake8 black isort pylint bandit pytest pytest-cov >> resultados\instalacao.txt 2>&1

echo.
echo === TESTE ESTATICO (recorte: auth, security, config) ===
python -m flake8 routers\auth.py security.py config.py --max-line-length=120 --count --statistics > resultados\flake8.txt 2>&1
python -m black --check --diff routers\auth.py security.py config.py > resultados\black.txt 2>&1
python -m isort --check-only --diff routers\auth.py security.py config.py > resultados\isort.txt 2>&1
python -m pylint routers\auth.py security.py config.py > resultados\pylint.txt 2>&1
python -m bandit -r routers\auth.py security.py config.py > resultados\bandit.txt 2>&1

echo.
echo === TESTE DINAMICO (pytest) ===
python -m pytest -v --tb=short > resultados\pytest_todos.txt 2>&1
python -m pytest -v -m auth > resultados\pytest_auth.txt 2>&1
python -m pytest --cov=. --cov-report=term-missing > resultados\cobertura.txt 2>&1

echo.
echo Pronto. Abra a pasta "resultados" e envie os arquivos (inclusive instalacao.txt).
pause
