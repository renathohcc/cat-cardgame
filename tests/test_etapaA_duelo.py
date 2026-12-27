"""Etapa A no duelo de verdade (Controller): expressoes, falas disparadas pelos eventos, niveis
de golpe, DUPLO/TRIPLO, um numero por vez, registro, musica em camadas e ritmo do rival."""
from __future__ import annotations

import asyncio
import statistics
from random import Random

import pygame
import pytest

from duel_helpers import fc, load, mk
from etapaA_helpers import DT, TONHO, Fixo, Mixer, assentar, atacar, cena, passar
from ui import audio, layout as L, stage
from ui.audio import AudioManager
from ui.controller import Controller

CFG = stage.rival_cfg(TONHO)


@pytest.fixture(scope="module")
def content():
    return load()


@pytest.fixture(autouse=True)
def som(monkeypatch):
    be = Mixer()
    monkeypatch.setattr(audio, "_current", AudioManager(be, audio.load_catalog(), rng=Random(0)))
    monkeypatch.delenv("CHAOSCATS_AUDIO", raising=False)
    return be


def momentos(som: Mixer) -> list[str]:
    """Momentos falados, na ordem (pelo nome do arquivo que foi ao canal de voz)."""
    return [arq.rsplit("_", 1)[0] for arq, _ in som.voices]


def calado(c: Controller) -> Controller:
    """Espera o balao da entrada sair."""
    passar(c, c.timing.balao.duracao + 0.2)
    assert c.balloon is None
    return c


def vida_max(content) -> int:
    return cena(content).duel.sides["enemy"].leader_hp_max


# ------------------------------------------------------------------ entrada
def test_entrada_fala_quando_o_duelo_abre_e_mostra_o_balao(content, som):
    c = cena(content, abrir=False)
    assert c.balloon is None and som.voices == []
    c.dismiss_dice()
    assert momentos(som) == ["entrada"]
    assert c.balloon.text in {ln["texto"] for ln in CFG["falas"]["entrada"]["linhas"]}


def test_rival_sem_palco_nao_fala(content, som):
    c = cena(content, enemy_id="berenice-da-matilha", player_field={0: fc(5, 5)})
    atacar(c)
    assentar(c)
    assert som.voices == [] and c.balloon is None


# ------------------------------------------------------------------ golpe no Lider
@pytest.mark.parametrize("dano,fala", [(2, False), (4, False), (5, True), (6, True)])
def test_golpe_no_lider_so_fala_com_dano_forte(content, som, dano, fala):
    c = calado(cena(content, player_field={0: fc(dano, 5)}))
    atacar(c)
    assentar(c)
    assert ("golpe_no_lider" in momentos(som)) is fala


@pytest.mark.parametrize("dano,reage", [(2, False), (3, False), (4, False), (5, True)])
def test_plateia_so_reage_a_golpe_forte(content, dano, reage):
    c = calado(cena(content, player_field={0: fc(dano, 5)}))
    atacar(c)
    viu = []
    assentar(c, cada=lambda k: viu.append(k.crowd_t > 0))
    assert any(viu) is reage


def test_dois_golpes_fortes_no_mesmo_turno_so_uma_voz(content, som):
    c = calado(cena(content, player_field={0: fc(5, 5), 1: fc(5, 5)}, enemy_leader_hp=40))
    atacar(c, 0)
    assentar(c)
    passar(c, 3.0)
    atacar(c, 1)
    assentar(c)
    assert momentos(som).count("golpe_no_lider") == 1


# ------------------------------------------------------------------ Lider em perigo e expressoes
@pytest.mark.parametrize("sobra,esperada", [(0, "desesperado"), (1, "normal")])
def test_expressao_desesperado_exatamente_em_30_por_cento(content, sobra, esperada):
    limite = vida_max(content) * 30 // 100
    c = cena(content, abrir=False, enemy_leader_hp=limite + sobra)
    assert c.expression() == esperada


def test_expressao_normal_com_vida_cheia_e_sem_fala(content):
    assert cena(content, abrir=False).expression() == "normal"


def test_expressao_atingido_ao_levar_golpe_e_depois_volta_ao_normal(content):
    c = calado(cena(content, player_field={0: fc(2, 5)}))
    atacar(c)
    vistas = []
    assentar(c, cada=lambda k: vistas.append(k.expression()))
    assert "atingido" in vistas
    passar(c, 4.0)
    assert c.expression() == "normal"


