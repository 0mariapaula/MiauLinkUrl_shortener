[![Deploy on Render](https://img.shields.io/badge/Deploy%20on-Render-46b1e6?logo=render&logoColor=white)](https://render.com/)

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
- Persistência local em JSON.

## Estrutura

```text
miaulink/
├── config.py                 # caminhos e configurações
├── extensions.py             # extensões Flask
├── repositories/             # persistência em JSON
├── routes/                   # Blueprints e endpoints HTTP
├── services/                 # regras de negócio
├── templates/                # páginas Jinja2
└── utils/                    # validações e utilitários
```

`app.py` permanece como ponto de entrada compatível e usa `create_app()`.
`main.py` permanece como uma interface CLI de compatibilidade, reutilizando o
serviço e o repositório da aplicação Flask.

## Execução local

No PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -c "from app import app; app.run(host='127.0.0.1', port=5000)"
```

Acesse `http://127.0.0.1:5000`.

O comando acima mantém a aplicação acessível somente localmente.

## Testes

```powershell
python -m unittest discover -s tests -v
python -m pip check
```

Os testes usam arquivos JSON temporários e simulam as requisições externas do
preview. O `urls.json` local não é alterado pelos testes.

## Dados locais

O arquivo `urls.json` é usado somente como armazenamento local durante esta
etapa e não deve ser versionado. A persistência continua sendo baseada em JSON;
uma migração para banco de dados pertence a uma etapa futura.

## Segurança

O projeto ainda possui limitações conhecidas no preview, no armazenamento em
memória do rate limit, na ausência de autenticação para estatísticas e no uso do
servidor de desenvolvimento. Esses pontos permanecem documentados para fases
posteriores e não foram ampliados nesta refatoração.
