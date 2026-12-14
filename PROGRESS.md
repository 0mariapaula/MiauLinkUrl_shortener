# MiauLink 2.0 — memória operacional

Preservar registros anteriores e acrescentar novas inspeções/checkpoints. Estados conforme ROADMAP. Não registrar segredos, URLs privadas ou credenciais.

## 2026-12-14 — migração inicial de contexto (America/Fortaleza)

**VERIFICADA:** raiz `C:/Users/0mari/OneDrive/Área de Trabalho/MiauLinkUrl_shortener`; branch `feature/product-evolution`; HEAD completo `835c9eea3971d0090f7e3003552d02a99814edd8` (`chore: include administrative users migration`). Nenhum commit realizado nesta execução. Goal Mode não ativado; implementação das próximas fases aguarda ativação explícita.

### Estado inicial preservado

Nada staged. Dez arquivos rastreados modificados, com diff inicial de 506 inserções e 112 exclusões:

```text
README.md
miaulink/config.py
miaulink/forms.py
miaulink/models.py
miaulink/repositories/sql_repository.py
miaulink/routes/web.py
miaulink/services/url_service.py
miaulink/templates/index.html
miaulink/templates/login.html
miaulink/utils/auth.py
```

Oito arquivos não rastreados preexistentes:

```text
miaulink/templates/dashboard.html
miaulink/templates/link_form.html
miaulink/templates/link_stats.html
miaulink/templates/register.html
miaulink/templates/unavailable.html
miaulink/templates/user_stats.html
migrations/versions/b97f5495141e_add_users_ownership_expiration_and_.py
tests/test_product.py
```

Branches locais: feature/database, feature/product-evolution, feature/security, main, refactor/architecture e refactor/foundation. Checkpoints históricos encontrados: `a08cfe1`, `b9bbbd5`, `bc166c5`, `d8b1b47`, `835c9ee`. Nenhum AGENTS/AGENTS.override encontrado no projeto ou nos diretórios ancestrais consultados; nenhum dos quatro documentos solicitados existia. Histórico desses documentos e de configurações de qualidade consultado sem entradas. README já descreve produto, execução e limitações. Documentação residual de mascote, badge e migrações inspecionada.

### Inspeção e validações executadas

Comandos locais, sem abrir servidor externo ou instalar dependências:

| Verificação | Resultado real |
| --- | --- |
| `Get-Location`, `git rev-parse --show-toplevel`, `git branch --show-current`, `git rev-parse HEAD` | Raiz, branch e HEAD confirmados acima. |
| `git status --short`, `git diff --stat`, `git diff --cached --stat`, `git ls-files`, `git log -8 --oneline`, `git branch --list` | Working tree inventariado; staged vazio; histórico/branches confirmados. |
| `rg --files`, busca de AGENTS/overrides e configurações; leitura de código, templates, migrações, testes, docs e `.gitignore` | Arquitetura registrada em ARCHITECTURE; nenhuma configuração Ruff/Coverage/CI encontrada. |
| `.venv/Scripts/python.exe --version`, leitura pyvenv.cfg e `-m pip list` | Python 3.14.10, ambiente sem system-site-packages, versões registradas em ARCHITECTURE. Python do PATH aponta para instalação Python314; usado explicitamente o executável do projeto. |
| `.venv/Scripts/python.exe -B -m unittest discover -s tests -v` | **18 testes, 4,766s, OK**. Oito aplicação/importação, um migração, quatro produto, cinco segurança. |
| `.venv/Scripts/python.exe -B -m pip check` | `No broken requirements found.` |
| Script Python por stdin com `ast.parse` | Sintaxe válida em 27 arquivos próprios (app, main, pacote, scripts, testes e migrações), sem compileall/bytecode novo. |
| Script com `importlib.util.find_spec` | Ruff, coverage, pip_audit, psycopg, psycopg2, waitress e gunicorn ausentes de `.venv`. |
| SQLite local aberto com URI `mode=ro`, `PRAGMA integrity_check` e consultas agregadas | Integridade `ok`; tabelas admin_users, alembic_version, daily_stats, links, users; revisão `b97f5495141e`; cinco links. JSON original contém cinco registros; todos encontrados por código e URL, com contagem não inferior à legada. Nenhum conteúdo privado impresso. |
| Script via stdin usando TemporaryDirectory, factory TESTING, `flask_migrate.upgrade()` e `flask_migrate.check()` | Banco SQLite novo percorreu `48e796e63238 -> 98af1df77db8 -> b97f5495141e`; tabelas/head conferidos; `No new upgrade operations detected.` Banco real não migrado. |
| Sondagens com cliente Flask, banco temporário e CSRF habilitado | Cadastro/criação retornaram 302; formulário renderizado de desativação sem input CSRF e submissão sem campo retorna 400. QR para origem loopback padrão retorna 400. `validate_custom_code('my-stats')` retorna True. Nenhum controle de clipboard/Copiar no HTML do dashboard. |

