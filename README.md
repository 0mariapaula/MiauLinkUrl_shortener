# MiauLink 🐾

Plataforma de encurtamento de URLs temática de gatos, desenvolvida com Python
e Flask.

Projeto de portfólio de **Maria Paula Ferreira Lins**, com factory Flask,
persistência relacional e autorização por proprietário. Meta: Release Candidate
local em SQLite; este repositório não comprova homologação ou publicação em produção.

## Funcionalidades

- Encurtamento anônimo e autenticado.
- Cadastro e login de usuários comuns.
- Conta administrativa separada.
- Painel **Meus links** com pesquisa, filtros e paginação.
- Códigos automáticos ou personalizados.
- Cópia dos links pessoais com feedback de sucesso ou falha.
- QR Codes para links próprios.
- Desativação e reativação de links.
- Expiração opcional de links.
- Estatísticas individuais e agregação diária de acessos.
- Preview sem requisições ao destino externo.
- Validação defensiva de URLs.

## Arquitetura

```text
miaulink/
├── config.py                 # configuração, sessões, limites e banco
├── extensions.py             # SQLAlchemy, migrações, CSRF e rate limit
├── forms.py                  # formulários Flask-WTF
├── models.py                 # User, AdminUser, Link e DailyStat
├── repositories/             # persistência e consultas por proprietário
├── routes/                   # endpoints públicos, usuários e administração
├── services/                 # regras de negócio de URLs
├── templates/                # páginas Jinja2
└── utils/                    # validação e autorização
migrations/                   # histórico Alembic/Flask-Migrate
```

## Configuração local

Configure a chave de sessão fora do código:

```powershell
# Em clone novo: py -3.14 -m venv .venv
# Não recrie um ambiente preexistente sem necessidade.
.\.venv\Scripts\Activate.ps1
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
$env:BASE_URL = "http://127.0.0.1:5000"
$env:SESSION_COOKIE_SECURE = "0"
```

Em produção, use um gerenciador de segredos e `SESSION_COOKIE_SECURE=1`. Não
versione `.env`, credenciais ou bancos locais.

## Execução

```powershell
python -m pip install -r requirements.txt
python -m flask --app app db upgrade
python -m flask --app app admin-create
python -m waitress --host=127.0.0.1 --port=5000 app:app
```

O comando `admin-create` cria a conta administrativa local solicitando a senha
sem armazená-la em texto puro. Usuários comuns criam suas próprias contas em
`/register`.

O banco padrão é `.data/miaulink.sqlite3`, ignorado pelo Git. O banco de
produção pode ser informado por `DATABASE_URL`.

Python 3.14 foi validado localmente. `.env.example` é somente uma referência
sanitizada: exporte as variáveis no shell; o projeto não carrega `.env`
automaticamente. `SECRET_KEY` é obrigatória fora de testes. Para desenvolver,
também é possível usar `python -m flask --app app run --host 127.0.0.1`.
No Linux/macOS, crie o ambiente com `python3.14 -m venv .venv` e ative com
`source .venv/bin/activate`; os demais comandos Python são iguais.

## Migrações

```powershell
python -m flask --app app db migrate -m "descrição da alteração"
python -m flask --app app db upgrade
python -m flask --app app db check
```

A migração `b97f5495141e` adiciona usuários, propriedade dos links, expiração,
estado ativo e estatísticas diárias. Os registros legados permanecem sem
proprietário e sem datas de acesso inventadas.

Desde esta fase, `original_url` não possui mais unicidade global. A mesma URL
pode gerar links independentes para usuários diferentes, com códigos e
estatísticas separados.

Antes de qualquer upgrade em dados existentes, verifique o destino de DATABASE_URL
e faça backup fora do Git. Não execute downgrade destrutivo. A suíte valida banco
vazio e atualização desde `98af1df77db8` com dados fictícios, sem tocar no banco local.

## Importação legada

O `urls.json` original permanece preservado como referência e não é usado como
persistência operacional:

```powershell
python scripts/import_legacy.py urls.json --dry-run
python scripts/import_legacy.py urls.json
```

## Segurança

