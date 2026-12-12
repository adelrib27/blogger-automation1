# C188 — Onboarding Vida Pet Prática (rota + campanha/sub_id)

Data: 2026-12-12. Autonomia total do proprietário registrada na mesma data.
Entrega DRAFT-only; LIVE geral permanece `pending_policy_approval`. Nenhuma
escrita em CMS, Shopee, R2 ou D1 nesta mudança.

## Achado que destravou o onboarding

Não existe "campanha própria" para criar no painel Shopee Afiliados:
"Campanhas de Afiliados" são campanhas prontas da Shopee. No V31, o campo
`campaign` de cada rota já é o **sub_id** de rastreio: `converter.py`
(`valid_campaign`/`make_payload`) envia `subIds: ["<CAMPAIGN>"]` na mutation
`generateShortLink` da API Shopee. As sete rotas existentes usam exatamente
esse mecanismo (`radarwp`, `limpeza`, `moveisparacadacanto`, ...). O
equivalente no painel é o Sub_id de "Link personalizado", filtrável no
relatório de cliques.

Portanto a campanha da Vida Pet Prática é o sub_id único **`vidapetpratica`**
(→ `VIDAPETPRATICA` na API), sem nenhum objeto para criar na Shopee e sem
reutilizar campanha de outro blog.

## O que foi registrado

- Rota `affiliate_hub_v31/sites.d/blogger_vida_pet_pratica.json`: Blogger
  `8052455848487624244` (identidade CMS verificada no C144), campanha
  `vidapetpratica`, nicho `pets/cuidados_acessorios` (taxonomia existente),
  `publish_enabled: false`.
- Escopo editorial: blog movido de `connected_active_blogs_pending_onboarding`
  para `current_targets` (`route_registered: true`); inventário passa a
  5 Blogger + 3 WordPress = 8 destinos, 0 pendentes de onboarding.
- Validador de escopo generalizado: inventário pendente pode ficar vazio e o
  blog anteriormente pendente precisa estar em exatamente um dos estados
  (pendente XOR registrado); qualquer outra combinação falha fechada.
  Simulações offline: 50/50 PASS, 24 deletados bloqueados, zero escritas.
- Pedido editorial `site_requests.d/blogger_vida_pet_pratica.json` com
  `enabled: false` e `commercial_enabled: false`: nenhuma conversão, nenhum
  DRAFT e nenhuma escrita até a homologação.
- Perfil editorial em `autonomous_review_sources.json` com pautas
  `model_profiles` pet (fontes oficiais do fabricante, fatos verificáveis por
  regex); sem `pilot_sku` inventado. Se o catálogo não tiver o modelo ou a
  fonte não casar, o ciclo falha fechado (`NO_NEW_OFFER`), como no Radar.

## O que ainda falta (não inventado)

1. **Homologação DRAFT**: ciclo com histórico CMS autenticado, SKU/foto exatos,
   fatos verificados e readback. Só então habilitar o request.
2. **Primeiro link convertido** na campanha `vidapetpratica` como evidência
   operacional da campanha (cache por campanha isolado dos outros blogs).
3. **Loja**: a página Loja do blog não tem ID verificado neste registro;
   nenhum ID foi inventado. Criar/verificar a página no CMS e registrar o
   perfil de Loja antes de qualquer rotação.

## Invariantes preservadas

- 24 blogs deletados seguem na denylist imutável; Ar-Condicionado excluído.
- Sem escritor pet especial, sem isenção de política, sem LIVE.
- Preço/estoque/especificação só com evidência do produto exato.