def test_lider_em_perigo_fala_uma_vez_e_o_rosto_fica_desesperado(content, som):
    hp = vida_max(content)
    c = calado(cena(content, player_field={0: fc(2, 5), 1: fc(2, 5)}, enemy_leader_hp=hp * 30 // 100 + 2))
    atacar(c, 0)
    assentar(c)
    assert momentos(som).count("lider_em_perigo") == 1
    passar(c, 4.0)
    assert c.expression() == "desesperado"
    atacar(c, 1)
    assentar(c)
    assert momentos(som).count("lider_em_perigo") == 1


# ------------------------------------------------------------------ carta forte e perde gato
@pytest.mark.parametrize("custo,fala", [(2, False), (3, True), (4, True)])
def test_carta_forte_e_custo_3_ou_mais(content, som, custo, fala):
    c = cena(content, turn_side="enemy", enemy_hand=[mk(1, 1, cost=custo)], enemy_energy=custo)
    c.voices.rng = Fixo(0.0)
    assentar(c)
    assert any(fc_ is not None for fc_ in c.duel.sides["enemy"].field), "o rival nao jogou a carta"
    assert ("carta_forte" in momentos(som)) is fala


@pytest.mark.parametrize("sorteio,fala", [(0.0, True), (0.9, False)])
def test_perder_um_gato_fala_conforme_o_sorteio(content, som, sorteio, fala):
    c = calado(cena(content, player_field={0: fc(5, 5)}, enemy_field={0: fc(1, 1)}))
    c.voices.rng = Fixo(sorteio)
    atacar(c, 0, ("slot", "enemy", 0))
    assentar(c)
    assert ("perde_gato" in momentos(som)) is fala


# ------------------------------------------------------------------ golpe final, vitoria e derrota
def test_vitoria_do_rival_fala_golpe_final_e_depois_vitoria(content, som):
    c = cena(content, turn_side="enemy", enemy_field={0: fc(5, 5)}, player_leader_hp=3)
    assentar(c)
    assert c.over and c.duel.winner == "enemy"
    passar(c, 8.0)
    assert [m for m in momentos(som) if m != "entrada"] == ["golpe_final", "vitoria"]


def test_derrota_do_rival_fala_derrota(content, som):
    c = calado(cena(content, player_field={0: fc(5, 5)}, enemy_leader_hp=3))
    atacar(c)
    assentar(c)
    passar(c, 8.0)
    assert c.duel.winner == "player"
    assert momentos(som)[-1] == "derrota"
    assert momentos(som).count("derrota") == 1
    assert "golpe_final" not in momentos(som) and "vitoria" not in momentos(som)


def test_golpe_final_liga_camera_lenta_e_corta_a_musica(content, som):
    c = calado(cena(content, player_field={0: fc(1, 5)}, enemy_leader_hp=1))
    audio.scene_music("duelo", c)
    assert som.layer_starts == 1
    atacar(c)
    viu_lento = []

    def quadro(k):
        viu_lento.append(k.slow_t > 0)
        audio.scene_music("duelo", k)

    assentar(c, cada=quadro)
    assert c.music_cut and any(viu_lento)
    assert som.layer_stops >= 1 and som.layers == []


def test_golpe_comum_nao_tem_camera_lenta_nem_corta_musica(content):
    c = calado(cena(content, player_field={0: fc(8, 5)}, enemy_leader_hp=40))
    atacar(c)
    viu = []
    assentar(c, cada=lambda k: viu.append(k.slow_t > 0))
    assert not any(viu) and not c.music_cut


# ------------------------------------------------------------------ musica em camadas
def quadros_de_musica(c, seg: float = 2.0, contexto: str = "duelo") -> None:
    for _ in range(int(seg / DT)):
        audio.scene_music(contexto, c)
        audio.update(DT)


def test_camadas_tocam_juntas_e_percussao_entra_no_turno_3(content, som):
    monte = [mk(1, 1, cost=9) for _ in range(5)]    # sem impasse ao passar o turno
    c = calado(cena(content, player_deck=list(monte), enemy_deck=list(monte)))   # 2 turnos jogados
    quadros_de_musica(c)
    base, perc, tensao = som.layer_volumes
    assert [n.split("_")[-1] for n in som.layers] == ["base.ogg", "percussao.ogg", "tensao.ogg"]
    assert base > 0 and perc == 0 and tensao == 0
    c.click(("pass",))
    if c.confirming:
        c.click(("pass_yes",))
    assentar(c)
    assert c.shown.me.turns_taken >= 3
    calado(c)
    quadros_de_musica(c)
    base, perc, tensao = som.layer_volumes
    assert perc == pytest.approx(base) and tensao == 0
    assert som.layer_starts == 1, "as camadas nao podem reiniciar (perdem a sincronia)"


def test_camada_de_tensao_com_lider_em_perigo(content, som):
    c = calado(cena(content, enemy_leader_hp=1))
    quadros_de_musica(c)
    assert som.layer_volumes[2] > 0


def test_musica_abaixa_enquanto_o_rival_fala_e_volta(content, som):
    c = cena(content)
    assert c.balloon is not None
    quadros_de_musica(c, 0.1)
    abaixada = som.layer_volumes[0]
    calado(c)
    quadros_de_musica(c, 0.1)
    assert abaixada == pytest.approx(som.layer_volumes[0] * CFG_DUCK, abs=0.001)


CFG_DUCK = stage.current()["musica"]["duck_na_voz"]


def test_fora_do_duelo_as_camadas_param(content, som):
    c = calado(cena(content))
    quadros_de_musica(c, 0.2)
    audio.scene_music("hub", None)
    assert som.layer_stops >= 1 and som.layers == []


# ------------------------------------------------------------------ sequencia e numeros
def limpar_campo(content, n: int):
    meus = {i: fc(5, 9) for i in range(n)}
    dele = {i: fc(1, 1) for i in range(n)}
    c = calado(cena(content, player_field=meus, enemy_field=dele, enemy_leader_hp=40))
    vistos = []
    for i in range(n):
        atacar(c, i, ("slot", "enemy", i))
        assentar(c, cada=lambda k: vistos.append(k.seq[0]) if k.seq else None)
    return list(dict.fromkeys(vistos))


@pytest.mark.parametrize("n,textos", [(1, []), (2, ["DUPLO!"]), (3, ["DUPLO!", "TRIPLO!"])])
def test_derrotas_seguidas_no_mesmo_turno_mostram_duplo_e_triplo(content, n, textos):
    assert limpar_campo(content, n) == textos


def test_um_numero_de_dano_por_vez(content):
    c = calado(cena(content, player_field={0: fc(3, 9)}, enemy_field={0: fc(2, 9)}))
    atacar(c, 0, ("slot", "enemy", 0))
    visiveis, total = [], set()

    def quadro(k):
        agora = [f for f in k.fx if f.kind == "float" and 0 <= f.age < f.life]
        total.update(id(f) for f in agora)
        visiveis.append(len(agora))

    assentar(c, cada=quadro)
    passar(c, 0.1)
    assert max(visiveis) == 1
    assert len(total) == 2, "os dois numeros tem de aparecer"


# ------------------------------------------------------------------ registro
def test_registro_comeca_fechado_e_o_botao_abre(content):
    c = calado(cena(content))
    assert c.log_open is False
    assert L.hit_test(L.log_rect().center, len(c.shown.me.hand)) == ("log",)
    c.click(("log",))
    assert c.log_open


def test_registro_aberto_clique_so_fecha_sem_jogar(content):
    c = calado(cena(content, player_field={0: fc(3, 5)}))
    c.click(("slot", "player", 0))
    c.toggle_log()
    assert c.log_open and c.sel is None, "abrir o registro cancela a selecao"
    assert not c.draggable(("slot", "player", 0))
    antes = c.duel.sides["enemy"].leader_hp
    c.click(("leader", "enemy"))
    assert not c.log_open
    assert c.duel.sides["enemy"].leader_hp == antes and c.idle


def test_esc_fecha_o_registro(content):
    c = calado(cena(content))
    c.toggle_log()
    assert c.escape() is True and not c.log_open
    assert c.escape() is False


@pytest.mark.parametrize("fechar", [False, True])
def test_tecla_L_no_loop_do_duelo_abre_e_fecha_o_registro(monkeypatch, fechar):
    from ui.app import run
    estados: list[bool] = []
    frames = [0]
    real_flip = pygame.display.flip
    real_update = Controller.update

    def update(self, dt):
        if frames[0] == 2 and self.phase == "dice":
            self.dismiss_dice()
        estados.append(self.log_open)
        real_update(self, dt)

    def tecla() -> None:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_l, mod=0, unicode="l", scancode=0))

    def flip() -> None:
        real_flip()
        frames[0] += 1
        if frames[0] == 5 or (fechar and frames[0] == 9):
            tecla()
        if frames[0] >= 14:
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    monkeypatch.setattr(Controller, "update", update)
    monkeypatch.setattr(pygame.display, "flip", flip)
    asyncio.run(run(1, None))
    assert True in estados
    assert estados[-1] is (not fechar)


# ------------------------------------------------------------------ ritmo do turno do rival
def turnos_do_rival(content, seed: int) -> list[float]:
    """Joga um duelo inteiro contra o Tonho (o jogador so passa) e mede cada turno dele."""
    c = Controller(content, seed, enemy_id=TONHO)
    c.skip()
    c.skip()
    duracoes, atual, t = [], 0.0, 0.0
    while not c.over and t < 600:
        c.update(DT)
        t += DT
        if c.shown.turn_side == "enemy" and not c.over:
            atual += DT
        elif atual:
            duracoes.append(atual)
            atual = 0.0
        if c.can_act():
            c.click(("pass",))
            if c.confirming:
                c.click(("pass_yes",))
    return duracoes


def test_turno_do_rival_fica_perto_de_3_segundos(content):
    duracoes = [d for seed in range(1, 9) for d in turnos_do_rival(content, seed)]
    assert len(duracoes) > 20
    print(f"\nturno do Tonho: n={len(duracoes)} media={statistics.mean(duracoes):.2f}s "
          f"mediana={statistics.median(duracoes):.2f}s max={max(duracoes):.2f}s")
    assert statistics.median(duracoes) <= 3.3     # alvo 3 s, folga de 10%