- POSTs protegidos por CSRF.
- Senhas armazenadas como hashes.
- Autorização por proprietário em todas as rotas do painel.
- Estatísticas globais disponíveis somente para administradores.
- Cookies HttpOnly e SameSite=Lax.
- Rate limiting em cadastro, login, encurtamento e QR Code.
- Códigos personalizados limitados e protegidos contra rotas reservadas.
- Links expirados ou desativados não redirecionam nem contabilizam acessos.
- Não são armazenados IPs, localização ou identificadores de visitantes.

O limiter usa o endereço remoto transitoriamente como chave no backend configurado;
isso não representa analytics de visitantes. A política de URLs bloqueia destinos
locais identificáveis, mas não resolve DNS nem garante a reputação do destino.
O QR de um código existente contém somente a URL curta construída pela aplicação;
isso permite QR local sem liberar URLs privadas arbitrárias no QR público.

- Desenvolvedora: Maria Paula Ferreira Lins
- WhatsApp: 82 988251663
Em produção, o rate limiter deverá usar armazenamento compartilhado entre
processos. O servidor Flask de desenvolvimento não deve ser exposto
publicamente.

## Testes

```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m compileall -q miaulink tests scripts app.py main.py
python -m coverage run -m unittest discover -s tests -v
python -m coverage report
python -m unittest discover -s tests -v
python -m pip check
python -m pip_audit -r requirements.txt
```

Os testes usam bancos temporários, dados fictícios e não realizam requisições
externas reais.

O teste de runtime inicia Waitress somente em `127.0.0.1`, em porta temporária,
com banco e segredo fictícios; testa HTTP, cookies, CSRF, encurtamento, QR,
preview, resposta de redirecionamento e painel, sem seguir destinos externos.
O teste de concorrência usa oito trabalhadores e 40 acessos ao mesmo link,
conferindo total e estatística diária. Dias e expiração usam UTC; datas antigas
dos acessos legados não são reconstruídas.

Coverage.py inclui **todos os módulos de miaulink**, com branches e mínimo de 80%,
sem omissões de módulos. GitHub Actions executa instalação, Ruff, sintaxe,
unittest/cobertura, pip check e auditoria. Configuração local não comprova execução
remota do workflow. Consulte [PROGRESS.md](PROGRESS.md) para números e evidências
atuais e [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) para lançamento.

## Operação e limites de produção

Waitress é o servidor WSGI validado localmente. Para produção, são necessários:

- HTTPS no proxy frontal; `BASE_URL` pública HTTPS e `SESSION_COOKIE_SECURE=1`.
- Segredo forte estável, externo ao Git, sem debug e sem servidor Flask exposto.
- Configuração explícita de `TRUSTED_HOSTS` pela factory para o domínio escolhido;
  hoje o padrão permite somente localhost e 127.0.0.1. Não desabilite a validação.
- Configuração de proxy somente para cabeçalhos e proxies conhecidos; a aplicação
  não instala ProxyFix nem confia automaticamente em X-Forwarded-For.
- Banco persistente com backup e restauração testados; SQLite é adequado ao escopo
  local, com limite de escrita concorrente. PostgreSQL permanece não verificado.
- Armazenamento compartilhado do rate limiter via `RATELIMIT_STORAGE_URI`, com
  driver e serviço configurados e validados antes de múltiplas instâncias.

O backend `memory://` serve ao uso local, perde contadores ao reiniciar e não é
compartilhado. HSTS e proteção do transporte devem ser configurados no proxy.
Nenhuma infraestrutura externa foi criada ou publicada.

## Documentação técnica

[ARCHITECTURE.md](ARCHITECTURE.md) descreve camadas, modelos, rotas e limitações;
[ROADMAP.md](ROADMAP.md) define escopo e aceitação;
[AGENTS.md](AGENTS.md) orienta continuidade técnica.

## Débitos técnicos

- Não há recuperação de senha ou login social.
- PostgreSQL ainda não foi validado operacionalmente.
- Não há exclusão definitiva de links.
- Não há auditoria de eventos de autenticação.
- HTTPS, proxy, persistência e limiter compartilhado de produção ainda precisam de infraestrutura e validação.
- Revisão de HTML/CSS e testes de HTTP não substituem avaliação visual manual em dispositivos reais.
