# Contribuindo

Obrigado por contribuir! Siga os passos abaixo.

## Setup
```powershell
python -m venv .venv
./.venv/Scripts/Activate.ps1
pip install -r requirements.txt
pre-commit install
```

## Testes
```powershell
pytest -q
```

## Commits
- Use mensagens claras. Sugestão: `feat: ...`, `fix: ...`, `docs: ...`.
- O hook de versão atualizará `VERSION` quando houver mudanças relevantes.

## Pull Requests
- Garanta que os testes passam e que não há segredos incluídos ( `.env` é ignorado ).
- Descreva claramente o objetivo e impacto da mudança.
