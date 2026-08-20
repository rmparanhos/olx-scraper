"""Extração determinística (regex) de specs de bike a partir de título/descrição.

Sem LLM: cobre o que dá para resolver com padrões de texto (categoria, marca,
material do quadro, grupo de transmissão, aro, tamanho do quadro, ano do
modelo) e classifica "alta performance" combinando esses sinais com o preço.
"""
import re
from dataclasses import dataclass
from datetime import datetime

_MTB_RE = re.compile(
    r"\b(mtb|mountain\s?bike|montanha|downhill|enduro|cross\s?country|xc|"
    r"full\s?suspension|hardtail)\b",
    re.IGNORECASE,
)
_TT_RE = re.compile(
    r"\b(tt|contra[\s-]?rel[oó]gio|triathlon|triatlo|time\s?trial)\b",
    re.IGNORECASE,
)
_ROAD_RE = re.compile(r"\b(speed|estrada|road\s?bike|rodas?\s?700)\b", re.IGNORECASE)

PERFORMANCE_BRANDS = {
    "specialized", "trek", "cannondale", "giant", "scott", "cervelo", "cervélo",
    "bianchi", "colnago", "pinarello", "look", "merida", "focus", "cube",
    "canyon", "bmc", "wilier", "orbea", "caloi", "soul", "sense", "oggi",
    "tsw", "venzo", "groove", "audax", "gios",
}
_BRAND_RE = re.compile(
    r"\b(" + "|".join(sorted(PERFORMANCE_BRANDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

_CARBON_RE = re.compile(r"\b(carbono|carbon)\b", re.IGNORECASE)
_ALUMINUM_RE = re.compile(r"\b(alum[ií]nio|aluminum|alloy)\b", re.IGNORECASE)
_STEEL_RE = re.compile(r"\b(a[çc]o(?!\s*inox)|steel)\b", re.IGNORECASE)

# Tier 1 (entrada) a 6 (topo de linha), escala aproximada e comparável só
# dentro da mesma família (road vs mtb) — usada como sinal de "alta
# performance" (>= 4), não como ranking absoluto entre fabricantes.
_GROUPSETS: dict[str, tuple[str, int]] = {
    # Shimano estrada
    "claris": ("shimano", 1), "sora": ("shimano", 2), "tiagra": ("shimano", 3),
    "105": ("shimano", 4), "ultegra": ("shimano", 5),
    "dura-ace": ("shimano", 6), "dura ace": ("shimano", 6),
    # Shimano mtb
    "altus": ("shimano", 1), "acera": ("shimano", 1), "alivio": ("shimano", 2),
    "deore xt": ("shimano", 5), "deore": ("shimano", 3), "slx": ("shimano", 4),
    "xtr": ("shimano", 6), "xt": ("shimano", 5),
    # SRAM estrada
    "apex": ("sram", 2), "rival": ("sram", 3), "force": ("sram", 5), "red": ("sram", 6),
    # SRAM mtb
    "sx eagle": ("sram", 1), "nx eagle": ("sram", 2), "gx eagle": ("sram", 4),
    "x01 eagle": ("sram", 5), "xx1 eagle": ("sram", 6),
    "sx": ("sram", 1), "nx": ("sram", 2), "gx": ("sram", 4),
    "x01": ("sram", 5), "xx1": ("sram", 6),
    # Campagnolo
    "veloce": ("campagnolo", 2), "centaur": ("campagnolo", 3), "chorus": ("campagnolo", 5),
    "super record": ("campagnolo", 6), "record": ("campagnolo", 6),
    # microSHIFT
    "microshift": ("microshift", 3),
}
_GROUPSET_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(_GROUPSETS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

_WHEEL_RE = re.compile(r"\baro\s*(26|27[.,]?5|29)\b", re.IGNORECASE)
_FRAME_SIZE_NUM_RE = re.compile(r"\b(?:tamanho|tam\.?|quadro|size)\s*:?\s*(4[4-9]|5\d|6[0-4])\b", re.IGNORECASE)
_FRAME_SIZE_LETTER_RE = re.compile(r"\b(?:tamanho|tam\.?|quadro|size)\s*:?\s*(xxs|xs|s|m|l|xl|xxl)\b", re.IGNORECASE)

# Ano do modelo: "ano 2022"/"modelo 2022" é um sinal explícito e prevalece;
# sem contexto, um 4-dígitos plausível isolado no texto ainda costuma ser o
# ano (vendedores citam sem a palavra "ano" com frequência).
_YEAR_CONTEXT_RE = re.compile(r"\b(?:ano|modelo|mod\.?)\s*:?\s*(19[9]\d|20[0-3]\d)\b", re.IGNORECASE)
_YEAR_BARE_RE = re.compile(r"(?<!\d)(19[9]\d|20[0-3]\d)(?!\d)")
_MIN_YEAR = 1990

HIGH_PERFORMANCE_PRICE_FLOOR_CENTS = 300_000  # R$3.000 — piso obrigatório, filtra buscas incorretas


@dataclass
class BikeSpec:
    category: str | None = None  # "road" | "tt" | "mtb"
    brand: str | None = None
    frame_material: str | None = None  # "carbono" | "aluminio" | "aco"
    groupset_brand: str | None = None
    groupset_name: str | None = None
    groupset_tier: int | None = None  # 1 (entrada) a 6 (topo de linha)
    wheel_size: str | None = None
    frame_size: str | None = None
    year: int | None = None
    high_performance: bool = False


def classify_category(text: str) -> str | None:
    """TT/triathlon e MTB têm termos mais específicos; "speed"/"estrada" é o fallback."""
    if _TT_RE.search(text):
        return "tt"
    if _MTB_RE.search(text):
        return "mtb"
    if _ROAD_RE.search(text):
        return "road"
    return None


def extract_frame_material(text: str) -> str | None:
    if _CARBON_RE.search(text):
        return "carbono"
    if _ALUMINUM_RE.search(text):
        return "aluminio"
    if _STEEL_RE.search(text):
        return "aco"
    return None


def extract_groupset(text: str) -> tuple[str, str, int] | None:
    """Entre todas as menções de grupo no texto, fica com a de maior tier."""
    best: tuple[str, str, int] | None = None
    for m in _GROUPSET_RE.finditer(text):
        name = m.group(1).lower()
        brand, tier = _GROUPSETS[name]
        if best is None or tier > best[2]:
            best = (brand, name, tier)
    return best


def extract_brand(text: str) -> str | None:
    m = _BRAND_RE.search(text)
    return m.group(1).title() if m else None


def extract_wheel_size(text: str) -> str | None:
    m = _WHEEL_RE.search(text)
    return m.group(1).replace(",", ".") if m else None


def extract_frame_size(text: str) -> str | None:
    m = _FRAME_SIZE_NUM_RE.search(text)
    if m:
        return m.group(1)
    m = _FRAME_SIZE_LETTER_RE.search(text)
    return m.group(1).upper() if m else None


def extract_year(text: str, max_year: int | None = None) -> int | None:
    max_year = max_year if max_year is not None else datetime.now().year + 1
    m = _YEAR_CONTEXT_RE.search(text)
    if m:
        year = int(m.group(1))
        if _MIN_YEAR <= year <= max_year:
            return year
    m = _YEAR_BARE_RE.search(text)
    if m:
        year = int(m.group(1))
        if _MIN_YEAR <= year <= max_year:
            return year
    return None


def extract_bike_specs(text: str, price_cents: int | None = None) -> BikeSpec:
    groupset = extract_groupset(text)
    frame_material = extract_frame_material(text)
    brand = extract_brand(text)
    groupset_tier = groupset[2] if groupset else None

    # Preço mínimo é obrigatório (não só mais um sinal entre outros): buscas
    # por termo livre trazem muito resultado errado (acessório, bike infantil,
    # peça avulsa) que bate marca/material por coincidência mas custa pouco.
    high_performance = (
        price_cents is not None
        and price_cents >= HIGH_PERFORMANCE_PRICE_FLOOR_CENTS
        and (
            (groupset_tier is not None and groupset_tier >= 4)
            or frame_material == "carbono"
            or (brand is not None and brand.lower() in PERFORMANCE_BRANDS)
        )
    )

    return BikeSpec(
        category=classify_category(text),
        brand=brand,
        frame_material=frame_material,
        groupset_brand=groupset[0] if groupset else None,
        groupset_name=groupset[1] if groupset else None,
        groupset_tier=groupset_tier,
        wheel_size=extract_wheel_size(text),
        frame_size=extract_frame_size(text),
        year=extract_year(text),
        high_performance=high_performance,
    )
