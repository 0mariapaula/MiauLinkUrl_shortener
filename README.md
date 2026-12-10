# MiauLink 🐾

Encurtador de URLs temático de gatos, desenvolvido com Python e Flask.

## Funcionalidades

- Encurtamento e reutilização de URLs já cadastradas.
- Interface responsiva com mascote, tema claro e tema escuro.
- Preview local antes do redirecionamento, sem consultar o destino.
- Geração de QR Code para URLs HTTP/HTTPS válidas.
- Rate limit por IP.
- Validação defensiva de URLs, incluindo bloqueio de destinos locais e privados.
- Contagem de acessos.
- Estatísticas protegidas por autenticação administrativa.
- Persistência relacional com SQLAlchemy e SQLite local.

## Estrutura

```text
miaulink/
├── config.py                 # configuração, cookies, limites e banco
├── extensions.py             # SQLAlchemy, Flask-Migrate, CSRF e rate limit
├── forms.py                  # formulários Flask-WTF
├── models.py                 # Link e AdminUser
├── repositories/             # acesso ao banco de dados
├── routes/                   # Blueprints e endpoints HTTP
├── services/                 # regras de negócio e importação legada
├── templates/                # páginas Jinja2
└── utils/                    # validação e autorização
migrations/                   # histórico Alembic/Flask-Migrate
scripts/import_legacy.py      # importação explícita do urls.json
```

`app.py` usa `create_app()` e inicia o servidor somente em `127.0.0.1` quando
executado diretamente. `main.py` permanece como interface CLI compatível,
utilizando o mesmo serviço e repositório SQL.

## Configuração local

Defina uma chave de sessão fora do código. No PowerShell, para a sessão atual:

```powershell
$env:SECRET_KEY = "gere-uma-chave-aleatoria-com-pelo-menos-32-bytes"
$env:SESSION_COOKIE_SECURE = "0"
$env:BASE_URL = "http://127.0.0.1:5000"
```

Em produção, use uma chave secreta armazenada no gerenciador de segredos e
`SESSION_COOKIE_SECURE=1`. Nunca versionar `.env` ou credenciais.

## Execução local

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app app db upgrade
python -m flask --app app admin-create
python -c "from app import app; app.run(host='127.0.0.1', port=5000)"
```

O comando `admin-create` solicita usuário e senha sem armazenar a senha em
texto puro. A senha deve ter pelo menos 12 caracteres.

O banco SQLite padrão é `.data/miaulink.sqlite3`, ignorado pelo Git. Para
outro banco, defina `DATABASE_URL`; PostgreSQL pode ser utilizado futuramente
sem alterar a camada de persistência.

## Migrações

```powershell
python -m flask --app app db migrate -m "descrição da alteração"
python -m flask --app app db upgrade
```

As migrações ficam em `migrations/`. A migração `98af1df77db8` adiciona a
tabela de contas administrativas sem alterar os registros de links.

## Importação do legado JSON

O arquivo `urls.json` original não é modificado e deixou de ser a fonte de
persistência operacional. A importação é explícita, transacional e idempotente:

```powershell
python scripts/import_legacy.py urls.json --dry-run
python scripts/import_legacy.py urls.json
```

## Segurança

- O preview não realiza requisições HTTP, não busca títulos e não carrega
  recursos do destino.
- O endpoint `/stats` exige sessão administrativa.
- POSTs usam proteção CSRF.
- Cookies de sessão são HttpOnly e SameSite=Lax; Secure deve ser habilitado em
  HTTPS.
- O rate limiter usa memória local por padrão. Produção com múltiplos
  processos precisa de armazenamento compartilhado configurado por
  `RATELIMIT_STORAGE_URI`.
- O servidor de desenvolvimento não deve ser usado como servidor público.

## Testes

```powershell
python -m unittest discover -s tests -v
python -m pip check
```

Os testes usam bancos SQLite temporários, não fazem requisições externas e não
alteram o `urls.json` local.

## Riscos pendentes

Ainda não há recuperação de senha, cadastro público, gerenciamento individual
de usuários, proteção avançada contra SSRF baseada em resolução DNS ou
servidor WSGI de produção. Essas decisões permanecem fora desta fase.
