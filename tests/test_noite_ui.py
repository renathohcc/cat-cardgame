"""Primeira Noite na interface, sem janela: fluxo de ponta a ponta com cliques e arrastos, trava da
licao no duelo 1, pausa/menu/CONTINUAR, "Pular", trilha com introducao opcional, audio ausente e o
save real intocado.

Fonte: docs/propostas/2026-12-27-especificacao-etapa-b.md (secao 2) e reports/B4-ui.md."""
from __future__ import annotations

from pathlib import Path
from random import Random

import pytest

from ui_eco_helpers import (add_cats, draw_texts, game_content, has_text, new_hub,  # SDL antes do pygame
                            to_result)
import pygame

from core import has_pending_adoption, new_game, read_save, write_save
from ui import audio, layout as L, layout_night as LN, stage
from ui.hub_controller import DEFAULT_SAVE
from ui.options import Options
from ui.pause import Overlay
from ui.scenes_noite import play_turn

DT = 1 / 30
PIMENTA = "irmaos-pimenta"


def foto(caminho: Path):
    return {p.name: (p.stat().st_size, p.stat().st_mtime_ns) for p in caminho.glob("*")} \
        if caminho.exists() else {}


@pytest.fixture(autouse=True)
def save_real_intocado():
    antes = foto(DEFAULT_SAVE.parent)
    yield
    assert foto(DEFAULT_SAVE.parent) == antes, "um teste mexeu na pasta saves/ de verdade"


# ------------------------------------------------------------------ dirigir como o jogador
def centro(h, elem) -> tuple[int, int]:
    kind = elem[0]
    if kind == "hand":
        return L.hand_hit_rect(elem[1], len(h.night.duel.shown.me.hand)).center
    if kind == "slot":
        return L.slot_rect(elem[1], elem[2]).center
    if kind == "leader":
        return L.leader_rect(elem[1]).center
    assert kind == "pass", elem
    return L.pass_rect().center


def clicar(h, pos) -> None:
    h.click(h.hit(pos), pos)


def clicar_elem(h, elem) -> None:
    clicar(h, centro(h, elem))


def arrastar(h, origem, destino) -> None:
    assert h.night.drag_start(origem), ("nao deixa arrastar", origem)
    pos = centro(h, destino)
    h.night.drop(h.hit(pos), pos)


def quadros(h, segundos: float) -> None:
    for _ in range(int(segundos / DT) + 1):
        h.update(DT)


def esperar_a_vez(h) -> None:
    """Roda quadros ate o jogador poder agir ou o painel de fim aparecer."""
    for _ in range(2000):
        if h.night.final_button_visible() or h.night.duel.can_act():
            return
        h.update(DT)
    raise AssertionError("o duelo travou")


def fazer_a_licao(h) -> bool:
    jogada = h.night.duel.hint_move()
    if jogada is None:
        return False
    origem, destino = jogada
    if destino is not None:
        arrastar(h, origem, destino)
    else:
        clicar_elem(h, origem)
        if origem[0] == "hand":
            clicar_elem(h, origem)
    return True


def vencer_duelo(h, rng: Random, licoes_feitas: list | None = None) -> None:
    """Joga o duelo na tela: a licao pelo gesto da mao; sem licao, passa (duelo 1) ou joga como o
    jogador simples. Termina clicando no botao do painel de fim."""
    indice = h.night.duel.nd.index
    for _ in range(400):
        esperar_a_vez(h)
        c = h.night.duel
        if h.night.final_button_visible():
            break
        antes = c.lesson["id"] if c.lesson else None
        if c.shown_lesson() and fazer_a_licao(h):
            if licoes_feitas is not None:
                licoes_feitas.append(antes)
        elif indice == 0:
            clicar(h, L.pass_rect().center)
        else:
            play_turn(h.night, rng)
    assert h.night.duel.duel.winner == "player"
    clicar(h, LN.end_button().center)


