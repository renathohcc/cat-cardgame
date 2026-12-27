"""Etapa A: `data/stage.json`, `check_stage`, exemplos invalidos e os arquivos de assets prometidos
na especificacao e nos contratos de 2026-12-26."""
from __future__ import annotations

import copy
import importlib.util
import json
import struct
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from etapaA_helpers import ROOT, TONHO

DATA = ROOT / "data"
ASSETS = ROOT / "assets"
EXEMPLOS = DATA / "schemas" / "examples"

spec = importlib.util.spec_from_file_location("validate_data_etapaA", DATA / "validate_data.py")
validate_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_data)

DOCS = {p.stem: json.loads(p.read_text("utf-8")) for p in sorted(DATA.glob("*.json"))}
STAGE = DOCS["stage"]
RIVAL = STAGE["rivais"][TONHO]
SCHEMA = json.loads((DATA / "schemas" / "stage.schema.json").read_text("utf-8"))

# docs/propostas/2026-12-26-roteiro-voz-tonho.md, sem as marcacoes entre colchetes (textos);
# frequencias da especificacao: momento -> (chance, textos)
FALAS = {
    "entrada": (1.0, ["Hoje é meu dia! Eu acho.", "Achei um trevo! Era mato."]),
    "carta_forte": (0.33, ["Segura essa, que eu treinei!", "Vai, Trovão! Quer dizer... Bigode!"]),
    "golpe_no_lider": (1.0, ["Ai! Logo no dedinho azarado!", "Quem botou azar no chão?!"]),
    "perde_gato": (0.33, ["Calma, ele tá só ensaiando.", "Esse era o bom... de novo."]),
    "lider_em_perigo": (1.0, ["Pato da sorte, faz alguma coisa!", "Isso tudo faz parte do plano!"]),
    "golpe_final": (1.0, ["Olha a sorte! Olha ela!", "Mãe, filma isso aqui!"]),
    "vitoria": (1.0, ["Ganhei?! Alguém viu?! GANHEI!"]),
    "derrota": (1.0, ["Foi o vento. Revanche amanhã?"]),
}
AUDIOS = [(m, n, ln) for m, f in RIVAL["falas"].items() for n, ln in enumerate(f["linhas"], 1)]


def erros_stage(mudar) -> tuple[int, dict]:
    d = copy.deepcopy(DOCS)
    mudar(d["stage"])
    return validate_data.check_stage(d), d


# ------------------------------------------------------------------ check_stage
def test_stage_real_passa_no_schema_e_nas_referencias(capsys):
    assert list(Draft202012Validator(SCHEMA).iter_errors(STAGE)) == []
    assert validate_data.check_stage(DOCS) == 0
    assert "aviso" not in capsys.readouterr().out, "algum asset do stage.json ainda falta"


def rival_inexistente(s):
    s["rivais"]["rival-fantasma"] = s["rivais"].pop(TONHO)


def limiares_iguais(s):
    s["golpes"] = {"leve_ate": 4, "medio_ate": 4}


def limiares_invertidos(s):
    s["golpes"] = {"leve_ate": 5, "medio_ate": 3}


def audio_com_momento_errado(s):
    s["rivais"][TONHO]["falas"]["entrada"]["linhas"][0]["audio"] = "voz/tonho/derrota_1.ogg"


def audio_com_numero_trocado(s):
    s["rivais"][TONHO]["falas"]["entrada"]["linhas"][1]["audio"] = "voz/tonho/entrada_1.ogg"


def audio_com_nome_curto(s):
    s["rivais"][TONHO]["falas"]["carta_forte"]["linhas"][0]["audio"] = "voz/tonho/carta_1.ogg"


@pytest.mark.parametrize("mudar,trecho", [
    (rival_inexistente, "rival-fantasma"),
    (limiares_iguais, "leve_ate"),
    (limiares_invertidos, "leve_ate"),
    (audio_com_momento_errado, "entrada_1.ogg"),
    (audio_com_numero_trocado, "entrada_2.ogg"),
    (audio_com_nome_curto, "carta_forte_1.ogg"),
])
def test_check_stage_recusa(mudar, trecho, capsys):
    erros, _ = erros_stage(mudar)
    assert erros >= 1
    assert trecho in capsys.readouterr().out


def test_check_stage_asset_ausente_so_avisa(capsys):
    def sem_arte(s):
        s["rivais"][TONHO]["retrato"] = "rivals/ainda-nao-desenhado"

    erros, _ = erros_stage(sem_arte)
    assert erros == 0
    assert "aviso" in capsys.readouterr().out


def test_check_stage_sem_o_arquivo_falha():
    d = {k: v for k, v in DOCS.items() if k != "stage"}
    assert validate_data.check_stage(d) >= 1


# ------------------------------------------------------------------ exemplos do schema
def test_exemplo_valido_de_stage_passa():
    ex = json.loads((EXEMPLOS / "stage.example.json").read_text("utf-8"))
    assert list(Draft202012Validator(SCHEMA).iter_errors(ex)) == []


@pytest.mark.parametrize("nome,onde", [
    ("balao_longo", "texto"),
    ("chance_acima_de_1", "chance"),
    ("momento_ausente", "falas"),
    ("vitoria_com_duas_linhas", "vitoria"),
])
def test_exemplo_invalido_de_stage_e_recusado_pelo_motivo_certo(nome, onde):
    ex = json.loads((EXEMPLOS / "invalid" / f"stage.invalid_{nome}.json").read_text("utf-8"))
    erros = list(Draft202012Validator(SCHEMA).iter_errors(ex))
    assert erros
    assert any(onde in [str(p) for p in e.absolute_path] for e in erros), [list(e.absolute_path) for e in erros]


