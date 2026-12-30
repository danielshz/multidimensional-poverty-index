"""Índice de Pobreza Multidimensional pelo método Alkire-Foster, com a POF 2017-2018 do IBGE.

Cinco dimensões de peso igual: renda, educação, infraestrutura, saúde e nutrição.
"""
import io
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

URL = ("https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2017_2018/"
       "Microdados/Dados_20230713.zip")
ZIP = Path(__file__).parent / "dados" / "Dados_20230713.zip"
MEIO_SALARIO_MINIMO = 954 / 2  # salário mínimo de janeiro de 2018, data de referência da pesquisa
DOMICILIO = ["COD_UPA", "NUM_DOM"]
FAMILIA = DOMICILIO + ["NUM_UC"]  # unidade de consumo: quem divide as despesas
REGIOES = {1: "Norte", 2: "Nordeste", 3: "Sudeste", 4: "Sul", 5: "Centro-Oeste"}

# Cada dimensão vale 1/5, dividido igualmente entre os seus indicadores.
DIMENSOES = {
    "Renda": ["renda"],
    "Educação": ["escolaridade", "frequencia_escolar"],
    "Infraestrutura": ["agua", "saneamento", "energia", "combustivel", "moradia"],
    "Saúde": ["acesso_a_saude"],
    "Nutrição": ["inseguranca_alimentar"],
}
PESOS = pd.Series({ind: 1 / len(DIMENSOES) / len(inds) for inds in DIMENSOES.values() for ind in inds})

# nome: (posição inicial no dicionário do IBGE, tamanho)
CHAVES = {"COD_UPA": (8, 9), "NUM_DOM": (17, 2), "NUM_UC": (19, 1)}
MORADOR = {"UF": (1, 2), "ESTRATO_POF": (3, 4), "TIPO_SITUACAO_REG": (7, 1), **CHAVES, "V0306": (22, 2),
           "V0403": (33, 3), "V0404": (36, 1), "V0405": (37, 1), "V0415": (49, 1), "ANOS_ESTUDO": (76, 2),
           "PESO_FINAL": (92, 14), "RENDA_TOTAL": (106, 10), "NIVEL_INSTRUCAO": (116, 1)}
CASA = {"COD_UPA": (8, 9), "NUM_DOM": (17, 2), "V0202": (20, 1), "V0204": (22, 1), "V0207": (26, 1),
        "V0209": (28, 1), "V02111": (34, 2), "V0212": (38, 1), "V02141": (40, 1), "V02142": (41, 1),
        "V02161": (43, 1), "V02162": (44, 1), "V02163": (45, 1), "V02164": (46, 1), "V6199": (79, 1)}
RESTRICAO = {**CHAVES, "V9013": (33, 1)}


def _ler(arquivo_zip, nome, colunas):
    faixas = [(inicio - 1, inicio - 1 + tamanho) for inicio, tamanho in colunas.values()]
    with arquivo_zip.open(nome) as f:
        return pd.read_fwf(io.TextIOWrapper(f, "latin-1"), colspecs=faixas, names=list(colunas), header=None)


