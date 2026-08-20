# OLX Bikes

Scraper + notebook para achar **bikes speed/road, TT e MTB de alta performance**
usadas na OLX e comparar preços por marca, material do quadro e grupo de
transmissão.

## Pipeline

```
fetch (httpx + curl_cffi, 1 req/s) → parse (BeautifulSoup/JSON-LD)
    → specs por regex (marca/quadro/grupo/aro) → pandas/CSV → análise no notebook
```

Sem servidor, sem banco de dados, sem LLM: um notebook Jupyter faz a coleta, a
extração de specs e a análise (estatísticas + gráficos) de ponta a ponta.

"Alta performance" exige **preço >= R$3.000** (obrigatório — filtra resultado
errado de busca por termo livre: acessório, peça avulsa, bike infantil que
bate marca/material por coincidência mas custa pouco) **e** pelo menos um
destes sinais:

- Grupo de transmissão tier 4+ de 6 — Shimano 105/Ultegra/Dura-Ace ou
  Deore XT/SLX/XT/XTR, SRAM Rival/Force/Red ou GX/X01/XX1, Campagnolo
  Centaur+
- Quadro de carbono
- Marca de performance (Specialized, Trek, Cannondale, Cervélo, Caloi, Soul,
  Sense, Oggi, ...)

## Setup

Requer Python 3.13+ e [uv](https://docs.astral.sh/uv/).

```bash
uv sync                     # instala dependências (inclui Jupyter)
uv run jupyter notebook analise_bikes.ipynb
```

## Uso

Abra `analise_bikes.ipynb` e rode as células em ordem:

1. **Config** — ajuste `QUERIES` (termos de busca) e `REGION` (slug de região
   da OLX, ex.: `estado-sp`, `brasil`).
2. **Coleta** — `coletar()` busca a listagem (1 req/s) e o detalhe de cada
   anúncio (JSON-LD: descrição completa, preço, imagens).
3. **Extração de specs** — `scraper.bikes.extract_bike_specs()` (regex sobre
   título+descrição, sem LLM) resolve categoria, marca, material do quadro,
   grupo de transmissão, aro, tamanho de quadro e ano do modelo.
4. **Persistência** — salva/atualiza `data/anuncios.csv` (dedup por URL). Rode
   o notebook de novo em outro dia para acumular histórico; para só analisar
   dados já salvos, pule as células de coleta e carregue o CSV direto.
5. **Achar uma bike** — as ferramentas pensadas para escolher uma bike, não só
   olhar o mercado: `buscar()` filtra por categoria/orçamento/tamanho/marca/
   tier mínimo de grupo e devolve uma tabela ordenada por custo-benefício
   (com link do anúncio); tabelas de melhores ofertas geral e por categoria
   (maior desconto vs. mediana do mercado para a mesma categoria+tier).
6. **Visão geral do mercado** — gráficos agregados de contexto: preço × tier
   do grupo, distribuição de preço por categoria (boxplot), preço médio por
   marca, preço mediano por material do quadro × categoria, preço × ano do
   modelo (depreciação), distribuição de tamanho de quadro e preço mediano
   por aro (MTB).

## Estrutura

```
scraper/
├── client.py     # OlxClient: fetch com curl_cffi (fingerprint de browser), rate limit, retry
├── olx.py        # OlxScraper: parse de listagem e detalhe (JSON-LD)
├── dates.py       # parse de datas relativas da OLX
├── base.py         # RawAd (dataclass)
└── bikes.py         # extração de specs de bike por regex + classificação "alta performance"
analise_bikes.ipynb  # coleta + análise, célula por célula
data/                # anuncios.csv (gerado; não versionado)
tests/                # testes offline (fixtures de HTML reais + regex de specs)
```

## Testes

```bash
uv run pytest
```

Testes são offline (sem rede): parsing de listagem/detalhe usa fixtures de
HTML reais em `tests/fixtures/`; a extração de specs de bike é testada
diretamente sobre texto.
