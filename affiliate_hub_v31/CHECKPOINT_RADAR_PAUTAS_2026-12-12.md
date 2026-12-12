# Radar Tech BR — reposição de pautas (model_profiles) — 2026-12-12

## Problema
O ciclo LIVE diário do Radar (11h30 America/Recife, C185/C186) não publica desde a
ativação: o perfil `wordpress_radartechbr` tinha 4 ofertas estáticas, 1 publicada
(#406, manual) e as demais rejeitadas por `article_prose_reused`/`NO_NEW_OFFER`
(runs de 10/12 e 11/12). Sem pauta nova, nenhum `verified_draft` é emitido e o
release é pulado silenciosamente. Bloqueio já registrado em
`CONTINUIDADE_ESTADO.json` (`active_work/blocker`).

## Mudança
Cadastro de 5 novos `model_profiles` em
`affiliate_hub_v31/autonomous_review_sources.json` (perfil
`wordpress_radartechbr`), em categorias ainda sem artigo no Radar:
QCY T13 ANC (fones-tws), Amazon Echo Dot 5ª geração (casa-inteligente),
TP-Link Archer AX12 (rede-wifi), Kingston NV2 500GB (armazenamento-ssd) e
Xiaomi TV Stick 4K 2ª geração MDZ-33-AA (streaming).

`model_profiles` é o caminho sem SKU exato: o SKU é resolvido no catálogo pelo
`catalog_lookup` + `catalog_identity`, e todos os gates existentes continuam
valendo (taxonomia/moderação, campanha `radarwp`, conversão/cache, fonte do
fabricante com identidade e fatos verificados, originalidade, D1/R2). Nenhum
SKU, preço, estoque ou link foi inventado. Sem `related`/`related_wordpress_id`
para não registrar link interno não verificado.

Fontes oficiais usadas nos perfis: qcy.com (T13 ANC/BH22DT10A),
amazon.com.br (Echo Dot 5ª geração), tp-link.com (Archer AX12),
kingston.com datasheet SNV2S (NV2 500GB) e mi.com (TV Stick 4K 2nd Gen).
Fatos limitados a 2 por perfil, com regex sobre a página oficial.

## Fora desta mudança
- Pautas 6–10 preparadas (power bank, webcam, fechadura, teclado, aspirador
  robô) ficam para uma segunda reposição.
- Janela do slot: logs mostram a tentativa diária sendo consumida de madrugada
  e nenhum run às 11h30; correção de agendamento é mudança separada.
- Erro `authenticated_cms_history_failed_closed` de 12/12 04h08: investigar à parte.
- LIVE geral segue `pending_policy_approval`; nada aqui ativa publicação fora
  do piloto Radar já aprovado. Registro em `CONTINUIDADE_ESTADO.json` após merge.
