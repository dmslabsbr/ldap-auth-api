# Próximos Passos

Este documento lista recomendações não executadas que podem evoluir a solução.

## Escalabilidade e Confiabilidade
- [ ] Substituir rate limiting em memória por backend distribuído (Redis) usando chaves `ip:{ip}` e `user_ip:{ip}:{username}` com TTL. 
- [ ] Parametrizar limites por cliente/integração (API keys) e aplicar limites dedicados por chave.
- [ ] Adicionar health/readiness (`/healthz`, `/readyz`) e endpoint de métricas (`/metrics`) para Prometheus.
- [ ] Implementar tracing com OpenTelemetry (HTTP server e chamadas LDAP) e logs estruturados (JSON) para observabilidade.

## Segurança
- [ ] Autenticação no webservice (API Key/JWT) e autorização por escopo (ex.: apenas acesso ao `/auth/check`).
- [ ] Rate limit por chave de API, detecção e bloqueio de IPs maliciosos.
- [ ] Secret management via variáveis seguras (Azure Key Vault, AWS Secrets Manager, HashiCorp Vault).
- [ ] Hardening de HTTP headers (SecurityMiddleware, CSP) e validação adicional de inputs.

## Resiliência LDAP
- [ ] Pool de conexões, timeouts refinados, fallback para servidores secundários.
- [ ] Circuit breaker e política de retry exponencial (com jitter) para erros transitórios.
- [ ] Caching de DN por `username` com TTL curto, evitando buscas repetitivas.

## Experiência de Desenvolvedor
- [ ] CI/CD: pipeline com `pytest`, `ruff`/`flake8`, `mypy`, e execução de hook de versão.
- [ ] Dockerfile com multi-stage build e `docker-compose` (incluindo Redis opcional).
- [ ] Makefile/Invoke para comandos comuns (run, test, lint, format, release).

## Domínio e Extensões
- [ ] Suporte a múltiplos diretórios (ex.: AD e OpenLDAP) selecionáveis por env.
- [ ] Modo “shadow auth”: encaminhar para um provedor secundário em caso de erro.
- [ ] Auditoria: trilhas de acesso e alertas para padrões suspeitos.

## Versionamento e Qualidade
- [ ] Enriquecer o hook para bump automático de minor/major com base em convenções de commit.
- [ ] Testes de integração reais contra LDAP de homologação.
- [ ] Documentar runbooks e SLOs (latência, disponibilidade, taxa de erro).