def nomear(h, nome: str | None = None) -> None:
    quadros(h, 5.0)                                       # provocacao e pulo do gato
    clicar(h, LN.cat_rect().center)
    assert h.night.scene == "name"
    if nome:
        h.text_input(nome)
    clicar(h, LN.name_buttons()["night_name_ok"].center)


def novo_na_noite(tmp_path, seed: int = 7):
    h = new_hub(tmp_path / "save.json", seed)
    h.click(("menu", "new_game"))
    assert h.mode == "noite"
    return h


def salvo(tmp_path):
    return read_save(tmp_path / "save.json", game_content())


def ate_o_duelo_1(tmp_path, seed: int = 7):
    h = novo_na_noite(tmp_path, seed)
    nomear(h, "Bisteca")
    esperar_a_vez(h)
    return h


# ------------------------------------------------------------------ ponta a ponta
@pytest.mark.parametrize("truque,seed", [(0, 7), (1, 11)], ids=["arranhao", "lambida"])
def test_a_noite_inteira_do_novo_jogo_ate_o_quintal(tmp_path, truque, seed):
    h = novo_na_noite(tmp_path, seed)
    rng = Random(seed)
    assert h.night.scene == "alley" and salvo(tmp_path).first_night.step == "nome"
    assert draw_texts(h)
    nomear(h, "Bisteca")
    assert salvo(tmp_path).first_night.name == "Bisteca"

    feitas: list = []
    vencer_duelo(h, rng, feitas)
    ids = [x["id"] for x in game_content().night["duelos"][0]["licoes"]]
    assert [x for i, x in enumerate(feitas) if x not in feitas[:i]] == ids    # todas, em ordem
    assert h.night.scene == "trick" and salvo(tmp_path).first_night.step == "truque"
    assert draw_texts(h)

    clicar(h, LN.trick_card(truque).center)
    escolhido = game_content().night["truques_oferecidos"][truque]
    assert salvo(tmp_path).first_night.trick == escolhido
    assert h.night.duel.nd.index == 1
    vencer_duelo(h, rng)
    assert h.night.duel.nd.index == 2 and h.night.duel.enemy_id == PIMENTA
    vencer_duelo(h, rng)

    assert h.night.scene == "party" and salvo(tmp_path).first_night.step == "festa"
    assert draw_texts(h)
    assert h.night.drag_start(("night_cup",))
    h.night.drop(h.hit(LN.LAWN.center), LN.LAWN.center)
    quadros(h, 2.0)
    assert h.mode in ("adocao", "resultado")
    s = salvo(tmp_path)
    assert s.progress["estreia_vencida"] and has_pending_adoption(s)
    assert any(g.name == "Bisteca" and g.id in s.deck for g in s.cats)
    assert "vencer-estreia" in s.progress["milestones"]


def test_a_taca_tambem_vai_para_o_gramado_com_dois_cliques(tmp_path):
    h = novo_na_noite(tmp_path)
    nomear(h)
    rng = Random(1)
    vencer_duelo(h, rng)
    clicar(h, LN.trick_card(0).center)
    vencer_duelo(h, rng)
    vencer_duelo(h, rng)
    clicar(h, LN.cup_rect(h.night.cup).center)
    clicar(h, LN.LAWN.center)
    quadros(h, 2.0)
    assert h.mode in ("adocao", "resultado")


def test_nome_vazio_nao_confirma(tmp_path):
    h = novo_na_noite(tmp_path)
    quadros(h, 5.0)
    clicar(h, LN.cat_rect().center)
    for _ in range(40):
        h.backspace()
    h.key_enter()
    assert h.night.scene == "name" and salvo(tmp_path).first_night.step == "nome"


# ------------------------------------------------------------------ licao trava o duelo 1
def estado(h):
    d = h.night.duel.duel
    me, rival = d.sides["player"], d.sides["enemy"]
    return (d.turn_side, len(me.hand), me.energy, rival.leader_hp,
            [f and f.hp for f in me.field], [f and f.hp for f in rival.field])


