# MiauLink 2.0 — arquitetura verificada

Atualizada em 2026-12-14, America/Fortaleza, sobre `feature/product-evolution`, a partir do HEAD inicial `835c9ee`. Evolução da Fase 6 consolidada na RC local; checkpoints e evidências em PROGRESS e ROADMAP. Descrição de implementação não equivale a certificação de segurança ou produção.

Contexto permanente: [AGENTS.md](AGENTS.md), [ROADMAP.md](ROADMAP.md) e [PROGRESS.md](PROGRESS.md).

## Stack e organização

**VERIFICADA:** Python 3.14.10 em `.venv` (sem system-site-packages); Flask 3.1.3, Flask-Limiter 4.1.1, Flask-Migrate 4.1.0, Flask-SQLAlchemy 3.1.1, Flask-WTF 1.2.2, `qrcode[pil]` 8.2 e Waitress 3.0.2 são as sete dependências diretas de execução. Instalados também SQLAlchemy 2.1.10, Alembic 1.20.1, Werkzeug 3.1.9, Jinja2 3.1.6, WTForms 3.3.2 e Pillow 13.0.0; versões transitivas não estão em lock. Ruff 0.17.7, Coverage.py 7.18.0 e pip-audit 2.10.1 estão em requirements-dev.txt. SQLite operacional; PostgreSQL não validado.

```text
app.py                       entrada WSGI e execução local
main.py                      CLI de compatibilidade
miaulink/
  __init__.py                create_app, headers, erros, CLI admin-create
  config.py                  configuração centralizada
  extensions.py              db, migrate, csrf, limiter
  forms.py                   formulários Flask-WTF
  models.py                  Link, User, AdminUser, DailyStat
  routes/web.py              blueprint web e adaptação HTTP
  services/url_service.py    validação, códigos, deduplicação e acessos
  services/legacy_import.py  importação transacional de JSON
  repositories/              SQL operacional; JSON residual
  utils/                    validação de URL e autorização
  templates/                 páginas Jinja2
migrations/                  env Alembic e três revisões
scripts/import_legacy.py     CLI de importação
tests/                       unittest, sete módulos
static/                      CSS, mascote, ícones, sitemap e verificação
public/robots.txt            arquivo servido por rota
.data/                       banco local ignorado
urls.json                    legado ignorado, preservado
.venv/ e venv/               ambientes locais ignorados, preservados
```

`create_app(config=None)` carrega Config e overrides, exige SECRET_KEY fora de TESTING, valida BASE_URL admitindo endereço privado para uso local, inicializa extensões, injeta repositório e serviço em `app.extensions` e registra `web_bp`. Para SQLite, pode criar diretório pai do banco. Não cria tabelas automaticamente: esquema vem de migrações. Tratadores fornecem 400/403/404/429/500 e rollback no erro 500.

Rotas adaptam formulários e respostas; serviços cuidam de regras de URLs; repositórios consultam e persistem modelos. A separação não é absoluta: autenticação, algumas alterações e consultas de estatísticas são feitas diretamente nas rotas. `UserRepository` existe, mas os fluxos HTTP atuais usam o ORM diretamente. `JsonUrlRepository` permanece no código, sem uso pela factory operacional. `main.py` reutiliza a aplicação e SQL, mas ainda possui saída de URL de exemplo fixa e utilitários de escrita; não equivale ao fluxo HTTP protegido completo.

## Encurtamento, preview e acessos

`GET/POST /` mantém encurtamento anônimo (`owner_id=None`), inclusive quando há sessão de usuário. Criação pessoal acontece em `GET/POST /links/new`. `UrlService.shorten` valida URL e código opcional; reutiliza URL do mesmo proprietário somente se o link estiver ativo, sem expiração e não houver nova expiração ou código personalizado. Não deduplica entre contas. Uma busca pode encontrar primeiro um link indisponível e criar um novo mesmo existindo outro reutilizável; isso não afeta isolamento nem disponibilidade.

Códigos automáticos: seis caracteres alfanuméricos usando `secrets`; até 20 tentativas com rollback em colisões. Personalizados: 3–32 caracteres ASCII alfanuméricos, hífen ou underscore, com lista de rotas reservadas, incluindo `my-stats`. Teste compara a reserva com as rotas fixas de primeiro nível. Banco impõe unicidade global de código; não impõe unicidade global de URL original. URL curta usa BASE_URL mais caminho de redirecionamento.

