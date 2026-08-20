from scraper.bikes import extract_bike_specs, extract_year


def test_road_carbon_ultegra():
    s = extract_bike_specs(
        "Bike Speed Cannondale carbono grupo Ultegra tamanho 54 aro 700 ano 2022",
        price_cents=800000,
    )
    assert s.category == "road"
    assert s.brand == "Cannondale"
    assert s.frame_material == "carbono"
    assert s.groupset_brand == "shimano"
    assert s.groupset_name == "ultegra"
    assert s.groupset_tier == 5
    assert s.frame_size == "54"
    assert s.year == 2022
    assert s.high_performance is True


def test_mtb_deore_alloy():
    s = extract_bike_specs("Mountain bike aro 29 aluminio grupo Deore tamanho M")
    assert s.category == "mtb"
    assert s.frame_material == "aluminio"
    assert s.groupset_name == "deore"
    assert s.groupset_tier == 3
    assert s.wheel_size == "29"
    assert s.frame_size == "M"
    assert s.high_performance is False  # deore (tier 3) não bate o limiar sozinho


def test_mtb_xtr_beats_xt_substring():
    s = extract_bike_specs("MTB Specialized grupo XTR completo", price_cents=650000)
    assert s.groupset_name == "xtr"
    assert s.groupset_tier == 6
    assert s.high_performance is True  # tier >= 4 + preço acima do piso


def test_tt_triathlon_sram_red():
    s = extract_bike_specs("Bike TT triathlon SRAM Red aro 700", price_cents=1200000)
    assert s.category == "tt"
    assert s.groupset_brand == "sram"
    assert s.groupset_name == "red"
    assert s.groupset_tier == 6
    assert s.high_performance is True


def test_entry_level_no_high_performance_signal():
    s = extract_bike_specs("Bicicleta aço aro 26 sem marca", price_cents=50000)
    assert s.frame_material == "aco"
    assert s.high_performance is False


def test_price_alone_is_not_enough():
    # preço acima do piso mas sem material/grupo/marca de performance
    s = extract_bike_specs("Bike speed usada", price_cents=350000)
    assert s.high_performance is False


def test_low_price_rejected_despite_strong_signal():
    # o preço mínimo é obrigatório: filtra resultado de busca incorreto
    # (acessório, peça avulsa) que bate marca/material por coincidência
    s = extract_bike_specs("Guidão carbono Specialized", price_cents=15000)
    assert s.frame_material == "carbono"
    assert s.brand == "Specialized"
    assert s.high_performance is False


def test_no_signals():
    s = extract_bike_specs("Anúncio qualquer sem termos de bike")
    assert s.category is None
    assert s.brand is None
    assert s.frame_material is None
    assert s.groupset_name is None
    assert s.year is None
    assert s.high_performance is False


def test_extract_year_with_context():
    assert extract_year("Trek Domane modelo 2021 impecável") == 2021
    assert extract_year("Bike ano: 2019 usada") == 2019


def test_extract_year_bare_fallback():
    assert extract_year("Cannondale CAAD13 2020 105") == 2020


def test_extract_year_ignores_out_of_range():
    assert extract_year("Quadro tamanho 54, 12500 km rodados", max_year=2026) is None
    assert extract_year("Bike ano 1899", max_year=2026) is None


def test_extract_year_respects_max_year():
    assert extract_year("Modelo 2030 disponível", max_year=2026) is None