def test_no_duelo_1_so_a_acao_da_licao_funciona(tmp_path):
    h = ate_o_duelo_1(tmp_path)
    c = h.night.duel
    assert c.lesson["id"] == "energia" and c.gated
    antes = estado(h)
    mao = c.shown.me.hand
    certa = next(i for i, card in enumerate(mao) if card.ref == "gato")

    clicar(h, L.pass_rect().center)                       # passar
    h.night.duel.request_end_turn()                       # tecla E
    h.night.duel.toggle_log()                             # tecla L
    assert not c.log_open
    for i in range(len(mao)):
        if i != certa:
            assert not h.night.drag_start(("hand", i)), mao[i].ref
    for slot in (0, 1, 3, 4):                             # gato certo, casa errada
        clicar_elem(h, ("hand", certa))
        clicar_elem(h, ("slot", "player", slot))
        h.night.cancel()
    assert h.night.drag_start(("hand", certa))
    fora = L.slot_rect("player", 0).center
    h.night.drop(h.hit(fora), fora)
    quadros(h, 1.0)
    assert estado(h) == antes and c.lesson["id"] == "energia"

    arrastar(h, ("hand", certa), ("slot", "player", 2))
    assert h.night.duel.duel.sides["player"].field[2] is not None
    assert c.lesson["id"] == "passar"


def test_no_duelo_2_a_licao_so_sugere(tmp_path):
    h = ate_o_duelo_1(tmp_path)
    vencer_duelo(h, Random(1))
    clicar(h, LN.trick_card(0).center)
    esperar_a_vez(h)
    c = h.night.duel
    assert c.nd.index == 1 and c.shown_lesson() and not c.gated
    clicar(h, L.pass_rect().center)                       # passar fora da licao funciona
    if c.confirming:
        clicar(h, L.pass_yes_rect().center)
    assert c.duel.turn_side == "enemy"


# ------------------------------------------------------------------ revanche
def test_derrota_na_final_oferece_revanche_na_hora_com_mais_vida(tmp_path):
    h = ate_o_duelo_1(tmp_path)
    rng = Random(1)
    vencer_duelo(h, rng)
    clicar(h, LN.trick_card(0).center)
    vencer_duelo(h, rng)
    base = h.night.duel.duel.sides["player"].leader_hp
    for derrotas in (1, 2):
        for _ in range(300):                              # so passa: os Pimenta vencem
            esperar_a_vez(h)
            if h.night.final_button_visible():
                break
            h.night.duel.end_turn()
        assert h.night.duel.duel.winner == "enemy"
        assert h.night.revenge_bonus() == 5 and draw_texts(h)
        clicar(h, LN.end_button().center)
        assert h.mode == "noite" and h.night.scene == "duel" and h.night.duel.nd.index == 2
        assert h.night.duel.duel.sides["player"].leader_hp == base + 5 * derrotas
    assert salvo(tmp_path).first_night.defeats == {"final": 2}


# ------------------------------------------------------------------ pausa, menu, continuar, pular
def test_sair_para_o_menu_e_continuar_volta_ao_mesmo_duelo(tmp_path):
    h = ate_o_duelo_1(tmp_path)
    vencer_duelo(h, Random(1))
    clicar(h, LN.trick_card(1).center)
    assert not h.escape(), "ESC no duelo sem selecao abre a pausa"
    h.go_menu()
    assert h.mode == "menu"
    h.click(("menu", "continue"))
    assert h.mode == "noite" and h.night.duel.nd.index == 1 and h.night.cat_name == "Bisteca"


def test_fechar_e_reabrir_o_jogo_volta_a_noite(tmp_path):
    h = ate_o_duelo_1(tmp_path)
    h.shutdown()
    outro = new_hub(tmp_path / "save.json", 99)
    assert outro.mode == "menu"
    outro.click(("menu", "continue"))
    assert outro.mode == "noite" and outro.night.duel.nd.index == 0


