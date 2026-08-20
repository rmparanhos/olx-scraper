# AGENTS.md

Scraper de bikes speed/road/TT/MTB de alta performance na OLX, com extração
de specs por regex (sem LLM) e análise em notebook Jupyter (sem servidor,
sem banco de dados). Deps: `uv` (Python 3.13).

**Este diretório NÃO é um repositório git** — não use comandos git.

## Comandos (sempre via `uv run`, nunca pip/venv manual)

- Deps: `uv sync` · adicionar: `uv add <pkg>` / `uv add --group dev <pkg>`
- Notebook: `uv run jupyter notebook analise_bikes.ipynb`
- Testes (offline): `uv run pytest`

## Arquitetura

- `scraper/` é o único pacote Python: `client.py` (fetch), `olx.py` (parse
  de listagem/detalhe), `dates.py` (datas relativas), `base.py` (`RawAd`),
  `bikes.py` (specs de bike por regex + classificação "alta performance").
- **Não há Flask, banco de dados, migrations, API ou LLM.** Toda a
  orquestração (coletar → extrair specs → salvar CSV → analisar/plotar) vive
  em `analise_bikes.ipynb`, célula por célula. Se um passo precisar de lógica
  nova, prefira adicionar ao `scraper/` (testável, reusável) e chamar do
  notebook — não duplicar lógica de scraping/parsing dentro do notebook.
- Persistência é um CSV simples (`data/anuncios.csv`, gerado, não
  versionado), deduplicado por `url` a cada coleta. Não reintroduza
  SQLAlchemy/Alembic para isso — o ganho não compensa a complexidade aqui.

## Scraping (OLX)

- Listagem: seletores `olx-adcard-*` / `a[data-testid="adcard-link"]`.
  Detalhe: JSON-LD `@type: Product` (preço int, descrição completa, todas as
  imagens).
- **Transporte = `curl_cffi` com `impersonate` de Chrome** (`OlxClient`) — o
  Cloudflare bloqueia o fingerprint TLS/HTTP2 do httpx puro com 403 (não é
  IP/UA); `_CurlFetcher` é o caminho real, `_HttpxTransportFetcher` é o
  adaptador usado nos testes (`httpx.MockTransport`). Não trocar por `httpx`
  puro no scraper.
- 1 req/s (rate limit global no `OlxClient`); retry em 502/5xx; 403 →
  `ScrapeBlockedError`.

## Specs de bike (`scraper/bikes.py`)

- Regex determinístico sobre título+descrição: categoria (`road`/`tt`/`mtb`),
  marca, material do quadro (carbono/alumínio/aço), grupo de transmissão
  (Shimano/SRAM/Campagnolo/microSHIFT com tier 1–6) e aro.
- `high_performance` é `True` só se preço >= `HIGH_PERFORMANCE_PRICE_FLOOR_CENTS`
  (R$3.000, **obrigatório** — sem isso busca por termo livre traz muito
  resultado errado: acessório/peça avulsa que bate marca ou material por
  coincidência) **e** pelo menos um sinal qualitativo: tier de grupo >= 4,
  quadro de carbono, ou marca em `PERFORMANCE_BRANDS`. Ajuste esses limiares
  e a lista de marcas/grupos ali, não espalhe a lógica pelo notebook.
- A escala de tier (1–6) só é comparável **dentro** da mesma família
  (estrada vs. mtb) — não é um ranking absoluto entre fabricantes.

## Testes

- `tests/test_olx.py` — parse de listagem/detalhe sobre fixtures de HTML
  reais em `tests/fixtures/` (a mecânica de parsing é agnóstica de domínio;
  as fixtures são anúncios reais capturados antes da migração para bikes).
- `tests/test_bikes.py` — extração de specs de bike direto sobre texto.
