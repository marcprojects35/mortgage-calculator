# mortgage-calculator

Quanto a casa custa de verdade — não só a parcela.

Uma tabela de amortização mostra juros e saldo. Ela não mostra o dinheiro
que você precisa na assinatura (entrada + ITBI/cartório), nem o seguro e a
taxa de administração embutidos em cada parcela, nem o CET. É isso que esta
ferramenta calcula.

## Uso

```bash
python mortgage_calculator.py --property-value 500000 --down-payment 100000 --annual-rate 10.5 --years 30
python mortgage_calculator.py --property-value 500000 --down-payment 100000 --annual-rate 10.5 --system sac --json
```

## O que você recebe

- Valor financiado e dinheiro necessário na assinatura
- Primeira e última parcela, já com seguro mensal e taxa de administração
- CET anual (custo efetivo total), calculado por IRR sobre o fluxo real
- Renda mínima para a parcela caber em 30% do orçamento
- Custo total da casa: entrada + custos iniciais + todas as parcelas

## Decisões técnicas

- `Decimal` para dinheiro, arredondado ao centavo a cada parcela.
- Taxa anual efetiva convertida para mensal por raiz 12, nunca dividida
  por 12 — dividir subestima o custo.
- CET por bisseção sobre o fluxo de caixa líquido, incluindo custos
  iniciais: é o número comparável entre propostas de bancos diferentes.
- Somente biblioteca padrão; seguro e custos iniciais são parâmetros,
  porque variam por banco, cidade e idade de quem financia.

## Trade-off

Os percentuais padrão de ITBI/cartório (4%) e seguro (0,03% do saldo ao
mês) são estimativas de mercado, não cotação. Para decidir entre bancos,
passe os valores reais da proposta com `--upfront-percent`,
`--insurance-monthly-percent` e `--admin-fee` e compare o CET.