@pytest.mark.parametrize("onde", ["beco", "duelo"])
def test_pular_entrega_os_premios_e_sai_da_noite(tmp_path, onde):
    h = novo_na_noite(tmp_path) if onde == "beco" else ate_o_duelo_1(tmp_path)
    h.skip_night()
    assert h.mode in ("adocao", "resultado") and h.night is None
    s = salvo(tmp_path)
    assert s.progress["estreia_vencida"] and has_pending_adoption(s)
    h.click(("menu", "continue"))                         # nao reabre a noite
    assert h.mode != "noite"


def test_depois_da_noite_continuar_abre_o_quintal(tmp_path):
    h = novo_na_noite(tmp_path)
    h.skip_night()
    outro = new_hub(tmp_path / "save.json")
    outro.click(("menu", "continue"))
    assert outro.mode in ("cercado", "adocao")


def test_save_que_ja_venceu_a_estreia_continua_no_quintal(tmp_path):
    s = new_game(game_content(), Random(1))
    s.progress["estreia_vencida"] = True
    write_save(s, tmp_path / "save.json")
    h = new_hub(tmp_path / "save.json")
    h.click(("menu", "continue"))
    assert h.mode == "cercado" and h.night is None


def test_falha_no_backup_do_novo_jogo_aparece_para_o_jogador(tmp_path):
    p = tmp_path / "save.json"
    write_save(new_game(game_content(), Random(1)), p)
    (tmp_path / "save.json.bak").mkdir()                  # backup impossivel
    h = new_hub(p)
    h.click(("menu", "new_game"))
    h.click(("confirm_yes",))
    assert h.mode == "noite"
    assert has_text(draw_texts(h), "backup")


# ------------------------------------------------------------------ atalho --primeira-noite e o loop real
def test_primeira_noite_na_linha_de_comando_usa_save_temporario(monkeypatch):
    import ui.app_hub as app_hub
    from ui.__main__ import main
    visto = {}

    async def falso(seed, save_path, scene, hora, first_night=False):
        visto.update(save=Path(save_path), first_night=first_night)

    monkeypatch.setattr(app_hub, "run", falso)
    assert main(["--primeira-noite", "--seed", "1"]) == 0
    assert visto["first_night"]
    assert DEFAULT_SAVE.parent.resolve() not in visto["save"].resolve().parents


def test_o_loop_do_jogo_abre_a_noite_e_o_pular_da_pausa_funciona(tmp_path, monkeypatch):
    import asyncio

    from ui.app_hub import run
    from ui.shell import Shell
    pedidos = ["skip"]
    monkeypatch.setattr(Shell, "take_action", lambda self: pedidos.pop() if pedidos else None)
    real_flip = pygame.display.flip

    def flip() -> None:
        real_flip()
        pygame.event.post(pygame.event.Event(pygame.QUIT))

    monkeypatch.setattr(pygame.display, "flip", flip)
    antigo = audio._current
    try:
        asyncio.run(run(1, tmp_path / "save.json", first_night=True))
    finally:
        audio.install(antigo)
    s = salvo(tmp_path)
    assert s.progress["estreia_vencida"] and not pedidos


# ------------------------------------------------------------------ trilha do rival e audio ausente
class Canais:
    """Backend falso com camadas; `faltando` sao arquivos que nao carregam."""

    available = True

    def __init__(self, faltando: tuple[str, ...] = ()) -> None:
        self.faltando = faltando
        self.inicios: list[tuple[list, object]] = []
        self.faixas: list[str] = []

    def load_sound(self, path: Path):
        return None if path.name.startswith(self.faltando or ("\0",)) else path.name

    def play_sound(self, *a) -> None: pass
    def play_voice(self, *a) -> None: pass

    def music_start(self, path, loop, volume, fade_ms) -> bool:
        self.faixas.append(path.name)
        return True

    def music_stop(self) -> None: pass
    def music_set_volume(self, v) -> None: pass

    def layers_start(self, sounds, volumes, intro=None) -> bool:
        self.inicios.append((list(sounds), intro))
        return True

    def layers_keep(self, sounds) -> bool: return True
    def layers_set_volume(self, v) -> None: pass
    def layers_stop(self) -> None: pass


