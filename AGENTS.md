# MiauLink 2.0 — instruções operacionais

Projeto de portfólio de Maria Paula Ferreira Lins: encurtador Flask modular com persistência relacional, autenticação, autorização e interface própria. Preserve nome, mascote, identidade visual e funcionalidades aprovadas. Não ampliar para plataforma comercial.

## Início de cada execução

Leia este arquivo, eventuais `AGENTS.override.md` aplicáveis, `PROGRESS.md`, `ROADMAP.md` e `ARCHITECTURE.md`; consulte também README, configuração, dependências e código afetado. Confira raiz, branch, HEAD, status, staged, unstaged e não rastreados antes de editar. O repositório prevalece sobre relatos. Não sobrescreva mudanças desconhecidas. Use os estados VERIFICADA, RELATADA, PENDENTE, BLOQUEADA e EM ANDAMENTO conforme definidos no ROADMAP.

## Autonomia e limites

Goal Mode foi explicitamente ativado em 2026-12-14 para entregar a RC local. A restrição documental da migração inicial encerrou-se; prossiga autonomamente dentro do ROADMAP.

Após ativação, avance automaticamente nas tarefas obrigatórias da meta local do ROADMAP: inspeção, implementação, correções, dependências estritamente necessárias no ambiente virtual, testes isolados, lint, cobertura, auditoria e documentação. Não exigir aprovação por fase. Checkpoints Git locais são autorizados somente para mudanças conhecidas, revisadas e validadas; nunca incluir alterações alheias por conveniência. Atualize PROGRESS a cada checkpoint ou interrupção, preservando entradas anteriores.

Proibidos: push, PR remoto, release, deploy, merge automático na main, reescrita de histórico, reset/clean destrutivos, exclusão de dados reais/legados/ambientes existentes, migrações destrutivas em banco real, contas ou serviços pagos, contorno de negativas de permissão e exposição externa do servidor de desenvolvimento. Não versionar segredos, `.env` real ou bancos. Credenciais históricas encontradas devem ser comunicadas de forma sanitizada, sem reprodução nem reescrita do Git; aguardar decisão de remediação.

## Arquitetura e segurança

- Manter `create_app`, blueprint `web`, extensões independentes, serviço de URLs, repositório SQL, modelos e templates Jinja2. Detalhes em ARCHITECTURE.
- Respeitar convenções existentes, usar alterações pequenas e dependências justificadas. Manter unittest; adicionar testes de comportamento e regressão onde necessário.
- CSRF deve continuar ativo na aplicação e nos testes de segurança. Fixtures de regras de negócio já o desativam apenas em bancos temporários; não ampliar isso para ocultar regressões.
- Autorizar operações por proprietário; estatísticas globais apenas administrativas. Não restaurar histórico global público.
- Validar HTTP/HTTPS e revalidar antes de redirecionar; não adicionar busca externa no preview. Códigos globalmente únicos; URL original pode repetir entre contas.
- Manter contadores consistentes e datas legadas desconhecidas, sem inventar estatísticas diárias antigas. Não coletar/persistir IP, geolocalização ou identificadores de visitantes sem autorização específica. O limiter atual usa endereço remoto transitoriamente como chave.
- Não enfraquecer autenticação, validação, CSRF ou cobertura para passar verificações. Usar somente dados fictícios e bancos temporários para testes e migrações de validação.

## Comandos existentes (PowerShell, raiz do projeto)

Usar explicitamente `.\.venv\Scripts\python.exe` (Python 3.14.10 verificado). Não recriar nem excluir `.venv` ou `venv` existentes.

```powershell
# Instalação: após ativação da meta, se necessária
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Validação isolada, sem gerar bytecode
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -m pip check
# Execução local: SECRET_KEY deve vir de ambiente seguro
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1
# Inspeção do histórico de migrações
.\.venv\Scripts\python.exe -m flask --app app db heads
.\.venv\Scripts\python.exe -m flask --app app db history
# Comandos disponíveis que escrevem no banco selecionado: conferir destino antes
.\.venv\Scripts\python.exe -m flask --app app db upgrade
.\.venv\Scripts\python.exe -m flask --app app db check
.\.venv\Scripts\python.exe -m flask --app app admin-create
.\.venv\Scripts\python.exe scripts/import_legacy.py urls.json --dry-run
```

`db upgrade`, `admin-create` e importação real não fazem parte desta migração documental. Para validação, configurar explicitamente SQLite temporário via factory ou `DATABASE_URL`, nunca usar por acidente `.data/miaulink.sqlite3`. `db migrate -m "descrição"` existe, mas gera arquivo e deve ter revisão manual. Não executar downgrade em dados reais.

Ferramentas em `requirements-dev.txt`: Ruff, Coverage.py e pip-audit. Usar o Python do ambiente para `-m ruff check .`, `-m coverage run -m unittest discover -s tests -v`, `-m coverage report`, `-m compileall -q miaulink tests scripts app.py main.py` e `-m pip_audit -r requirements.txt`. Cobertura mínima: 80% de todo miaulink, incluindo branches, sem omissões artificiais. Workflow em `.github/workflows/quality.yml`. Waitress está em requirements.txt: `python -m waitress --host=127.0.0.1 --port=5000 app:app`.

## Conclusão e interrupção

Concluir a meta somente quando todos os critérios obrigatórios do ROADMAP tiverem evidências executadas e documentação consistente. PostgreSQL é condicional à disponibilidade de ambiente isolado e não deve bloquear a RC SQLite. Interromper ações dependentes de autorização/infraestrutura ausente, risco de dados, alterações desconhecidas conflitantes ou negativa de permissão; registrar bloqueio e continuar tarefas independentes autorizadas. Conferir RELEASE_CHECKLIST.md e registrar evidências em PROGRESS.
