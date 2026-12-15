# MiauLink 2.0 — checklist de lançamento local

Data: 2026-12-14. RC local SQLite; nenhuma publicação ou homologação em produção.
Resultados detalhados e checkpoint em [PROGRESS.md](PROGRESS.md).

## Evidências obrigatórias da RC

- [x] Arquitetura factory/blueprint, camadas SQL, templates e identidade preservados.
- [x] Encurtamento anônimo e pessoal; cadastro/login, contas administrativas separadas.
- [x] Dashboard com busca/filtros/paginação, cópia, QR, expiração e estado.
- [x] Estatísticas próprias/globais autorizadas; dias UTC sem reconstruir acessos legados.
- [x] CSRF real em mudanças de estado, logout e redirecionamento; testes de propriedade.
- [x] Destinos bloqueados e links indisponíveis não contam acessos.
- [x] Colisões de código, rotas reservadas, hashes, sessão revogada e rate limiting testados.
- [x] Concorrência: 40 acessos/oito trabalhadores e rollback transacional dos contadores.
- [x] Migração vazia e desde revisão anterior preservando dados fictícios; check sem drift.
- [x] Ruff e sintaxe/importações válidos; cobertura de todos os módulos, mínimo 80%.
- [x] Auditoria executada sem vulnerabilidades conhecidas encontradas, sem supressões.
- [x] Waitress em 127.0.0.1, banco isolado e fluxos HTTP/estáticos reais testados.
- [x] HTML/CSS revisados: labels, foco, viewport, tabela com rolagem e feedback de cópia.
- [x] README, exemplo sanitizado e documentação de operação/arquitetura.
- [x] Workflow de qualidade configurado; não executado remotamente.
- [x] Execução final em ambiente limpo: 35 testes, 92%, Ruff, compileall, pip check e auditoria aprovados; hashes dos dados reais preservados.

## Condicionais e limites registrados

- PostgreSQL: não validado; sem infraestrutura de teste isolada disponível verificada.
- CI remoto: não executado; push proibido nesta meta.
- Avaliação visual manual em dispositivos: não realizada. Revisão foi de código/HTML/CSS;
  JavaScript de cópia executado com mocks de Clipboard no Node, sucesso e rejeição.
- Dependências diretas fixadas; transitivas resolvidas pelo pip, sem lock transitivo.
- SQLite tem um escritor por vez; teste de concorrência local não representa carga de produção.
- Conteúdo/reputação e resolução DNS do destino não são verificados.

## Antes de qualquer publicação futura (fora desta meta)

- [ ] Autorização explícita para publicar e escolha da infraestrutura.
- [ ] HTTPS/proxy e hosts confiáveis configurados e testados; cookies Secure e segredo externo.
- [ ] Banco persistente, backup/restauração e migração revisados no ambiente de destino.
- [ ] Rate limiter compartilhado e driver instalados/validados; revisar privacidade de logs.
- [ ] Validar layout em navegadores/dispositivos reais e acessibilidade por teclado.
- [ ] Executar pipeline remoto e repetir auditoria na data do lançamento.