**Cobertura:** não medida; não declarar 80% atingidos. **Lint/pip-audit:** não executados, ferramentas ausentes. **PostgreSQL:** não validado; sem driver no ambiente auditado e sem ambiente isolado configurado verificado. **CI:** configuração ausente, execução remota não realizada. **Reprodução limpa:** pendente; ambiente existente foi usado. Warning de depreciação de `get_engine` em migrations/env.py registrado, sem impedir a suíte.

### Problemas encontrados e decisões

- **VERIFICADA:** token da desativação é renderizado como texto, não como input. Testes de produto desativam CSRF e deixam passar essa falha. Correção e teste com CSRF real são a próxima tarefa prioritária (P1).
- **VERIFICADA:** QR público da homepage rejeita a URL local padrão. Corrigir de forma delimitada, sem liberar URLs privadas arbitrárias (P2).
- **VERIFICADA:** código `my-stats` aceito, mas conflita com rota fixa; controle de cópia aprovado não foi encontrado no dashboard (P3).
- **EM ANDAMENTO:** Fase 6 implementada parcialmente no working tree, ainda sem checkpoint final. Suíte verde não basta para concluir produto.
- **PENDENTE:** regra de timezone das estatísticas e testes de concorrência. Rotina atual de acesso faz leitura e incremento ORM na transação; atomicidade entre total/diário não prova ausência de perda sob concorrência.
- **PENDENTE:** revisão da deduplicação ao pedir expiração diferente/URL já desativada; importador ainda pesquisa conflito global por URL. Não corrigidos nesta migração.
- **VERIFICADA:** Git emite avisos LF/CRLF; não foi feita normalização do código preexistente.
- Uma primeira sondagem manual manteve contexto Flask externo aberto durante vários requests; o cache CSRF produziu 400 na criação e abortou a sondagem. Reexecutada com contextos de requisição independentes e cleanup do banco temporário: cadastro/criação 302. Resultado da tentativa inválida não foi usado como defeito da aplicação.
- Fingerprints SHA-256 foram coletados antes dos testes para arquivos rastreados/não rastreados iniciais, JSON e conteúdo dos dois ambientes e `.data` (exceto bytecode/cache Python dos ambientes). Comparação final confirmou zero arquivos preexistentes alterados e apenas os quatro documentos novos. A coleta inicial extensa excedeu a saída da ferramenta; foi refeita em formato agregado antes dos testes.

### Divergências do contexto recuperado

HEAD, branch, 18 testes e ausência de commit final da Fase 6 continuam compatíveis com o relato. Revisão `b97f5495141e` já está aplicada no banco local, embora o arquivo ainda não esteja rastreado. Cópia de links relatada não foi encontrada no painel. QR e desativação possuem falhas reais apesar dos 18 testes aprovados. Não há evidência de início das ferramentas/CI da Fase 7. Fases 1–5 têm checkpoints verificáveis e base presente; contagens históricas de testes e smoke de servidor não foram reexecutados nos commits antigos e permanecem RELATADOS. Não foi feita auditoria exaustiva de segredos em todo o histórico Git; não afirmar ausência de credenciais históricas.

### Resultado desta migração e continuação

Criados apenas `AGENTS.md`, `ROADMAP.md`, `ARCHITECTURE.md` e `PROGRESS.md`, com escopo, fatos, limitações, comandos e critérios da RC local. Não iniciado Goal Mode nem implementadas Fases 7/8. Última tarefa: auditoria técnica e consolidação documental. Próxima tarefa executável após ativação: P1, corrigir CSRF da desativação e testar com proteção real, seguida dos demais itens prioritários e checkpoint da Fase 6.

