# Índice de Pobreza Multidimensional do Brasil

Mede a pobreza em cinco dimensões (renda, educação, infraestrutura, saúde e nutrição) com o método Alkire-Foster e os microdados públicos da POF 2017-2018, do IBGE.

Em 2017-2018, 15,8% da população (cerca de 33 milhões de pessoas) era multidimensionalmente pobre: 31,3% no Norte e 6,5% no Sul. Saúde, renda e nutrição respondem por nove décimos do índice.

O notebook também investiga, com SVD, agrupamento e árvore de decisão, se há indicadores redundantes, perfis de pobreza e quais características das famílias mais se associam a ela.

## Conteúdo

- `indice_pobreza_multidimensional.ipynb`: a análise, já executada.
- `ipm.py`: leitura dos dados, indicadores, pesos, cálculo do índice e margens de erro.
- `teste_ipm.py`: testes com um exemplo conferido à mão.

## Como executar

    pip install -r requirements.txt
    pytest teste_ipm.py
    jupyter notebook indice_pobreza_multidimensional.ipynb

Na primeira vez, o notebook baixa os microdados do IBGE.

## Autoria

Daniel Arruda Ponte. Código sob a licença MIT. Dados: IBGE, POF 2017-2018.
