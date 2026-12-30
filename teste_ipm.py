"""Exemplo pequeno, conferido à mão: 4 pessoas, 4 indicadores de peso igual, k = 1/2."""
import pandas as pd

from ipm import PESOS, alkire_foster


def test_exemplo_a_mao():
    matriz = pd.DataFrame([[0, 0, 0, 1], [1, 0, 1, 0], [1, 1, 1, 0], [1, 1, 1, 1]], columns=list("abcd"))
    r = alkire_foster(matriz, [1, 1, 1, 1], k=1 / 2, pesos=pd.Series(0.25, index=list("abcd")))
    assert abs(r.H - 3 / 4) < 1e-12          # três pobres em quatro
    assert abs(r.A - (0.5 + 0.75 + 1) / 3) < 1e-12
    assert abs(r.M0 - 9 / 16) < 1e-12


def test_peso_amostral():
    matriz = pd.DataFrame({"a": [1, 0]})
    assert alkire_foster(matriz, [3, 1], k=1, pesos=pd.Series({"a": 1.0})).H == 3 / 4


def test_pesos_somam_um():
    assert abs(PESOS.sum() - 1) < 1e-12