def instalar(monkeypatch, **kw) -> tuple[Canais, "audio.AudioManager"]:
    canais = Canais(**kw)
    mgr = audio.AudioManager(canais, audio.load_catalog(), rng=Random(0))
    monkeypatch.setattr(audio, "_current", mgr)
    return canais, mgr


def pimenta_com(monkeypatch, tmp_path, *arquivos: str) -> None:
    (tmp_path / "music").mkdir()
    for nome in arquivos:
        (tmp_path / "music" / f"{nome}.ogg").write_bytes(b"x")
    monkeypatch.setattr(stage, "AUDIO_DIR", tmp_path)


CAMADAS = ("pimenta_camada_base", "pimenta_camada_percussao", "pimenta_camada_tensao")


def camadas_do(rival):
    return stage.music_layers(1, [(20, 20), (10, 10)], rival)


def test_os_arquivos_da_trilha_dos_pimenta_existem_e_a_intro_e_so_deles():
    assert all(Path(f).stem in CAMADAS for f in stage.rival_layers(PIMENTA).values())
    assert stage.rival_intro(PIMENTA).endswith("pimenta_intro.ogg")
    assert stage.rival_intro("tonho-sem-sorte") == ""


def test_a_intro_toca_uma_vez_por_duelo_inclusive_na_revanche(monkeypatch):
    canais, mgr = instalar(monkeypatch)
    primeiro, revanche = object(), object()
    for token in (primeiro, primeiro, primeiro, revanche):
        assert mgr.play_layers("duelo", camadas_do(PIMENTA), stage.rival_intro(PIMENTA), token)
    assert [intro for _, intro in canais.inicios] == ["pimenta_intro.ogg"] * 2


def test_sem_o_arquivo_da_intro_as_camadas_tocam_direto(monkeypatch, tmp_path):
    pimenta_com(monkeypatch, tmp_path, *CAMADAS)
    canais, mgr = instalar(monkeypatch)
    assert stage.rival_intro(PIMENTA) == ""
    assert mgr.play_layers("duelo", camadas_do(PIMENTA), stage.rival_intro(PIMENTA), object())
    assert canais.inicios[0][1] is None and "pimenta" in canais.inicios[0][0][0]


def test_intro_que_nao_carrega_nao_impede_a_musica(monkeypatch):
    canais, mgr = instalar(monkeypatch, faltando=("pimenta_intro",))
    assert mgr.play_layers("duelo", camadas_do(PIMENTA), stage.rival_intro(PIMENTA), object())
    assert canais.inicios[0][1] is None


def test_sem_as_camadas_do_rival_vale_a_musica_global(monkeypatch, tmp_path):
    pimenta_com(monkeypatch, tmp_path, "pimenta_intro")
    assert stage.rival_layers(PIMENTA) is None and stage.rival_intro(PIMENTA) == ""
    assert [Path(f).stem for f, _ in camadas_do(PIMENTA)][0] == "duelo_camada_base"


def test_nada_carrega_e_a_noite_segue_sem_quebrar(tmp_path, monkeypatch):
    canais, mgr = instalar(monkeypatch, faltando=("",))
    h = ate_o_duelo_1(tmp_path)
    audio.scene_music(h.audio_context(), h.night.duel)
    audio.update(DT)
    vencer_duelo(h, Random(1))
    clicar(h, LN.trick_card(0).center)
    vencer_duelo(h, Random(1))
    audio.scene_music(h.audio_context(), h.night.duel)
    audio.update(DT)
    assert h.night.duel.nd.index == 2 and canais.inicios == []


