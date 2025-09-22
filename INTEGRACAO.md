# Guia de Integração — LDAP Auth API

Este guia ajuda pessoas e agentes (IA) a integrarem-se rapidamente ao serviço de autenticação.

## Contrato (estável)
- Base URL: http://HOST:PORT
- Endpoint: `POST /auth/check`
- Request (JSON):
```json
{
  "username": "string",
  "password": "string"
}
```
- Response (JSON 200):
```json
{ "authenticated": true }
```
- Códigos relevantes:
  - 200: requisição processada; veja `authenticated`.
  - 429: limite de requisições excedido (IP ou usuário+IP). Aplique backoff.
  - 422: payload inválido (faltando campos).
  - 5xx: erro interno/transiente.

## Rate limiting (importante)
- Por IP: `rate_limit_ip_count/rate_limit_ip_window_seconds`.
- Por usuário+IP: `rate_limit_user_ip_count/rate_limit_user_ip_window_seconds`.
- Recomendações do cliente:
  - Faça no máximo 1 tentativa por credencial a cada alguns segundos.
  - Em 429, aguarde a janela (ex.: 60s) antes de tentar de novo.
  - Não faça retries para `authenticated=false` (credencial inválida) — isso não é erro transitório.

## Descoberta/Documentação
- OpenAPI: `GET /openapi.json` (ex.: http://localhost:8000/openapi.json)
- Swagger UI: `GET /docs` (ex.: http://localhost:8000/docs)
- Redoc: `GET /redoc` (ex.: http://localhost:8000/redoc)

Exemplos rápidos:
```bash
# Baixar o contrato OpenAPI em JSON
echo http://localhost:8000/openapi.json
curl -s http://localhost:8000/openapi.json -o openapi.json

# Abrir Swagger UI no navegador (substitua o host/porta conforme ambiente)
# http://localhost:8000/docs
```

## Exemplos

### curl
```bash
curl -s -X POST http://localhost:8000/auth/check \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice@empresa.com","password":"segredo"}'
```

### Python (httpx)
```python
import httpx

resp = httpx.post(
    "http://localhost:8000/auth/check",
    json={"username": "alice@empresa.com", "password": "segredo"},
    timeout=10.0,
)
resp.raise_for_status()
print(resp.json())  # {"authenticated": true|false}
```

### JavaScript (fetch)
```javascript
const res = await fetch("http://localhost:8000/auth/check", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ username: "alice@empresa.com", password: "segredo" }),
});
if (!res.ok) throw new Error(`HTTP ${res.status}`);
const data = await res.json();
console.log(data.authenticated);
```

## Boas práticas do cliente
- Timeout: 5–10s.
- Retries: apenas para 5xx e com jitter exponencial (não para 429, 4xx de payload ou `authenticated=false`).
- Telemetria: registre latência e taxas de erro por integração.
- Segurança: nunca registre a senha; registre apenas `authenticated` e metadados não sensíveis.

## Ambientes/Docker
- Em containers, publique a porta 8000 e aponte para `http://service-name:8000` na mesma rede do Compose/Kubernetes.
- Healthcheck disponível em `GET /healthz`.

## Geração de cliente via OpenAPI (opcional)
- Python: `pip install openapi-python-client` e rode `openapi-python-client generate --url http://HOST:PORT/openapi.json`.
- Java/TS/Outros: use `openapi-generator` com a URL do OpenAPI acima.

## Observações
- LDAP aceito: AD/OpenLDAP, com suporte a bind de serviço + busca DN ou bind direto (UPN/DOMAIN\\username) dependendo da configuração.
- Valor de `authenticated=false` significa credenciais inválidas, sem revelar detalhes sensíveis.
