from scraper.bikes import extract_bike_specs


def test_road_carbon_ultegra():
    s = extract_bike_specs("Bike Speed Cannondale carbono grupo Ultegra tamanho 54 aro 700")
    assert s.category == "road"
    assert s.brand == "Cannondale"
    assert s.frame_material == "carbono"
    assert s.groupset_brand == "shimano"
    assert s.groupset_name == "ultegra"
    assert s.groupset_tier == 5
    assert s.frame_size == "54"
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
    s = extract_bike_specs("MTB Specialized grupo XTR completo")
    assert s.groupset_name == "xtr"
    assert s.groupset_tier == 6
    assert s.high_performance is True  # tier >= 4


def test_tt_triathlon_sram_red():
    s = extract_bike_specs("Bike TT triathlon SRAM Red aro 700")
    assert s.category == "tt"
    assert s.groupset_brand == "sram"
    assert s.groupset_name == "red"
    assert s.groupset_tier == 6
    assert s.high_performance is True


def test_entry_level_no_high_performance_signal():
    s = extract_bike_specs("Bicicleta aço aro 26 sem marca", price_cents=50000)
    assert s.frame_material == "aco"
    assert s.high_performance is False


def test_price_floor_marks_high_performance():
    s = extract_bike_specs("Bike speed usada", price_cents=350000)
    assert s.high_performance is True


def test_no_signals():
    s = extract_bike_specs("Anúncio qualquer sem termos de bike")
    assert s.category is None
    assert s.brand is None
    assert s.frame_material is None
    assert s.groupset_name is None
    assert s.high_performance is False
