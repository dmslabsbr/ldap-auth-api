# Arquitetura da Solução

## Visão Geral
A aplicação é uma API em Python (FastAPI) que valida credenciais de usuários contra um diretório LDAP. Ela expõe um endpoint HTTP para outras aplicações consultarem se um par `username/senha` é válido, e aplica proteções de rate limiting para mitigar ataques de força bruta.

```
Cliente -> FastAPI (/auth/check) -> Serviço LDAP -> Servidor LDAP
                    |                          ^
                    +--> Rate Limiting --------+
```

## Componentes
- `app/main.py`: inicializa FastAPI, carrega `Settings`, configura logging, rotas `GET /` e `POST /auth/check`, injeta dependências.
- `app/config.py`: `Settings` via `pydantic-settings` lendo `.env`. Parâmetros de LDAP e rate limiting.
- `app/services/ldap_service.py`: encapsula autenticação LDAP (bind de serviço, busca DN, bind do usuário) com tratamento de erros.
- `app/rate_limit.py`: limitador de requisições em memória (janela deslizante) por chave.
- `app/templates/index.html`: UI simples que renderiza “versão: <x.y.z>”.
- `app/schemas.py`: modelos Pydantic para request/response do endpoint `/auth/check`.
- `scripts/bump_version.py`: script de auto-bump de `VERSION` acionado por pre-commit.
- `tests/`: testes unitários para presença de `VERSION`, HTML com “versão:” e rate limiting.

## Fluxo de Autenticação
1. Cliente chama `POST /auth/check` com `{ username, password }`.
2. Rate limiting por IP e por `username+IP` é verificado; se excedido, retorna `429`.
3. Serviço LDAP:
   - Faz bind com conta de serviço.
   - Busca DN do usuário por atributo configurável (`LDAP_SEARCH_ATTRIBUTE`).
   - Tenta bind com o DN e a senha informada.
4. Retorno JSON `{ authenticated: true|false }`, sem expor detalhes sensíveis.

## Rate Limiting
- Implementado por `SlidingWindowRateLimiter` com deques por chave (thread-safe). 
- Chaves usadas: `ip:{ip}` e `user_ip:{ip}:{username}`. 
- Limites e janelas parametrizados via env. 
- Observação: em ambientes com múltiplas réplicas, usar backend compartilhado (ex.: Redis).

## Configuração e Segurança
- Variáveis no `.env` (ex.: `LDAP_SERVER_URI`, `LDAP_BIND_DN`, `LDAP_BIND_PASSWORD`).
- Evita logar segredos. Respostas não expõem razões específicas para falhas.
- `LDAP_SEARCH_ATTRIBUTE` permite compatibilidade com AD (`sAMAccountName`) ou OpenLDAP (`uid`).

## Versionamento
- `VERSION` é a fonte única. 
- Hook `pre-commit` com `scripts/bump_version.py` auto-incrementa o patch quando arquivos além de `VERSION` mudam.
- A UI sempre exibe “versão: …”.

## Decisões Arquiteturais
- Simplicidade e clareza: separação de responsabilidades (config, serviço, API, rate limit).
- Testabilidade: serviço LDAP isolado e dependências injetáveis; testes unitários cobrindo UI e rate limit.
- Observabilidade mínima: logging padronizado; ruído do `ldap3` reduzido.

## Limitações Atuais
- Rate limiting em memória não suporta multi-instância sem backend distribuído.
- Ausência de autenticação no webservice; ideal usar API keys/JWT.
- Falta de métricas/tracing; recomendado Prometheus/OpenTelemetry.

## Como Rodar (resumo)
```powershell
python -m venv .venv
./.venv/Scripts/Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Endpoints
- `GET /`: HTML com “versão: …”.
- `POST /auth/check`: `{ username, password }` -> `{ authenticated: bool }`.
