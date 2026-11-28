# C182 — três perfis de piloto Blogger
Código V31-C182-BLOGGER-20261128. Base main a886dd2b757d31381c1f247cb6d5dd19407c1802. C180 PR199 integrada 29bd009, run 46182160558 PASS 24 candidatos (8/rota), zero escritas. Fila comercial 46179634178: 8/8 conversões e snapshot R2 verificado, zero publicações. C181 PR200 integrada a886dd2 após 966 testes e 50 simulações; monitor 46182339685 iniciado.
Escolhas com identidade no catálogo e página oficial correspondente, ainda NÃO verificadas pelo pipeline independente:
- Cozinha shopee:950046979:22394238254, Mondial AFON-12L-BI 127V. Fonte https://www.mondial.com.br/fritadeira-air-fryer-oven-mondial-afon-12l-bi/p (modelo, capacidade, medidas). Link interno publicado 1080965947069489990.
- Estilo shopee:822103155:58262355994, Taiff Curves 1 polegada, ficha oficial 25 mm https://secure.taiff.com.br/modelador-curves-25mm/p. Evitar a página 38 mm por descrição conflitante. Link interno publicado 2289040176282299378 (cuidados com aparelhos pessoais).
- Limpeza shopee:854082976:23192939658, Electrolux ERG26 dourado. Fonte https://loja.electrolux.com.br/aspirador-de-po-vertical-ergorapido-2-em-1-dourado--erg26-/p; identidade e modo 2 em 1. Link interno publicado 3566619667800633861.
Nenhum dos três estava convertido na amostra C180. O orçamento operacional continua 10/dia UTC, não assumir três slots após as oito conversões. Verificar D1 e cache antes de cada canário; esperar próxima janela se necessário, não repetir SKU tentado sem reconciliação. Piloto manual explicitamente vinculado a SKU; sem enabled regular, sem draft_interval; sem LIVE. Usar wrapper registrado genérico e writer existente. SEO Oficina e READY Casa #314 preservados. Não afirmar DRAFT sem recibos e replay.

## Encerramento da preparação
- C181 monitor [46182339685](https://github.com/adelrib27/blogger-automation1/actions/runs/46182339685): 7/7 rotas e 9/9 USED verificados; zero writes. PR200 CI 46182243418: 966 testes e 50 simulações.
- PR201 integrada adf8246ab8126ee0156113361e63d3ed9f13b658; CI 46182526080: 968 testes e 50 simulações, Casa 24/24, Oficina 21/21, Radar 15/15. Três profiles registrados apenas para piloto manual; não habilitado regular.
- SELECT D1 (28/11, janela UTC) confirmou 8 reservas, MAX(slot)=8; nenhuma tentativa anterior para os três pares campanha/SKU; zero alterações. Restam 2 slots na leitura; reconsultar imediatamente antes de cada conversão. Não ultrapassar 10.
- Work: workflow `.github/workflows/v31_autonomous_draft_canary.yml`, task=registered, site_key e pilot_sku conforme lista acima, main. Executar um por vez; o writer existente faz checagens e replay. Se o terceiro não tiver cache exato e não houver slot, não iniciar conversão; próxima janela UTC (21h Recife), verificar novamente. Nunca aprovar LIVE. Confirmar evidências dos artigos e status USED. Connector atual não tem dispatch; não criar gatilho push alternativo para escrita.

## Execução iniciada na main

- [Readiness 46191965903](https://github.com/adelrib27/blogger-automation1/actions/runs/46191965903) confirmou os três SKUs elegíveis e sem cache da respectiva campanha. D1 confirmou oito reservas e nenhum histórico para os três pares. [Cozinha 46192480523](https://github.com/adelrib27/blogger-automation1/actions/runs/46192480523) foi o primeiro canário registered aceito. O envio pelo campo SKU com Enter emitiu confirmação do GitHub.
- Oficina #132 recebeu descrição própria no AIOSEO. Após reabrir o editor, a prévia SERP mostrou o valor gravado. GET posterior confirmou draft, mesmo slug e HTML idêntico.
- Casa #314 continua em draft. Confronto direto confirma HTML CMS diferente do envelope R2 para o mesmo SKU. CMS SHA-256 `f87330fcc9a00c9d9a564f60385a56327af87e3bdaf828022cdc8013b2d2c987`; envelope/D1 SHA-256 `c2b8bb85f453c43b37b50ebf8dae9c59522870cc4d0291824fd981f45bd0e495`. Tratar o pacote como bloqueado por colisão; manter o artigo e o envelope para auditoria. Não promover para USED nem repetir POST.

## Rascunhos verificados e orçamento

| Rota | Execução | DRAFT | SHA-256 | D1 |
|---|---|---|---|---|
| Cozinha Sem Complicação | [46192480523](https://github.com/adelrib27/blogger-automation1/actions/runs/46192480523) | 9087627182400407768 | `8fcc679853266e207aa75830cc5804f89ae480a490972fc163d783720ec2a7e3` | USED |
| Estilo no Dia a Dia | [46192834381](https://github.com/adelrib27/blogger-automation1/actions/runs/46192834381) | 814808641823310316 | `848701edb6b49fa6f77bbf5cfc2fba9c0f4db6b35a49050afb6efac0b2ee2661` | USED |

- Ambos tiveram revisão factual (três fatos marcados por artigo), pacote assinado, contexto SEO assinado, leitura independente do Blogger e SHA-256 exato do conteúdo igual ao R2 e ao D1. Replay idêntico. Links internos do próprio site, imagem Shopee com alt e link afiliado patrocinado. A API verificada não expõe a descrição de pesquisa do Blogger. O writer grava título, HTML e rótulo de idempotência.
- [Readiness 46192749997](https://github.com/adelrib27/blogger-automation1/actions/runs/46192749997) confirmou cache novo da Cozinha e ausência de cache do SKU Estilo imediatamente antes do canário Estilo. D1 28/11 UTC chegou a 10/10; as duas reservas novas foram para as duas rotas verificadas.
- Limpeza Inteligente: conferir [readiness 46193079299](https://github.com/adelrib27/blogger-automation1/actions/runs/46193079299). Se o SKU continuar sem cache, próximo disparo apenas em nova janela UTC, após reconferir D1 e R2. Via navegador do GitHub: workflow na main, task registered, rota `blogger_limpeza`, SKU `shopee:854082976:23192939658`, Enter no campo SKU; exigir alerta e run ID novo. Nunca repetir Cozinha ou Estilo. LIVE OFF.
- Readiness 46193079299 concluiu com cache de Limpeza ausente. Retomada única agendada para 28/11 às 21h05 de Brasília (29/11 00h05 UTC), com nova leitura D1/R2 e verificação de run ID antes de considerar o terceiro piloto executado.
