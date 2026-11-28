# Metodologia — testes, projeções e valores reais

## Escopo e dados
As análises usam a base financeira consolidada existente no projeto: Brisanet, Desktop e Unifique, exercícios de 2020 a 2025, provenientes das DFP consolidadas da CVM. Nenhuma observação financeira foi adicionada, removida ou estimada na base histórica.

## Hipóteses
- **H1 — Estrutura de endividamento:** Spearman entre dívida líquida/EBITDA e peso do resultado financeiro sobre o EBIT; e entre esse peso e margem líquida.
- **H2 — Intensidade de capital:** Spearman entre depreciação e amortização/receita e margem líquida.
- **H3 — Qualidade do resultado:** teste exato bilateral dos sinais de FCO menos lucro líquido, desconsiderando empates.

Nos testes de Spearman, as permutações são feitas dentro de cada empresa. Isso evita embaralhar diretamente observações entre companhias, mas não elimina autocorrelação temporal nem diferenças estruturais. Com até 18 observações, os resultados são exploratórios e não demonstram causalidade. O teste H3 avalia a frequência de FCO acima do lucro; não é uma regra universal de qualidade contábil.

## Projeções
Receita líquida, EBITDA e lucro líquido são projetados individualmente por empresa com tendência linear simples sobre os seis exercícios. O intervalo é um intervalo aproximado de predição de 95%, usando erro residual e quantil t de Student para poucos graus de liberdade. Cenários baixo e alto correspondem a uma variação de um erro residual em torno da tendência. Não há sazonalidade estimável com dados anuais e seis pontos não sustentam modelos temporais complexos. As projeções são cenários indicativos, não guidance das companhias.

## Correção pelo IPCA
O arquivo data/ipca_anual.csv contém as variações acumuladas no ano publicadas pelo IBGE: 2020 4,52%; 2021 10,06%; 2022 5,79%; 2023 4,62%; 2024 4,83%; 2025 4,26%. O fator de cada exercício é o produto das taxas dos anos posteriores até o ano-base. Assim, os valores são expressos em reais de dezembro do ano-base escolhido (padrão: 2025). A correção é aplicada apenas na camada analítica; o banco e os valores nominais originais permanecem intactos.

Fonte oficial: IBGE, série histórica do IPCA — https://www.ibge.gov.br/estatisticas/economicas/precos-e-custos/9256-indice-nacional-de-precos-ao-consumidor-am-plo.html?=&t=series-historicas
