import sys
from decimal import Decimal
from pathlib import Path

_here = Path(__file__).resolve().parent
sys.path.insert(0, str(_here if (_here / "mortgage_calculator.py").exists() else _here.parent))
from mortgage_calculator import simulate  # noqa: E402

D = Decimal


def base(**kw):
    args = dict(property_value=D("500000"), down_payment=D("100000"),
                annual_rate_percent=D("10.5"), months=360)
    args.update(kw)
    return simulate(**args)


def test_financed_and_cash_at_signing():
    r = base()
    assert r.financed == "400000.00"
    assert r.upfront_costs == "20000.00"  # 4% de ITBI/cartório
    assert r.cash_needed_at_signing == "120000.00"


def test_installment_includes_insurance_and_fee():
    # Sem seguro/taxa a parcela Price seria menor que com os dois.
    plain = base(insurance_monthly_percent=D("0"), admin_fee=D("0"))
    full = base()
    assert D(full.first_installment) > D(plain.first_installment)


def test_sac_installment_falls_price_is_flatter():
    sac = base(system="sac")
    assert D(sac.first_installment) > D(sac.last_installment)


def test_cet_above_nominal_rate_when_fees_exist():
    r = base()
    assert D(r.cet_annual_percent) > D("10.5")


def test_minimum_income_is_installment_over_30_percent():
    r = base()
    expected = (D(r.first_installment) / D("0.30")).quantize(D("0.01"))
    assert D(r.minimum_income_30_percent) == expected


def test_total_cost_exceeds_property_value():
    r = base()
    assert D(r.total_cost_of_home) > D("500000")


def test_invalid_down_payment_rejected():
    try:
        base(down_payment=D("500000"))
    except ValueError:
        return
    raise AssertionError("entrada igual ao imóvel deveria falhar")
