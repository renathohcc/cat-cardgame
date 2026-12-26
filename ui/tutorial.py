"""Tutorial curto da primeira Estreia (spec de progressao, secao 4). Puro (sem pygame).

As frases vem de `data/progression.json` (`tutorial_texts`). O que ja foi visto fica em
`save.settings["tutorial"] = {"skipped": bool, "seen": [chaves]}`; a chave so e criada ao comecar a
primeira Estreia, entao quem ja a venceu (save antigo) nunca ve o tutorial. O tutorial repete a cada
Estreia ate ela ser vencida ou o jogador pular (adocao e breed: uma vez so). Nada aqui grava disco:
quem grava e o hub, junto do save de sempre.
"""
from __future__ import annotations

from core import Content, tutorial_texts

KEY = "tutorial"
DUEL_STEPS = {1: ("duelo_1.energia", "duelo_1.jogar_gato", "duelo_1.atacar"),
              2: ("duelo_2.vizinhanca", "duelo_2.manias")}
# frases que voltam a cada nova Estreia ainda nao vencida
RUN_KEYS = ("mapa", "draft") + tuple(k for steps in DUEL_STEPS.values() for k in steps)


class Tutorial:
    def __init__(self, content: Content) -> None:
        self.texts = tutorial_texts(content)

    def state(self, save) -> dict | None:
        return save.settings.get(KEY) if save is not None else None

    def begin(self, save, estreia_won: bool) -> bool:
        """Chamar ao comecar uma Estreia. True = esta run tem tutorial (as frases da run voltam)."""
        st = self.state(save)
        if st is None:
            if estreia_won:
                return False
            st = save.settings[KEY] = {"skipped": False, "seen": []}
        if st["skipped"] or estreia_won:
            return False
        st["seen"] = [k for k in st["seen"] if k not in RUN_KEYS]
        return True

    def text(self, key: str) -> str:
        node = self.texts
        for part in key.split("."):
            node = node.get(part, {}) if isinstance(node, dict) else {}
        return node if isinstance(node, str) else ""

    def pending(self, save, key: str) -> bool:
        st = self.state(save)
        return bool(st) and not st["skipped"] and key not in st["seen"] and bool(self.text(key))

    def mark(self, save, key: str) -> None:
        st = self.state(save)
        if st is not None and key not in st["seen"]:
            st["seen"].append(key)

    def skip(self, save) -> None:
        st = self.state(save)
        if st is not None:
            st["skipped"] = True

    def current(self, hub) -> str | None:
        """Chave da frase a mostrar agora no hub (None = nenhuma)."""
        save = hub.save
        if self.state(save) is None or hub.notice_open():
            return None
        if hub.mode in ("adocao", "criatorio"):
            if hub.mode == "adocao" and hub.adopt.room_for:   # painel de gatil cheio por cima
                return None
            key = "adocao" if hub.mode == "adocao" else "breed"
            return key if self.pending(save, key) else None
        rc = hub.rc
        if hub.mode != "run" or rc is None or not rc.run.tutorial or rc.quit_confirm:
            return None
        if rc.screen == "map":
            return "mapa" if self.pending(save, "mapa") else None
        if rc.screen == "draft":
            return "draft" if self.pending(save, "draft") else None
        if rc.screen == "duel":
            return self._duel(save, rc)
        return None

    def _duel(self, save, rc) -> str | None:
        c = rc.duel_ctrl
        if c is None or c.intro or c.phase in ("dice", "over"):
            return None
        has_cat = any(c.shown.me.field)
        for key in DUEL_STEPS.get(rc.duels_started, ()):
            if not self.pending(save, key):
                continue
            if key == "duelo_1.jogar_gato" and has_cat:      # ja fez: nao precisa mais da frase
                self.mark(save, key)
                continue
            if key == "duelo_1.atacar" and not has_cat:
                return None
            return key
        return None