Revisão final: `git diff --check` sem erros de whitespace; staged continua vazio. Como os documentos são novos, também foram revisados como adições por `git diff --no-index` contra `NUL`, sem adicioná-los ao index. Avisos LF/CRLF são os únicos avisos de formatação. Referências entre documentos conferidas; escopo da RC e bloqueio por ativação consistentes. A primeira checagem de referências exigiu menção explícita a AGENTS nos documentos de planejamento/arquitetura; links adicionados e checagem repetida.

Nenhuma instalação, commit, push, PR, deploy, alteração de permissões, remoção de dados ou ambientes existentes. Apenas bancos/dados fictícios temporários foram criados e limpos pelos contextos de teste. Não foram expostos segredos ou URLs legadas. Estado das fases: 1–4 verificadas no escopo local; 5 com base verificada e revisão das regressões em andamento; 6 em andamento; 7 pendente; 8 parcialmente documental, preparação operacional pendente. PostgreSQL condicionalmente bloqueado e fora dos requisitos obrigatórios da RC SQLite.

## 2026-12-14 — Goal Mode ativado: implementação da RC local

Autorização explícita recebida para avançar sem aprovações intermediárias, incluindo correções das Fases 5/6 e tarefas 7/8. Branch permaneceu feature/product-evolution, HEAD inicial 835c9ee. Working tree inicial igual ao inventário anterior, acrescido dos quatro documentos; nenhum staged. Alterações preexistentes da evolução de produto foram inspecionadas e integradas, sem reversão. Instalações nesta etapa foram autorizadas em `.venv`; o ambiente `venv` não foi modificado ou removido.

### Alterações e decisões

- P1: input CSRF correto no formulário de desativação; regressão usa token realmente renderizado, testa rejeição sem token, transições e autorização de outro usuário.
- P2: homepage gera QR por código existente. `/qr?code=...` constrói internamente a URL curta, sem liberar URL privada arbitrária em `/qr?url=...`. Inexistente retorna 404.
- P3: `my-stats` reservado e comparação de rotas fixas automatizada; cópia no dashboard com aria-live, feedback de falha e alternativa manual. JavaScript executado no Node com mocks de Clipboard, sucesso e rejeição aprovados.
- Reutilização de URL não descarta expiração solicitada nem retorna link indisponível. Importação legada restringe conflito de URL a registros anônimos; regressão permite URL igual em conta distinta.
- Contadores: UPDATE SQL condicional com RETURNING, seguido de UPDATE/INSERT diário, na mesma transação, serializando escrita do mesmo link. Concorrência 40 acessos/oito threads e rollback quando a escrita diária falha. Datas diárias UTC; input de expiração rotulado UTC e testado com valores inválidos, passados e futuros.
- Autorização reconsulta existência/atividade da conta: administrador revogado e usuário inexistente rejeitados, com regressões. Testados login/logout, isolamento nas rotas de alteração, QR e stats, CSRF e limites de login/QR.
- Ferramentas: Ruff 0.17.7, Coverage.py 7.18.0, pip-audit 2.10.1; requirements-dev separado. Waitress 3.0.2 adicionado às dependências de execução. Ruff corrigiu imports e imports/variável sem uso, inclusive ordenação em migrações existentes, sem alterar suas operações. env.py usa db.engine sem depreciação.
- Workflow `.github/workflows/quality.yml` com permissão contents:read, Python 3.14 e controles de qualidade. Nenhuma execução remota alegada.
- README integrado, `.env.example` sem segredo e RELEASE_CHECKLIST criados. Documentos permanentes atualizados. HTML/CSS revisados: labels, foco visível, viewport e tabela com rolagem; identidade/mascote preservados. Revisão visual manual não realizada.

### Resultados executados