def test_o_mixer_real_aceita_intro_e_repoe_a_fila(monkeypatch):
    monkeypatch.delenv("CHAOSCATS_AUDIO", raising=False)
    backend = audio.PygameBackend()
    if not backend.available:
        pytest.skip("sem dispositivo de audio")
    camada = pygame.mixer.Sound(buffer=bytes(4096 * 8))
    intro = pygame.mixer.Sound(buffer=bytes(4096 * 8))
    try:
        assert backend.layers_start([camada] * 3, [0.5] * 3, intro=intro)
        backend.layers_keep([camada] * 3)
    finally:
        backend.layers_stop()


# ------------------------------------------------------------------ PULAR com confirmacao
def pausa_da_noite():
    pygame.init()
    camada = Overlay(Options())
    camada.open_pause(menu=True, skip=True)
    camada.click(("pause", "skip"))
    return camada


def test_pular_na_pausa_pede_confirmacao_antes_de_agir():
    camada = pausa_da_noite()
    assert camada.view == "ask" and camada.open and camada.take_action() is None


@pytest.mark.parametrize("como", ["enter", "esc", "botao_nao"])
def test_recusar_o_pular_volta_a_pausa_sem_acao(como):
    camada = pausa_da_noite()
    if como == "botao_nao":
        camada.click(("ask_no",))
    else:                                    # NAO vem em destaque: Enter sozinho nao pula
        tecla = pygame.K_RETURN if como == "enter" else pygame.K_ESCAPE
        camada.handle(pygame.event.Event(pygame.KEYDOWN, key=tecla), lambda p: p)
    assert camada.view == "pause" and camada.take_action() is None


def test_confirmar_o_pular_pede_a_acao_uma_vez():
    camada = pausa_da_noite()
    camada.click(("ask_yes",))
    assert not camada.open
    assert camada.take_action() == "skip" and camada.take_action() is None


# ------------------------------------------------------------------ pausa solta a taca
def ate_a_festa(tmp_path):
    h = ate_o_duelo_1(tmp_path)
    rng = Random(1)
    vencer_duelo(h, rng)
    clicar(h, LN.trick_card(0).center)
    vencer_duelo(h, rng)
    vencer_duelo(h, rng)
    assert h.night.scene == "party"
    return h


def test_pausar_no_meio_do_arrasto_solta_a_taca(tmp_path):
    h = ate_a_festa(tmp_path)
    assert h.night.drag_start(("night_cup",)) and h.night.cup_dragging
    assert not h.escape()                                 # abre a pausa
    assert not h.night.cup_dragging
    h.night.drop(h.hit(LN.LAWN.center), LN.LAWN.center)   # soltar atrasado nao conta
    quadros(h, 2.0)
    assert h.mode == "noite" and h.night.cup == LN.CUP_HOME
    assert h.night.drag_start(("night_cup",))             # e da para arrastar de novo
    h.night.drop(h.hit(LN.LAWN.center), LN.LAWN.center)
    quadros(h, 2.0)
    assert h.mode in ("adocao", "resultado")


# ------------------------------------------------------------------ texto do resumo
def textos_do_resumo(h) -> list[str]:
    to_result(h)                                          # passa pela adocao
    assert h.mode == "resultado"
    h.notices = []                                        # o aviso de marcos fica por cima
    return draw_texts(h)


@pytest.mark.parametrize("onde", ["beco", "duelo"])
def test_resumo_de_quem_pulou_nao_diz_que_venceu(tmp_path, onde):
    h = novo_na_noite(tmp_path) if onde == "beco" else ate_o_duelo_1(tmp_path)
    h.skip_night()
    textos = textos_do_resumo(h)
    assert has_text(textos, "pulou a Primeira Noite") and not has_text(textos, "venceu")
    assert "PRIMEIRA NOITE" in textos


