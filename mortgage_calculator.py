#!/usr/bin/env python3
"""Custo total real de um financiamento imobiliário.

Diferente de uma tabela de amortização genérica: aqui a pergunta é
"quanto a casa custa de verdade?" — entrada, custos iniciais
(ITBI/cartório), seguro mensal, taxa de administração, CET e a
renda mínima para a parcela caber em 30% do orçamento.
Somente biblioteca padrão. Valores em Decimal, ao centavo.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass
class MortgageResult:
    property_value: str
    down_payment: str
    financed: str
    upfront_costs: str
    cash_needed_at_signing: str
    first_installment: str
    last_installment: str
    total_paid_installments: str
    total_cost_of_home: str
    cet_annual_percent: str
    minimum_income_30_percent: str
    system: str
    months: int


def monthly_rate(annual_percent: Decimal) -> Decimal:
    """Taxa anual efetiva -> mensal efetiva (não divide por 12)."""
    annual = float(annual_percent) / 100.0
    return Decimal(str((1.0 + annual) ** (1.0 / 12.0) - 1.0))


def simulate(
    property_value: Decimal,
    down_payment: Decimal,
    annual_rate_percent: Decimal,
    months: int,
    system: str = "price",
    upfront_percent: Decimal = Decimal("4"),
    insurance_monthly_percent: Decimal = Decimal("0.03"),
    admin_fee: Decimal = Decimal("25"),
) -> MortgageResult:
    if property_value <= 0:
        raise ValueError("valor do imóvel deve ser positivo")
    if not (Decimal("0") <= down_payment < property_value):
        raise ValueError("entrada deve ser menor que o valor do imóvel")
    if months <= 0:
        raise ValueError("prazo deve ser positivo")
    if annual_rate_percent < 0:
        raise ValueError("taxa não pode ser negativa")
    if system not in ("price", "sac"):
        raise ValueError("sistema deve ser 'price' ou 'sac'")

    financed = property_value - down_payment
    upfront = money(property_value * upfront_percent / 100)
    rate = monthly_rate(annual_rate_percent)
    insurance_rate = insurance_monthly_percent / 100

    balance = financed
    installments: list[Decimal] = []
    cashflows: list[float] = [float(financed - upfront)]  # líquido recebido
    if system == "price" and rate > 0:
        base = financed * rate / (1 - (1 + rate) ** (-months))
    elif system == "price":
        base = financed / months
    else:
        base = financed / months  # amortização constante (SAC)

    for month in range(1, months + 1):
        interest = balance * rate
        insurance = balance * insurance_rate
        if system == "price":
            amortization = base - interest
            if month == months:
                amortization = balance
            installment = amortization + interest + insurance + admin_fee
        else:
            amortization = min(base, balance)
            installment = amortization + interest + insurance + admin_fee
        balance -= amortization
        installment = money(installment)
        installments.append(installment)
        cashflows.append(-float(installment))

    cet_monthly = _irr(cashflows)
    cet_annual = (1.0 + cet_monthly) ** 12 - 1.0 if cet_monthly is not None else 0.0
    total_installments = money(sum(installments))
    first = installments[0]
    return MortgageResult(
        property_value=str(money(property_value)),
        down_payment=str(money(down_payment)),
        financed=str(money(financed)),
        upfront_costs=str(upfront),
        cash_needed_at_signing=str(money(down_payment + upfront)),
        first_installment=str(first),
        last_installment=str(installments[-1]),
        total_paid_installments=str(total_installments),
        total_cost_of_home=str(money(down_payment + upfront + total_installments)),
        cet_annual_percent=f"{cet_annual * 100:.2f}",
        minimum_income_30_percent=str(money(first / Decimal("0.30"))),
        system=system,
        months=months,
    )


def _irr(cashflows: list[float]) -> float | None:
    """IRR mensal por bisseção; None se não houver troca de sinal."""
    def npv(r: float) -> float:
        total, discount = 0.0, 1.0
        for cf in cashflows:
            total += cf * discount
            discount /= 1.0 + r
            if abs(total) > 1e18:
                break
        return total

    lo, hi = -0.05, 1.0
    if npv(lo) * npv(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def parse_decimal(text: str) -> Decimal:
    try:
        return Decimal(text.replace(",", "."))
    except InvalidOperation:
        raise argparse.ArgumentTypeError(f"número inválido: {text}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Quanto a casa custa de verdade: entrada, ITBI/cartório, "
        "seguro, taxa de administração, CET e renda mínima."
    )
    p.add_argument("--property-value", type=parse_decimal, required=True,
                   help="valor do imóvel, ex.: 500000")
    p.add_argument("--down-payment", type=parse_decimal, required=True,
                   help="entrada, ex.: 100000")
    p.add_argument("--annual-rate", type=parse_decimal, required=True,
                   help="taxa anual efetiva em %%, ex.: 10.5")
    p.add_argument("--years", type=int, default=30, help="prazo em anos (padrão: 30)")
    p.add_argument("--system", choices=["price", "sac"], default="price")
    p.add_argument("--upfront-percent", type=parse_decimal, default=Decimal("4"),
                   help="custos iniciais (ITBI/cartório) em %% do imóvel (padrão: 4)")
    p.add_argument("--insurance-monthly-percent", type=parse_decimal,
                   default=Decimal("0.03"),
                   help="seguro mensal em %% do saldo devedor (padrão: 0.03)")
    p.add_argument("--admin-fee", type=parse_decimal, default=Decimal("25"),
                   help="taxa de administração mensal (padrão: 25)")
    p.add_argument("--json", action="store_true", help="saída em JSON")
    args = p.parse_args(argv)

    try:
        result = simulate(
            args.property_value, args.down_payment, args.annual_rate,
            args.years * 12, args.system, args.upfront_percent,
            args.insurance_monthly_percent, args.admin_fee,
        )
    except ValueError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
        return 0

    def brl(v: str) -> str:
        return f"R$ {Decimal(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    print(f"Imóvel: {brl(result.property_value)} | entrada: {brl(result.down_payment)}"
          f" | financiado: {brl(result.financed)}")
    print(f"Custos iniciais (ITBI/cartório): {brl(result.upfront_costs)}")
    print(f"Dinheiro na assinatura: {brl(result.cash_needed_at_signing)}")
    print(f"Parcela ({result.system.upper()}, {result.months} meses): "
          f"{brl(result.first_installment)} -> {brl(result.last_installment)}"
          " (com seguro e taxa)")
    print(f"CET: {result.cet_annual_percent.replace('.', ',')}% ao ano")
    print(f"Renda mínima (parcela = 30%): {brl(result.minimum_income_30_percent)}")
    print(f"Custo total da casa: {brl(result.total_cost_of_home)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
