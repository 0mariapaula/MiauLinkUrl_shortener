# MiauLink 2.0 — roadmap

Inspeção: 2026-12-14, America/Fortaleza. Fonte de verdade: working tree de `feature/product-evolution`, HEAD `835c9eea3971d0090f7e3003552d02a99814edd8`. Evidências detalhadas e comandos em PROGRESS; implementação em ARCHITECTURE.

Contexto permanente: [AGENTS.md](AGENTS.md), [ARCHITECTURE.md](ARCHITECTURE.md) e [PROGRESS.md](PROGRESS.md).

## Estados de evidência

- **VERIFICADA:** confirmada por arquivos, Git ou execução nesta inspeção; não implica ausência de defeitos.
- **RELATADA:** consta do contexto recuperado, sem confirmação equivalente nesta inspeção.
- **PENDENTE:** requisito ainda não implementado ou critério ainda não atendido.
- **BLOQUEADA:** depende de autorização, informação ou infraestrutura indisponível.
- **EM ANDAMENTO:** implementação parcial ou ainda sem validação/checkpoint necessários.

## Estado atual após ativação — 2026-12-14

Goal Mode foi ativado explicitamente após a migração documental. P1–P3, Q1–Q3 e R1–R2 implementados e verificados: 35 testes, 92%, Ruff, pip check, compileall, migrações, auditoria e reprodução em ambiente novo aprovados. P4 consolidado no checkpoint local indicado em PROGRESS. Não há tarefa obrigatória de implementação pendente para esta RC local.

| Fase | Estado atual |
| --- | --- |
| 1–4 | VERIFICADA no escopo local, evidências preservadas abaixo. |
| 5–6 | VERIFICADA: CSRF, QR local, códigos reservados, cópia, sessões revogadas, contadores SQL/UTC e importação por escopo; funcionalidades consolidadas no checkpoint local. |
| 7 | VERIFICADA: Ruff, Coverage.py, pip-audit, requirements-dev e GitHub Actions configurados; 35 testes, cobertura 92%, auditorias sem achados e reprodução limpa aprovada. CI remoto não executado. |
| 8 | VERIFICADA no escopo local: README, exemplo sanitizado, Waitress local, documentação e checklist entregues; revisão HTML/CSS sem alegação de teste visual manual. |

Evidências finais em PROGRESS e RELEASE_CHECKLIST prevalecem sobre o diagnóstico inicial abaixo. Critérios de aceitação e dependências continuam válidos; não ampliar escopo com produção ou opcionais.

## Diagnóstico inicial das fases 1 a 8 (histórico da migração)

| Fase | Objetivo | Estado real e evidências | Critério de encerramento / dependência |
| --- | --- | --- | --- |
| 1 — Auditoria | Conhecer riscos e ponto de partida | VERIFICADA a auditoria atual; RELATADO o inventário histórico completo do monólito. Histórico contém os checkpoints informados. | Inventário, working tree, testes, dados e divergências registrados; atendido para esta migração. |
| 2 — Fundação | Ambiente isolado, dependências e dados preservados | VERIFICADA a fundação atual: `.venv` Python 3.14.10, seis dependências diretas fixadas, `pip check` aprovado, `venv`/`.venv`/JSON ignorados e presentes. Commit `a08cfe1` existe. RELATADOS os três testes e smoke em loopback daquela época. | Ambiente operacional e dados preservados; atendido no estado atual. |
| 3 — Arquitetura | Factory, camadas e templates | VERIFICADA: factory, blueprint, extensões, serviços, repositórios, validação, templates e CLI de compatibilidade. Commit `b9bbbd5` existe. RELATADOS os quatro testes históricos. | Separação implementada e fluxo básico validado pela suíte atual; atendido, com limitações documentadas. |
| 4 — Banco relacional | SQL, migrações e importação legada | VERIFICADA em SQLite: commit `bc166c5`, revisão inicial `48e796e63238`, importador transacional com dry-run/idempotência testados; cinco registros no JSON e no banco local, integridade `ok`. | Migrações isoladas, persistência e preservação de dados; atendido em SQLite. PostgreSQL não validado. |
| 5 — Segurança | Autenticação administrativa e defesa das rotas | VERIFICADA a base em `d8b1b47`/`835c9ee`, migração `98af1df77db8`, controles e cinco testes de segurança aprovados. EM ANDAMENTO a revisão das regressões introduzidas pela Fase 6. | Base entregue; RC depende de corrigir e testar os achados atuais sem relaxar controles. |
| 6 — Produto | Contas, painel, códigos, expiração, QR e estatísticas | EM ANDAMENTO: código presente, 18 testes totais aprovados, migração `b97f5495141e` aplicada no banco local e em banco temporário. Dez modificados e oito não rastreados preexistentes; nenhum checkpoint final. Cópia não encontrada no painel e defeitos reproduzidos abaixo. | Corrigir lacunas, validar fluxos com CSRF real, revisar alterações e registrar checkpoint conhecido; depende da ativação. |
| 7 — Qualidade/CI | unittest, lint, cobertura, auditoria e reprodução | PENDENTE: sem Ruff, Coverage.py, pip-audit, requirements de desenvolvimento ou GitHub Actions. Cobertura não medida. | Itens Q1–Q3 abaixo, após P1–P4. Não iniciar antes da ativação. |
| 8 — Preparação local | Documentação profissional e execução WSGI | EM ANDAMENTO apenas documental: README existe com instruções e limitações; WSGI, checklist, revisão de UX e evidências de lançamento pendentes. | Itens R1–R2, após estabilização e qualidade. Sem publicação/deploy. |