def test_resumo_de_quem_venceu_diz_que_venceu_mesmo_pulando_na_festa(tmp_path):
    h = ate_a_festa(tmp_path)
    h.skip_night()                                        # ja tinha vencido a final
    textos = textos_do_resumo(h)
    assert has_text(textos, "venceu a Primeira Noite") and not has_text(textos, "pulou")
    assert "PRIMEIRA NOITE" in textos


# ------------------------------------------------------------------ save antigo nao perde gato
FOI_EMBORA = ("embora", "saiu", "saíram", "perdeu", "removid", "se despediu")


def save_antigo(tmp_path, seed: int = 7, extras: int = 0):
    """Grava um save que "ja existia" (sem Estreia vencida); o hub o le do arquivo."""
    s = new_game(game_content(), Random(seed))
    if extras:
        add_cats(s, adults=extras)
    write_save(s, tmp_path / "save.json")
    return {g.id for g in s.cats}


def continuar(tmp_path):
    h = new_hub(tmp_path / "save.json")
    h.click(("menu", "continue"))
    assert h.mode == "noite"
    return h


def jogar_ate_o_quintal(h) -> None:
    nomear(h, "Bisteca")
    rng = Random(1)
    vencer_duelo(h, rng)
    clicar(h, LN.trick_card(0).center)
    vencer_duelo(h, rng)
    vencer_duelo(h, rng)
    assert h.night.drag_start(("night_cup",))
    h.night.drop(h.hit(LN.LAWN.center), LN.LAWN.center)
    quadros(h, 2.0)


def passear_pelas_telas(h) -> list[str]:
    """Adocao, resumo, avisos, quintal e colecao (com todas as paginas): todo texto desenhado."""
    textos: list[str] = []
    for _ in range(30):
        textos += draw_texts(h)
        if h.notice_open():
            h.click(("notice_ok",))
        elif h.mode == "adocao":
            h.click(("reveal_all",))
            textos += draw_texts(h)
            ids = h.adopt.visible_ids()
            h.click(("donate", ids[0]) if ids else ("back",))
        elif h.mode == "resultado":
            h.click(("result_back",))
        else:
            break
    assert h.mode == "cercado", h.mode
    textos += draw_texts(h, frames=5)
    h.click(("pen_btn", "colecao"))
    assert h.mode == "colecao"
    for _ in range(6):
        textos += draw_texts(h)
        h.scroll(3)
    return textos


@pytest.mark.parametrize("como", ["vencer", "pular"])
def test_novo_jogo_termina_a_noite_com_12_gatos(tmp_path, como):
    h = novo_na_noite(tmp_path)
    if como == "pular":
        h.skip_night()
    else:
        jogar_ate_o_quintal(h)
    assert len(salvo(tmp_path).cats) == 12
    passear_pelas_telas(h)


@pytest.mark.parametrize("como", ["vencer", "pular"])
def test_continuar_save_antigo_termina_com_13_gatos_e_nada_diz_que_saiu(tmp_path, como):
    antes = save_antigo(tmp_path)
    h = continuar(tmp_path)
    if como == "pular":
        h.skip_night()
    else:
        jogar_ate_o_quintal(h)
    s = salvo(tmp_path)
    assert len(s.cats) == 13 and antes <= {g.id for g in s.cats}
    textos = passear_pelas_telas(h)
    assert [t for t in textos if any(p in t.lower() for p in FOI_EMBORA)] == []


@pytest.mark.parametrize("extras", [4, 20])
def test_save_antigo_com_colecao_grande_abre_quintal_e_colecao(tmp_path, extras):
    antes = save_antigo(tmp_path, extras=extras)
    h = continuar(tmp_path)
    h.skip_night()
    assert len(salvo(tmp_path).cats) == len(antes) + 1
    passear_pelas_telas(h)
    outro = new_hub(tmp_path / "save.json")
    outro.click(("menu", "continue"))
    assert outro.mode in ("cercado", "adocao") and draw_texts(outro, frames=3)
