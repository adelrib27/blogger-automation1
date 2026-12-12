# C187 — Radar: janela local do slot, catch-up, alerta e histórico CMS

Código V31-C187-RADAR-SLOT-20261212. Base: main após PR #208 (5 pautas novas
do Radar em `model_profiles`). Diagnóstico 10–12/12: nenhum run às 11h30
Recife; a tentativa do dia aparecia de madrugada (02h08/04h12/04h08) com
`NO_NEW_OFFER`/`article_prose_reused` e, em 12/12,
`authenticated_cms_history_failed_closed`; runs diurnos imprimiam
`RADAR_RESERVED_FOR_1130`; o release era pulado sem `verified_draft`.

## Causa raiz (slot)

O desenho C186 confiava na string do cron: `github.event.schedule ==
'30 14 * * *'` identificava o slot e liberava o release, e os demais
crons reservavam o Radar. Eventos `schedule` do GitHub podem atrasar
horas e disparar fora do horário mantendo a mesma string — o evento
dedicado atrasado roda de madrugada, consome a tentativa/pauta do dia e
não publica; no horário certo não há run, e o release, preso à string,
nunca acompanha um catch-up. Não havia nenhuma checagem de horário local
no código: `radar_scheduled_sites`/`radar_live_slot_status` só olham
flags e o ledger D1.

## Correção

- `radar_live_window_status`: janela America/Recife 11h30–13h00 é a
  autoridade. Evento dedicado fora da janela imprime
  `RADAR_SLOT_OUTSIDE_WINDOW` e não consome tentativa nem pauta.
- Catch-up: dentro da janela, o cron do piloto (10 min) executa o mesmo
  pipeline se o dedicado atrasar/for descartado, com os mesmos gates
  (`radar_live_slot_status` DUE, política/hash, ledger 1/dia UTC,
  intervalo 24h). `radar_research_attempts_today` impede repetir no
  catch-up uma tentativa que já gastou pesquisa hoje
  (`RADAR_SLOT_ALREADY_ATTEMPTED_TODAY`); falha antes da pesquisa
  (ex.: histórico CMS) pode repetir dentro da janela.
- A janela é imposta no código que o scheduler já chama
  (`radar_scheduled_sites` ciente da janela + guarda
  `radar_outside_live_window`/`radar_slot_already_attempted_today` no
  verificador), porque a integração GitHub do agente não tem permissão
  `workflows` (403 ao editar `.github/workflows/*`). Fora da janela o
  Radar não é selecionado; evento dedicado atrasado falha visível sem
  consumir pauta/pesquisa. Dentro da janela o cron do piloto faz
  catch-up do DRAFT; o release do catch-up no mesmo ciclo, o
  `RADAR_SLOT_DIAGNOSTIC` e o job `radar-slot-alert` (issue deduplicada
  por data em slot sem publicação) estão prontos como patch aplicável
  em `affiliate_hub_v31/c187_workflow_patches/` — passo do proprietário
  documentado lá (conceder permissão workflows ao app ou `git apply`).
  Sem o patch, se o cron dedicado for descartado, a publicação do
  catch-up sai no próximo ciclo dedicado dentro da janela via
  recuperação de READY fresco.

## Histórico CMS (`authenticated_cms_history_failed_closed`)

A leitura autenticada (`read_draft_history`) é GET idempotente, mas
qualquer exceção virava o mesmo código opaco, sem retry e sem distinguir
credencial recusada de instabilidade. Correções: o cliente WordPress
registra o status HTTP (`wordpress_http_401/403/429/5xx`, sem corpo,
URL ou credencial); `read_draft_history_with_retry` repete só falha
transitória (429/5xx/rede/timeout, até 3 tentativas com espera) e nunca
repete 401/403, identidade divergente ou schema inválido; o workflow
imprime `authenticated_cms_history_failed_closed:<código-seguro>`.
Fail-closed preservado: sem histórico autenticado completo, nada avança.
Se o código for 401/403 ou `wordpress_site_credentials_missing`, a
renovação é do proprietário: gerar nova application password no
WordPress do Radar e atualizar o segredo correspondente no environment
`v31-editorial-safe` (JSON por site ou ponte legada C150), sem colar o
valor em chat, issue ou arquivo.

## Variáveis (não verificáveis pelo conector)

O conector GitHub não lê environments/variables. O código exige, visíveis
aos jobs do scheduler: `V31_AUTODRAFT_ACTIVE=true`,
`V31_AUTOLIVE_ACTIVE=true`, `V31_AUTOLIVE_PILOT_SITE=wordpress_radartechbr`
e, para o catch-up, `V31_AUTODRAFT_PILOT_SITE=wordpress_radartechbr` com
`V31_AUTODRAFT_ROLLOUT_SITE` diferente de `all`/Radar. Variável só no
environment `v31-autonomous-live` não é vista pelo `choose-one`
(environment `v31-editorial-safe`): nesse caso o diagnóstico imprime
`autolive=false` e o slot não arma — conferir em Settings → Secrets and
variables → Actions → Variables (repository variables) e nos environments.

## Limites preservados

1 tentativa LIVE/dia UTC, intervalo mínimo 24h, cap e ledger D1
inalterados; política piloto e hash inalterados; LIVE geral segue
`pending_policy_approval`; nenhum SKU/preço/fato inventado; nenhuma
publicação forçada fora do ciclo. Próximo ciclo esperado: 13/12 11h30
Recife (janela até 13h00), sujeito aos gates e às variáveis acima.