def carregar():
    """Um registro por morador, com os dados da casa e da saúde da família."""
    if not ZIP.exists():
        ZIP.parent.mkdir(exist_ok=True)
        print("Baixando os microdados do IBGE...")
        urllib.request.urlretrieve(URL, ZIP)
    with zipfile.ZipFile(ZIP) as z:
        pessoas = _ler(z, "MORADOR.txt", MORADOR)
        casas = _ler(z, "DOMICILIO.txt", CASA)
        restricao = _ler(z, "RESTRICAO_PRODUTOS_SERVICOS_SAUDE.txt", RESTRICAO)

    pessoas = pessoas[pessoas.V0306 <= 16]  # sem pensionistas e empregados domésticos
    sem_acesso = restricao[restricao.V9013.isin([1, 2, 3])][FAMILIA].drop_duplicates().assign(SEM_ACESSO=1)
    d = pessoas.merge(casas, on=DOMICILIO, how="left", validate="many_to_one")
    d = d.merge(sem_acesso, on=FAMILIA, how="left", validate="many_to_one")
    d["SEM_ACESSO"] = d.SEM_ACESSO.fillna(0)
    d["RENDA_PC"] = d.RENDA_TOTAL / d.groupby(FAMILIA).UF.transform("size")
    d["regiao"] = (d.UF // 10).map(REGIOES)
    return d


def privacoes(d):
    """Privação de cada indicador (0 ou 1), igual para todos da mesma família."""
    familia = [d[c] for c in FAMILIA]
    estudou = (d.ANOS_ESTUDO >= 6) & (d.V0403 >= 10)
    fora_da_escola = d.V0403.between(6, 17) & (d.V0415 == 2) & ~(d.NIVEL_INSTRUCAO >= 5)
    return pd.DataFrame({
        "renda": d.RENDA_PC < MEIO_SALARIO_MINIMO,
        "escolaridade": ~estudou.groupby(familia).transform("any"),
        "frequencia_escolar": fora_da_escola.groupby(familia).transform("any"),
        "agua": (d.V0209 != 1) | ~d.V0207.isin([1, 2]),
        "saneamento": (d.V02111 == 0) | ~d.V0212.isin([1, 2]),
        "energia": (d.V02141 != 1) & (d.V02142 != 1),
        "combustivel": (d.V02162 == 1) & (d.V02161 != 1) & (d.V02163 != 1),
        "moradia": d.V0202.isin([3, 5, 6]) | d.V0204.isin([4, 5]),
        "acesso_a_saude": d.SEM_ACESSO == 1,
        "inseguranca_alimentar": d.V6199.isin([3, 4]),
    }).astype("int8")


def familias(d, matriz):
    """Uma linha por família: privações, peso (em pessoas) e características que não entram no índice."""
    chave = [d[c] for c in FAMILIA]
    chefe = d[d.V0306 == 1].set_index(FAMILIA)
    f = matriz.groupby(chave).first()
    f["peso"] = d.PESO_FINAL.groupby(chave).sum()
    f["norte_nordeste"] = chefe.UF // 10 <= 2
    f["rural"] = chefe.TIPO_SITUACAO_REG == 2
    f["criancas"] = (d.V0403 < 15).groupby(chave).sum()
    f["idosos"] = (d.V0403 >= 60).groupby(chave).sum()
    f["conjuge"] = d.V0306.isin([2, 3]).groupby(chave).any()
    f["chefe_idade"] = chefe.V0403
    f["chefe_mulher"] = chefe.V0404 == 2
    f["chefe_negra_ou_indigena"] = chefe.V0405.isin([2, 4, 5])
    return f


def alkire_foster(matriz, peso, k=1 / 3, pesos=PESOS):
    """H (incidência), A (intensidade) e M0 = H x A."""
    escore = matriz[pesos.index].to_numpy() @ pesos.to_numpy()
    pobre = escore >= k - 1e-9
    peso = np.asarray(peso, dtype=float)
    h = peso[pobre].sum() / peso.sum()
    m0 = (escore * pobre * peso).sum() / peso.sum()
    return pd.Series({"H": h, "A": m0 / h if h else 0.0, "M0": m0})


def margem_95(valor, dados):
    """Margem de 95% de uma média ponderada, pela variação entre as UPAs de cada estrato."""
    w = dados.PESO_FINAL
    desvio = (valor - (valor * w).sum() / w.sum()) * w / w.sum()
    upas = desvio.groupby([dados.ESTRATO_POF, dados.COD_UPA]).sum()
    estratos = upas.groupby(level=0).agg(["var", "size"])
    return 1.96 * np.sqrt((estratos["var"] * estratos["size"]).sum())
