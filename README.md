# LDAP Auth API

Este projeto fornece uma API em Python (FastAPI) para validar credenciais contra um servidor LDAP. Inclui proteção contra força bruta via rate limiting (por IP e por usuário+IP), versionamento visível via arquivo `VERSION` e testes básicos.

## Requisitos
- Python 3.11+
- Git (opcional, para hook de versão)

## Ambiente virtual (Windows PowerShell)
```powershell
python -m venv .venv
./.venv/Scripts/Activate.ps1
pip install -r requirements.txt
```

## Configuração
- Copie `.env.example` para `.env` e ajuste valores de LDAP e limites.
- O app lê o arquivo `VERSION` como fonte única da versão.

## Executando
```powershell
uvicorn app.main:app --reload
```
Abra http://127.0.0.1:8000 e verifique que o HTML mostra "versão: <x.y.z>".

## Endpoints
- `GET /`: HTML simples com a versão atual.
- `POST /auth/check`: body JSON `{ "username": "...", "password": "..." }` retorna `{ "authenticated": true|false }`.

## Testes
```powershell
pytest -q
```

## Rate limiting
- Limites em memória (por IP e por usuário+IP). Para múltiplas réplicas, utilize um backend compartilhado (p.ex. Redis) em implementações futuras.

## Versionamento e hook
- O arquivo `VERSION` é a fonte de verdade. Para auto-incremento de patch em commits:
```powershell
pre-commit install
```
- Ao commitar mudanças (além de `VERSION`), o hook atualiza `VERSION` automaticamente.

## Variáveis de ambiente
Veja `.env.example` para opções disponíveis (LDAP e limites).

## Docker

### Build
```powershell
$VERSION = Get-Content VERSION | Select-Object -First 1
docker build --build-arg VERSION=$VERSION -t ldap-auth-api:$VERSION .
```

### Run (carregando variáveis do host)
```powershell
# Exemplo: passando envs necessários diretamente (valores fictícios)
$env:LDAP_SERVER_URI = "ldap://ldap.example.com:389"
$env:LDAP_USE_SSL = "false"
$env:LDAP_USER_BASE_DN = "dc=example,dc=com"
$env:LDAP_SEARCH_ATTRIBUTE = "sAMAccountName"
$env:LDAP_DOMAIN = "example.com"

docker run --rm -p 8000:8000 `
  -e LDAP_SERVER_URI -e LDAP_USE_SSL -e LDAP_USER_BASE_DN -e LDAP_SEARCH_ATTRIBUTE -e LDAP_DOMAIN `
  ldap-auth-api:$VERSION
```

- Acesse: http://localhost:8000
- Healthcheck: http://localhost:8000/healthz

### docker-compose
```powershell
# Opcional: definir APP_VERSION para rotular a imagem
$env:APP_VERSION = (Get-Content VERSION | Select-Object -First 1)

docker compose up --build
```

- O compose carrega variáveis do `.env`, expõe `8000:8000` e define healthcheck.

## Publicação no GitHub
```powershell
# dentro da pasta do projeto
git init
git add -A
$VERSION = Get-Content VERSION | Select-Object -First 1
git commit -m "chore: initial public release (v$VERSION)"
# substitua pela URL do repositório que você criou no GitHub
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/ldap-auth-api.git
git push -u origin main
```
