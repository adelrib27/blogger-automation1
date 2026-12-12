# C187 — patches de workflow pendentes de aplicação manual

A integração GitHub usada pelo agente não tem permissão `workflows`
(403: "refusing to allow a GitHub App to create or update workflow ...
without `workflows` permission"), então os dois arquivos em
`.github/workflows/` não puderam ser editados pela PR do C187. A janela
do slot, o catch-up sem repetir pesquisa e o retry de histórico já
estão ativos no código Python que os workflows atuais chamam. Estes
patches completam a fiação:

- `v31_autonomous_draft_scheduler.patch` — diagnóstico do slot
  (`RADAR_SLOT_DIAGNOSTIC`), saída graciosa fora da janela, outputs
  `radar_slot`/`radar_slot_missed`, release seguindo o slot confirmado
  (catch-up publica no mesmo ciclo) e job `radar-slot-alert` que abre
  issue deduplicada por data quando o slot termina sem publicação.
- `v31_independent_review_draft.patch` — log com código seguro
  `authenticated_cms_history_failed_closed:<código>` (o retry em si já
  está ativo via `read_draft_history`).

## Como aplicar (proprietário, ~2 min)

Opção A — conceder a permissão e pedir ao agente: em GitHub →
Settings → Applications (ou na instalação do app usado pelo agente no
repositório `blogger-automation1`), conceder a permissão de workflows
ao app; depois o agente aplica os patches em PR própria com CI.

Opção B — aplicar localmente e dar push na `main` (ou em branch + PR):

```bash
git apply affiliate_hub_v31/c187_workflow_patches/v31_autonomous_draft_scheduler.patch
git apply affiliate_hub_v31/c187_workflow_patches/v31_independent_review_draft.patch
git add .github/workflows/v31_autonomous_draft_scheduler.yml .github/workflows/v31_independent_review_draft.yml
git commit -m "C187: fiação do slot Radar no scheduler (janela, release por output, alerta)"
git push
```

Depois de aplicar, remover esta pasta numa PR de limpeza e atualizar o
checkpoint C187. Sem os patches, o comportamento vigente é: fora da
janela o Radar não é selecionado (evento dedicado atrasado falha
visível com `no_configured_site`, sem consumir pauta/pesquisa); dentro
da janela o cron do piloto faz catch-up do DRAFT, e o release acontece
no próximo ciclo dedicado dentro da janela via recuperação de READY
fresco — ou seja, publicação pode atrasar um dia se o cron dedicado
for descartado, mas não é mais consumida de madrugada.
