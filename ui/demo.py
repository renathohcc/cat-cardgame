"""python -m ui.demo <tela> [--seed N]: abre uma tela isolada.

Telas: manias (duelo com o campo montado para mostrar as manias), pausa/opcoes (menu de pausa e opcoes sobre o hub), elite1 (draft da elite), coleira, mapa_coleiras, duelo_coleiras, duelo, run (a run inteira), mapa, draft, descanso (+ _remover, _bloqueado, _draft), fimrun (a run ja no ponto da tela).
quintal_0/quintal_2/quintal_3/quintal_4/quintal_6 (+ _noite), quintal_painel, quintal_desbloqueio, loja_areas/racoes/decoracao, adocao_cheio, breed_racao, ficha_historico, fim_run_meta, prestigio_selo (10a, economia)
torneio(_liberado), progresso(_liberado), marcos, *_novato, mapa_estreia, draft_estreia, tutorial_* (progressao)
noite_beco/nome/duelo1/truque/duelo2/final/revanche/festa: Primeira Noite (em memoria)
criatorio_hub (cercado animado)/menu/colecao/.../doar_confirmar/criatorio/criatorio_casal/criatorio_recusado/novidades: hub em memoria (sem tocar em saves/).
"""
from __future__ import annotations

import asyncio
import sys
from random import Random

from ui.__main__ import main

TELAS = ("duelo", "manias", "run", "mapa", "draft", "elite1", "descanso",
         "descanso_remover", "descanso_bloqueado", "descanso_draft", "fimrun", "abandonar",
         "coleira", "mapa_coleiras", "duelo_coleiras",
         "menu", "colecao", "colecao_deck", "renomear", "adocao", "adocao_vazia", "doar_confirmar",
         "criatorio", "criatorio_casal", "criatorio_recusado", "novidades",
         "criatorio_hub", "criatorio_hub_ficha", "criatorio_hub_adocao", "pausa", "opcoes",
         "quintal_0", "quintal_0_noite", "quintal_2", "quintal_2_noite", "quintal_4", "quintal_4_noite",
         "quintal_3", "quintal_6", "quintal_6_noite",
         "quintal_painel", "quintal_desbloqueio", "loja_areas", "loja_racoes", "loja_decoracao",
         "adocao_cheio", "breed_racao", "ficha_historico", "fim_run_meta", "prestigio_selo", "aviso_deck",
         "torneio", "torneio_liberado", "progresso", "progresso_liberado", "marcos", "criatorio_novato",
         "colecao_novato", "mapa_estreia", "draft_estreia", "tutorial_duelo", "tutorial_mapa", "tutorial_draft",
         "tutorial_adocao", "tutorial_breed",
         "noite_beco", "noite_nome", "noite_duelo1", "noite_truque", "noite_duelo2", "noite_final",
         "noite_revanche", "noite_festa")

if __name__ == "__main__":
    tela = sys.argv[1] if len(sys.argv) > 1 else "duelo"
    if tela not in TELAS:
        raise SystemExit(f"tela desconhecida: {tela}. Disponiveis: {', '.join(TELAS)}")
    if tela == "duelo":
        sys.exit(main(sys.argv[2:]))
    if tela == "manias":
        from ui.app import run as run_duel
        seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
        asyncio.run(run_duel(seed, None, tela))
        sys.exit(0)
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--hora", metavar="HH:MM", default=None, help="forca a hora do cercado")
    a = ap.parse_args(sys.argv[2:])
    if tela in TELAS[TELAS.index("menu"):]:
        from ui.app_hub import run as run_hub
        asyncio.run(run_hub(a.seed if a.seed is not None else Random().randrange(1, 10**6), None, tela, a.hora))
        sys.exit(0)
    from ui.app_run import run
    tela = {"elite1": "draft_elite_1"}.get(tela, tela)
    asyncio.run(run(a.seed if a.seed is not None else Random().randrange(1, 10**6), tela))