`GET /<codigo>` mostra preview local com domínio e URL escapados, sem buscar conteúdo externo nem incrementar contador. `POST /<codigo>/go` exige CSRF, revalida destino e disponibilidade, registra acesso e responde 302. Desconhecido recebe 404; expirado ou desativado, 410; destino reprovado, 403.

`record_access` encerra transação de leitura com rollback e inicia escrita. UPDATE condicional de link ativo/não expirado incrementa total em SQL e retorna ID/URL. Esse write serializa os escritores do mesmo link antes do UPDATE/INSERT diário, na mesma transação. Testes verificam 40 acessos por oito trabalhadores e rollback do total se a escrita diária falha. SQLite requer suporte a RETURNING (>=3.35). Não equivale a teste de carga de produção ou validação PostgreSQL.

Estatísticas diárias usam `datetime.now(timezone.utc).date()`, alinhadas à criação/expiração em UTC. Input de expiração sem timezone é tratado como UTC e rotulado assim na interface. Links legados mantêm contagem total antiga, sem atribuir datas a esses acessos: soma diária não precisa igualar o total legado.

## Autenticação, autorização e rotas

Contas comuns em `users`, administradores em `admin_users`, sem herança ou campo de papel compartilhado. Cadastro normaliza username para minúsculas; aceita 3–128 caracteres de letras ASCII, números ou underscore e senha de 12–256 caracteres. Hashes gerados/verificados por Werkzeug. Login administrativo exige conta ativa; comando `admin-create` solicita senha oculta e confirmação, mínimo de 12 caracteres, sem conta padrão.

Após login/cadastro, sessão é limpa e recebe `user_id` ou `admin_id`. Decorators reconsultam a conta em cada acesso protegido, exigindo administrador ativo ou usuário existente. Logout limpa sessão por POST; GET não encerra sessão e pode cair na rota genérica de código. Métodos pessoais consultam o link por ID e proprietário e retornam 404 para recurso alheio. Estatísticas globais ficam restritas ao administrador.

| Rotas | Métodos / responsabilidade |
| --- | --- |
| `/register`, `/login`, `/admin/login` | GET/POST, formulários de autenticação |
| `/logout`, `/admin/logout` | POST, encerrar sessão |
| `/dashboard` | GET, busca por URL/código, filtros active/expired/disabled, paginação de 10 |
| `/links/new` | GET/POST, criação pessoal |
| `/links/<int:link_id>/deactivate`, `/reactivate` | POST, mudar estado; expirado não reativa |
| `/links/<int:link_id>/qr`, `/stats` | GET, QR PNG e estatísticas do próprio link |
| `/my-stats` | GET, totais, cinco links mais acessados e agregação diária do proprietário |
| `/stats` | GET, estatísticas globais administrativas |
| `/qr` | GET, PNG para URL validada recebida em query string |
| `/robots.txt`, `/sitemap.xml`, `/google6af16fcaec3b096b.html` | GET, arquivos existentes |

Templates incluem layout base, início, autenticação, dashboard, criação, preview, estatísticas e erros. CSS e imagens preservam identidade e mascote. Tema usa localStorage e JavaScript inline. Dashboard oferece cópia por static/copy.js com feedback aria-live e alternativa textual se Clipboard falhar. POSTs de estado possuem input CSRF. QR público aceita URL validada ou código existente; neste último caso constrói a URL internamente, permitindo origem local sem liberar destinos privados arbitrários. QR próprio exige proprietário. HTML/CSS recebeu labels, foco visível e contenção de tabela no viewport; revisão visual manual não realizada.

## Modelos, relacionamentos e migrações

- `Link` / `links`: ID, short_code único indexado (64 no banco), original_url indexada não única, click_count >=0, owner_id opcional referenciando users, expires_at opcional, is_active, created_at/updated_at opcionais. Código não vazio por constraint.
- `User` / `users`: username único indexado, password_hash, criação/atualização.
- `AdminUser` / `admin_users`: username único indexado, password_hash, criação, is_active.
- `DailyStat` / `daily_stats`: link_id referenciando links, stat_date, access_count >=0; unicidade `(link_id, stat_date)`. Relacionamentos declarados por FKs, sem propriedades ORM relationship.

