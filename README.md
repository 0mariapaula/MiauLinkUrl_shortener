# MiauLink 🐾

Encurtador de URLs temático de gatos, desenvolvido com Python e Flask.

## Funcionalidades

- Encurtamento e reutilização de URLs já cadastradas.
- Interface responsiva com mascote, tema claro e tema escuro.
- Histórico dos últimos links encurtados.
- Preview do destino antes do redirecionamento.
- Geração de QR Code.
- Rate limit por IP.
- Validação básica de URLs HTTP e HTTPS.
- Contagem de acessos.
- Persistência relacional com SQLAlchemy e SQLite local.

## Estrutura

```text
miaulink/
├── config.py                 # configuração da aplicação e do banco
├── extensions.py             # SQLAlchemy, Flask-Migrate e rate limit
├── models.py                 # modelo relacional Link
├── repositories/             # acesso ao banco de dados
├── routes/                   # Blueprints e endpoints HTTP
├── services/                 # regras de negócio e importação legada
├── templates/                # páginas Jinja2
└── utils/                    # validações e utilitários
migrations/                   # histórico Alembic/Flask-Migrate
scripts/import_legacy.py      # importação explícita do urls.json
```

`app.py` permanece como ponto de entrada compatível e usa `create_app()`.
`main.py` permanece como interface CLI de compatibilidade, utilizando o mesmo
serviço e repositório SQL da aplicação Flask.

## Execução local

No PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app app db upgrade
python -c "from app import app; app.run(host='127.0.0.1', port=5000)"
```

Acesse `http://127.0.0.1:5000`. O host configurado mantém a aplicação
acessível somente localmente.

O banco SQLite padrão é `.data/miaulink.sqlite3`. Essa pasta é local e
ignorada pelo Git. Para outro banco, defina `DATABASE_URL`; por exemplo, uma
URL PostgreSQL pode ser usada futuramente sem alterar o código de persistência.

## Migrações

```powershell
python -m flask --app app db migrate -m "descrição da alteração"
python -m flask --app app db upgrade
```

As migrações versionadas ficam em `migrations/`. A migração inicial cria a
tabela `links` com índices únicos para `short_code` e `original_url`.

## Importação do legado JSON

O arquivo `urls.json` original não é modificado e deixou de ser a fonte de
persistência operacional. A importação é explícita, transacional e idempotente:

```powershell
python scripts/import_legacy.py urls.json --dry-run
python scripts/import_legacy.py urls.json
```

`--dry-run` valida e resume a operação sem gravar registros. Reexecuções
idênticas são ignoradas; divergências geram conflito e não são sobrescritas
silenciosamente.

## Testes

```powershell
python -m unittest discover -s tests -v
python -m pip check
```

Os testes usam bancos SQLite temporários e simulam as requisições externas do
preview. O `urls.json` local não é alterado pelos testes.

## Segurança e débitos conhecidos

O projeto ainda possui limitações conhecidas no preview, no armazenamento em
memória do rate limit, na ausência de autenticação para estatísticas e no uso
do servidor de desenvolvimento. Esses pontos permanecem documentados para
fases posteriores e não foram ampliados nesta fase.