def test_todos_os_invalidos_de_stage_estao_cobertos():
    assert len(list((EXEMPLOS / "invalid").glob("stage.invalid_*.json"))) == 4


@pytest.mark.parametrize("momento", sorted(FALAS))
def test_schema_recusa_balao_de_sete_palavras_em_qualquer_momento(momento):
    s = copy.deepcopy(STAGE)
    s["rivais"][TONHO]["falas"][momento]["linhas"][0]["texto"] = "um dois três quatro cinco seis sete"
    assert list(Draft202012Validator(SCHEMA).iter_errors(s))


# ------------------------------------------------------------------ falas
def test_momentos_sao_os_oito_dos_contratos():
    assert set(RIVAL["falas"]) == set(FALAS)
    assert sum(len(t) for _, t in FALAS.values()) == 14 == len(AUDIOS)


@pytest.mark.parametrize("momento", sorted(FALAS))
def test_textos_e_frequencia_da_especificacao(momento):
    chance, textos = FALAS[momento]
    fala = RIVAL["falas"][momento]
    assert fala["chance"] == pytest.approx(chance)
    assert [ln["texto"] for ln in fala["linhas"]] == textos


def test_so_lider_em_perigo_e_uma_vez_por_duelo():
    assert [m for m, f in RIVAL["falas"].items() if f.get("uma_vez")] == ["lider_em_perigo"]
    assert RIVAL["max_vozes_por_turno"] == 1
    assert RIVAL["carta_forte_custo"] == 3


def test_limiares_dos_contratos():
    assert STAGE["golpes"] == {"leve_ate": 2, "medio_ate": 4}
    assert STAGE["desesperado_ate_pct"] == 30
    assert STAGE["sequencia"] == {"2": "DUPLO!", "3": "TRIPLO!"}
    assert STAGE["musica"]["percussao_a_partir_do_turno"] == 3
    assert STAGE["musica"]["tensao_lider_ate_pct"] == 30


@pytest.mark.parametrize("momento,n,linha", AUDIOS, ids=[f"{m}_{n}" for m, n, _ in AUDIOS])
def test_cada_fala_tem_balao_curto_e_arquivo_ogg_mono(momento, n, linha):
    assert len(linha["texto"].split()) <= 6
    assert linha["audio"] == f"voz/tonho/{momento}_{n}.ogg"
    arq = ASSETS / "audio" / linha["audio"]
    assert arq.is_file()
    canais, _, amostras = ogg_info(arq)
    assert canais == 1 and amostras > 0


# ------------------------------------------------------------------ arte e musica
def ogg_info(path: Path) -> tuple[int, int, int]:
    """(canais, taxa, amostras) de um OGG Vorbis, lido do cabecalho e da ultima pagina."""
    raw = path.read_bytes()
    assert raw[:4] == b"OggS"
    i = raw.index(b"\x01vorbis") + 7
    _, canais, taxa = struct.unpack("<IBI", raw[i:i + 9])
    ultima = raw.rindex(b"OggS")
    return canais, taxa, struct.unpack("<q", raw[ultima + 6:ultima + 14])[0]


def test_camadas_de_musica_existem_com_a_mesma_duracao():
    duracoes = []
    for rel in STAGE["musica"]["camadas"].values():
        _, taxa, amostras = ogg_info(ASSETS / "audio" / rel)
        duracoes.append(amostras / taxa)
    assert len(duracoes) == 3
    assert max(duracoes) - min(duracoes) < 0.005, duracoes


def test_camadas_registradas_no_audio_json_em_laco():
    musicas = DOCS["audio"]["music"]
    for nome in ("base", "percussao", "tensao"):
        assert musicas[f"duelo_camada_{nome}"]["loop"] is True


def png_info(path: Path) -> tuple[int, int]:
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", raw[16:24])


@pytest.mark.parametrize("expressao", ["normal", "provocando", "atingido", "desesperado"])
def test_busto_do_tonho_200x260_com_fundo_transparente(expressao):
    import pygame
    arq = ASSETS / "rivals" / TONHO / f"{expressao}.png"
    assert png_info(arq) == (200, 260)
    img = pygame.image.load(str(arq))
    assert img.get_at((0, 0)).a == 0 and img.get_at((199, 0)).a == 0


def test_as_quatro_expressoes_sao_desenhos_diferentes():
    pasta = ASSETS / "rivals" / TONHO
    conteudos = {(pasta / f"{e}.png").read_bytes() for e in ("normal", "provocando", "atingido", "desesperado")}
    assert len(conteudos) == 4


def test_fundo_do_beco_960x540():
    assert png_info(ASSETS / "stage" / "beco" / "fundo.png") == (960, 540)


def sheet(rel: str) -> dict:
    return json.loads((ASSETS / rel).read_text("utf-8"))


def test_estados_tem_caixa_e_zzz():
    assert {"caixa", "zzz"} <= set(sheet("stage/estados.json")["sprites"])


def test_plateia_tem_pose_parado_e_reagindo_para_cada_gato():
    nomes = set(sheet("stage/beco/plateia.json")["sprites"])
    parados = {n.removesuffix("_parado") for n in nomes if n.endswith("_parado")}
    reagindo = {n.removesuffix("_reagindo") for n in nomes if n.endswith("_reagindo")}
    assert parados and parados == reagindo


def test_golpes_tem_efeito_para_cada_raca_e_os_genericos():
    meta = sheet("stage/golpes.json")
    racas = {b["id"] for b in DOCS["breeds"]["breeds"]}
    for chave in racas | {"garra", "poeira", "explosao"}:
        anim = meta["anims"].get(chave)
        assert anim and anim["frames"], chave
        assert set(anim["frames"]) <= set(meta["sprites"]), chave