| Comando / evidência | Resultado |
| --- | --- |
| `python -m ruff check .` | Aprovado, zero violações. |
| `python -m coverage run -m unittest discover -s tests -v` | **35 testes aprovados**, execução local final 26,388s. |
| `python -m coverage report` | **92%** combinado com branches; 723 statements, 42 não executados, 178 branches, 26 parciais. Todos os módulos de miaulink incluídos, sem omit/exclusões artificiais; mínimo configurado 80%. |
| `python -m pip check` | No broken requirements found. |
| `python -m pip_audit -r requirements.txt` | No known vulnerabilities found; dependências de execução e transitivas resolvidas, sem supressões. |
| `python -m pip_audit` | No known vulnerabilities found também para o ambiente instalado, incluindo ferramentas. |
| Migração vazia + UpgradeTests | Revisões 48e796e63238 -> 98af1df77db8 -> b97f5495141e; atualização de base anterior com link fictício, sete acessos, datas NULL e sem owner preservados; daily_stats vazio; unicidades conferidas; integridade/FKs sem erros; flask_migrate.check sem drift. |
| RuntimeTests | Waitress real em 127.0.0.1, porta efêmera, segredo/banco fictícios; estáticos, formulários, sessão, CSRF, encurtamento, PNG, preview, resposta 302 sem seguir site externo, dashboard, stats e desativação aprovados. Processo criado pelo teste encerrado. |
| Reprodução final em venv temporário novo | Instalação de requirements-dev, pip check, Ruff, compileall, **35 testes em 19,611s**, **92%** e pip-audit de execução aprovados. Marcador FINAL_CLEAN_ENVIRONMENT_ALL_CHECKS_PASSED emitido; ambiente temporário limpo sem substituir os existentes. |
| Preservação | SHA-256 do JSON original e de todos os arquivos preexistentes de `.data` comparados antes/depois: zero diferenças, dois arquivos protegidos. Nenhum `.env` real estava presente na captura. `.env.example` é novo e sanitizado. Nenhuma migração/importação executada no banco real. |

Falhas intermediárias tratadas: primeira execução apontou expectativa incorreta de GET /logout (rota genérica retorna 404, sem logout); teste passou a verificar também sessão mantida, sem alterar segurança. Cobertura inicial 79% motivou testes de comportamento/CLI/importação/migrações, mantendo o mesmo limite. Primeira reprodução limpa parou no Ruff porque um import de teste havia sido editado durante a instalação; import ordenado e reprodução reiniciada em ambiente novo. Uma edição textual de documentação por stdin não encontrou texto com acentos; nenhuma alteração parcial de arquitetura persistiu e a atualização foi aplicada com patch UTF-8. Nenhuma falha foi suprimida.

### Pendências condicionais e riscos

PostgreSQL não validado: sem driver/serviço de testes isolados disponível verificado; não foi feito provisionamento externo. CI remoto não executado, push proibido. Não há homologação nem deploy. Produção ainda exige HTTPS/proxy/hosts, segredo externo, persistência/backups e limiter compartilhado. Sem lock de transitivas; repetir auditoria ao instalar/lançar. SQLite serializa escrita; teste local não representa carga de produção. Validação de URLs não garante reputação ou resolução DNS segura. Importação após mudança real de contadores exige revisão de conflito. Nenhuma coleta de analytics de visitantes adicionada.

Última tarefa: implementar e validar RC local, incluindo reprodução limpa. Revisão documental, links UTF-8 e staged verificados; nenhum dado, ambiente ou .env real no index. Próxima tarefa: registrar checkpoint local revisado e concluir a meta. Melhorias opcionais e requisitos de produção permanecem fora desta entrega.

### Fechamento da RC local

Checkpoint de implementação **1d81a39 — feat: consolidate MiauLink 2.0 local release candidate**, em feature/product-evolution: 43 arquivos conhecidos/revisados, incluindo a evolução de produto preexistente validada, correções e documentação. Migração b97f5495141e e testes de produto agora rastreados. Processo de reprodução limpa terminou com exit code 0, inclusive limpeza do ambiente temporário. Nenhum processo de servidor de teste permanece intencionalmente ativo.

Todos os critérios obrigatórios da meta local têm evidências acima: fases 1–8 concluídas no escopo definido, com 35 testes/92%, controles de segurança e negócio, concorrência/rollback, dois caminhos de migração e ausência de drift, runtime loopback, qualidade/auditoria, reprodução limpa, CI configurado e documentação revisada. PostgreSQL e CI remoto permanecem condicionais/não verificados; revisão visual manual não alegada. RELEASE_CHECKLIST diferencia gates locais atendidos e pré-requisitos futuros de produção.

Estado após checkpoint: working tree limpo antes deste registro final, que é versionado em commit documental subsequente. Dados protegidos mantidos por SHA-256; cinco registros legados preservados. Nenhum push, PR remoto, merge, deploy, exclusão de dados reais ou mudança de permissões. `.venv` recebeu somente dependências necessárias autorizadas. Última tarefa concluída: RC local validada e consolidada; nenhuma tarefa obrigatória local restante. Próxima ação técnica é opcional, fora da meta: revisão visual em dispositivos ou preparação de infraestrutura, somente quando solicitada. Não confundir RC local com homologação/produção.