## Trabalho obrigatório por prioridade

Na inspeção inicial, estas tarefas aguardavam ativação; a ativação já ocorreu. A tabela abaixo preserva os critérios aprovados e a ordem de dependências, com o estado original. O estado atual está na seção anterior e os resultados em PROGRESS.

| ID / prioridade | Tarefa e estado | Aceitação objetiva | Dependências |
| --- | --- | --- | --- |
| P1 / crítica | PENDENTE: corrigir formulário de desativação | Input CSRF correto no dashboard; submissão real autenticada com token retorna 302 e desativa; sem token retorna 400; outro proprietário não altera o link; regressão automatizada. | Ativação; preservar mudanças da Fase 6. |
| P2 / alta | PENDENTE: corrigir QR da página inicial com BASE_URL local | URL curta gerada com configuração padrão exibe QR PNG; continuar rejeitando destinos inseguros arbitrários em `/qr`; testar caso local autorizado sem relaxar validação geral. | Ativação; revisar diferença entre QR público e QR próprio. |
| P3 / alta | PENDENTE: completar reserva de rotas e cópia aprovada | `my-stats` e demais colisões com rotas fixas recusadas como códigos; controle de cópia funcional e acessível nos links pessoais, com retorno ao usuário; preservar identidade visual. | Ativação. |
| P4 / alta | PENDENTE: consolidar checkpoint da Fase 6 | Revisão do diff preexistente, testes de negócio/segurança, migrações isoladas e dados legados preservados; commit local apenas de mudanças conhecidas e validadas; atualizar PROGRESS. | P1–P3; registrar riscos de concorrência e datas antes de seguir. |
| Q1 / alta | PENDENTE: ferramentas e testes de regressão | Dependências de desenvolvimento separadas; comandos Ruff e Coverage.py reproduzíveis; lint aprovado e cobertura >=80% de `miaulink`, sem omitir módulos difíceis; unittest preservado. Ampliar CSRF dos fluxos pessoais, login/logout, propriedade de todas as operações, busca/paginação, expiração e colisões. | P4. |
| Q2 / alta | PENDENTE: consistência e auditoria | Testar migração da revisão administrativa com dados fictícios legados até head e conferir contadores/NULLs/índices/FKs; decidir e testar regra de data das estatísticas; verificar comportamento concorrente dos incrementos. Executar pip-audit e corrigir achados aplicáveis ou registrar justificativa e risco de cada exceção, sem alegar auditoria limpa com falhas de execução. | P4; Q1 para executar ferramentas. |
| Q3 / alta | PENDENTE: reprodução limpa e CI | Ambiente temporário novo, sem substituir os existentes, instala dependências e passa unittest, Ruff, cobertura, pip check e migrações; workflow GitHub Actions versionado reproduz checks e auditoria. Documentar execução local; execução remota pode permanecer não observada, pois push é proibido. | Q1–Q2. |
| R1 / média | PENDENTE: documentação e operação | README coerente com código e comandos efetivos; `.env.example` sanitizado se necessário; instalação, configuração, migração, importação e administrador documentados. WSGI adequado documentado e validado localmente em loopback; HTTPS/proxy, hosts confiáveis, banco persistente e limiter compartilhado descritos sem inventar infraestrutura. | Q1–Q3. |
| R2 / média | PENDENTE: revisão final da RC local | Revisar fluxos aprovados, responsividade e acessibilidade básica; registrar método, resultados e limites. Checklist de lançamento e evidências de portfólio sem dados privados; verificações obrigatórias aprovadas; documentação e diff revisados. | R1 e itens anteriores obrigatórios. |

## Verificações condicionais e fora da meta

- **BLOQUEADA/condicional:** PostgreSQL depende de instância e driver de testes isolados disponíveis; nenhum foi validado. Se disponíveis, executar migrações e suíte pertinente e registrar versões/resultados; senão manter limitação explícita, sem bloquear a RC SQLite.
- CI remoto depende de execução autorizada fora desta sessão; preparar e validar localmente o workflow é obrigatório, publicar não é.
- Recuperação de senha, login social, exclusão definitiva, auditoria adicional de autenticação e expansão comercial são opcionais futuros, fora da RC atual. Não criar serviços pagos ou contas.
- Deploy, releases remotas, PR remoto e push permanecem proibidos mesmo depois da ativação desta meta.

## Meta: MiauLink 2.0 Release Candidate local

Aplicação SQLite funcional com identidade preservada e todas as funcionalidades aprovadas da Fase 6, inclusive cópia, sem os defeitos conhecidos acima; isolamento de contas e controles de segurança demonstrados; migrações e legado íntegros; unittest, lint, cobertura >=80%, auditoria tratada e reprodução limpa comprovados; CI preparado; documentação, WSGI local e checklist final revisados. Checkpoints locais devem permitir reconstruir o resultado sem incluir dados privados ou mudanças alheias. PostgreSQL e CI remoto só podem ser anunciados como validados quando realmente executados. Esta definição não autoriza publicação em produção.