Sequência única verificada: `48e796e63238` cria links; `98af1df77db8` cria administradores; `b97f5495141e` cria usuários/estatísticas, adiciona propriedade/expiração/estado e remove unicidade global da URL. Última revisão está não rastreada no working tree inicial. Banco local já se encontra nela. Upgrade completo em SQLite temporário passou e `flask_migrate.check()` não detectou novas operações. Downgrade final contém remoções e recriação de unicidade que podem perder dados/falhar com URLs repetidas: nunca executar em dados reais.

Importador lê JSON legado em formato string ou objeto com `url`/`acessos`, normaliza e valida estrutura/contador; não substitui a política de destinos HTTP. Rejeita duplicações de URL dentro do legado e conflitos com banco; importa em transação, usa NULL explícito para datas históricas desconhecidas e rollback em dry-run/erro. Idempotência testada com dados fictícios. Conflitos de URL são restritos aos links sem proprietário, permitindo mesma URL em conta distinta. Reimportação após mudança real de contador acusa conflito por design conservador. Original preservado: cinco registros; banco local: cinco links correspondentes. Nenhuma reimportação real executada.

## Configuração e segurança

| Variável de ambiente | Comportamento atual, sem segredos |
| --- | --- |
| `SECRET_KEY` | Obrigatória fora de testes; ausência em TESTING gera chave efêmera. |
| `DATABASE_URL` | URI SQLAlchemy; padrão SQLite absoluto em `.data/miaulink.sqlite3`. |
| `BASE_URL` | Origem usada nos links; padrão `http://127.0.0.1:5000`, sem barra final. |
| `SESSION_COOKIE_SECURE` | `1` habilita Secure; padrão `0` para HTTP local. |
| `RATELIMIT_STORAGE_URI` | Padrão `memory://`; produção precisa armazenamento compartilhado. |

Configurações por código/factory: HttpOnly, SameSite=Lax, CSRF habilitado com prazo de 3600s, limite de URL de 2048, TRUSTED_HOSTS restrito a `127.0.0.1` e `localhost`, limites padrão de 100/hora e headers do limiter. Não existe carregamento automático de `.env` implementado no projeto; não presumir isso. Hosts de produção exigem override explícito de configuração, sem variável própria atual.

Validação rejeita esquemas fora de HTTP/HTTPS, userinfo, portas inválidas, controles, localhost, `.local` e IPs privados/reservados identificáveis via `ipaddress`. Não resolve DNS nem garante segurança de conteúdo do destino; não elimina toda forma de abuso. Preview não efetua requisições externas server-side.

CSRFProtect global protege POSTs. Limites explícitos: início POST 10/min, cadastro/login comum e administrativo POST 5/min, QR público 30/min; demais endpoints recebem limite padrão. Limiter usa `get_remote_address` como chave, mantida no backend de limitação: não há modelo de visitantes ou coleta de geolocalização, mas não afirmar ausência absoluta de uso de IP. Não alterar esse escopo de coleta sem autorização.

Headers: nosniff, DENY, no-referrer e CSP self com data em imagens e unsafe-inline para estilos/scripts existentes. Não há HSTS ou configuração de proxy implementados. Jinja aplica escape por padrão; revisar usos explícitos de `safe`. Sem recuperação de senha, login social, exclusão definitiva ou auditoria persistente de autenticação.

## Testes e operação

35 unittest aprovados: aplicação/importação, migração vazia, produto, segurança, operações/upgrade anterior, concorrência/rollback e HTTP real com Waitress. Cobertura final 92%, também em ambiente limpo. Bancos SQLite temporários e dados fictícios. Fixtures de negócio desativam controles apenas para testes isolados; testes de segurança/runtime mantêm CSRF e limiter. UpgradeTests verifica contagem legada/NULLs/índices/FKs e ausência de drift. Detalhes em PROGRESS.

Coverage.py mede todos os módulos de miaulink, incluindo branches, sem omissões: mínimo 80%. Ruff verifica E4/E7/E9/F e ordenação de imports. GitHub Actions executa instalação, pip check, Ruff, compileall, unittest/cobertura e pip-audit. get_engine deprecado foi substituído por db.engine. Resultados e reprodução limpa em PROGRESS; CI remoto não executado.

`app.py` expõe `app` para WSGI. Waitress 3.0.2 foi validado em subprocesso somente em 127.0.0.1 com porta/banco temporários, sem seguir redirecionamentos externos. Produção ainda exige HTTPS/proxy, hosts permitidos, segredo externo, banco persistente e limiter compartilhado. README e RELEASE_CHECKLIST detalham operação e limites. Não há deploy autorizado; badges e arquivos estáticos não comprovam infraestrutura ativa.
