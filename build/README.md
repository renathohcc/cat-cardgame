# Build do Chaoscats

Tudo roda a partir da raiz do repo, num venv **fora do repo** (ex.: `%TEMP%\chaoscats-build`):

```
python -m venv %TEMP%\chaoscats-build
%TEMP%\chaoscats-build\Scripts\pip install -r build\requirements-build.txt
```

## PC (Windows, PyInstaller --onedir, sem console)

```
%TEMP%\chaoscats-build\Scripts\python build\build_pc.py
```
Saida: `build/out/pc/dist/Chaoscats/Chaoscats.exe` e `build/out/pc/Chaoscats-windows.zip` (o que vai para
testadores: extrair e abrir `Chaoscats/Chaoscats.exe`; a pasta vai inteira).
Save, prefs e errors.log ficam em `%APPDATA%\Chaoscats\` (`CHAOSCATS_HOME` troca a pasta). Flags do jogo passam direto
(`Chaoscats.exe --hora 22:00`). `CHAOSCATS_CONSOLE=1` antes do build gera uma versao com console para depurar;
`CHAOSCATS_AUDIO=off` desliga o audio em execucao.

## Navegador (pygbag)

```
%TEMP%\chaoscats-build\Scripts\python build\build_web.py           # so gera
%TEMP%\chaoscats-build\Scripts\python build\build_web.py --serve   # gera e serve em http://localhost:8000
```
Pacote publicavel: `build/out/web/Chaoscats-web.zip` (index.html + app.apk, favicon). Precisa de internet (o runtime
WebAssembly e o wheel do pygame-ce vem de pygame-web.github.io). **Nao** abra o index.html com
`python -m http.server`: os wheels sao pedidos em `/cdn/` e so o servidor do proprio pygbag atende.

`build/stage.py` faz a copia filtrada (sem `_*`, `assets/tools`, reports, docs, tests, sim, saves).
`build/web/main.py` e `build/web/jsonschema.py` entram so no pacote web (ver `reports/T11.0-build.md`).

## Diagnostico de audio no navegador (nao publicar)

```
%TEMP%\chaoscats-build\Scripts\python build\diag_web.py --serve
```
Gera `build/out/diag/` (fora do pacote publicavel) com o audio instrumentado (`build/web/diag.py`): o console
do navegador mostra linhas `DIAG {...}` (tempo de decodificacao, canais, travamentos). Para parar o servidor no
Windows, encerre a arvore do processo (`taskkill /PID <pid> /T /F`): o python do venv abre um filho.

## Licenca das falas (ElevenLabs, plano gratuito): vale para todo pacote publicado

As falas em `assets/audio/voz/` sao do plano GRATUITO do ElevenLabs. Enquanto estiverem no jogo:
o jogo e **gratuito e nao comercial**, e o **titulo da pagina de publicacao** credita "elevenlabs.io"
(ou "11.ai"), ex.: "Chaoscats (vozes: elevenlabs.io)". Nao publicar na Steam paga nem cobrar no itch.io
sem trocar as falas ou o plano. Detalhes e fonte: `assets/LICENSES.md`.
