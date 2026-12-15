import os
import logging
import zipfile
import subprocess
import threading
from pathlib import Path

from services.terminal import log

# pasta onde fica o player portátil do projeto (no Windows não tem mpv no PATH)
BIN_DIR = Path(__file__).resolve().parent.parent / "bin"

currentProcess = None
stopped = False
skipRequested = False
lock = threading.Lock()


def _extrairMpvWindows():
    # no Windows o mpv não existe no sistema; o zip vem no repo porque o
    # exe tem 118MB e passa do limite de 100MB por arquivo do GitHub
    # extrai uma vez e depois usa o bin/mpv.exe direto
    compactado = BIN_DIR / "mpv-windows.zip"
    destino = BIN_DIR / "mpv.exe"

    if not compactado.exists():
        return None

    try:
        with zipfile.ZipFile(compactado) as zipado:
            zipado.extract("mpv.exe", BIN_DIR)

        logging.info("mpv extraído do zip: %s", destino)
        return str(destino)
    except (OSError, zipfile.BadZipFile) as error:
        # zip corrompido ou sem permissão de escrita: avisa e segue a vida
        logging.error("Não consegui extrair o mpv de %s: %s", compactado, error)
        return None


def mpvPath():
    # ordem de preferência: variável de ambiente (pra testes/override),
    # binário portátil dentro do projeto e, por último, o mpv do sistema
    # (Linux normalmente tem no PATH; Windows precisa do portátil)
    configurado = os.environ.get("BOTMUSIC_MPV")

    if configurado:
        return configurado

    for nome in ("mpv.exe", "mpv"):
        candidato = BIN_DIR / nome

        if candidato.exists():
            return str(candidato)

    if os.name == "nt":
        extraido = _extrairMpvWindows()

        if extraido:
            return extraido

    return "mpv"


def play(arquivo):
    # toca o arquivo local (baixado pelo youtubeSearch) e só retorna quando a música acaba 
    # é isso que mantém a fila na ordem em vez de virar um remix forçado de todas as faixas ao mesmo tempo
    global currentProcess, skipRequested

    with lock:
        if stopped:
            return

        # se pediram .skip enquanto baixava, nem começa essa faixa
        if skipRequested:
            skipRequested = False
            return

    try:
        process = subprocess.Popen([
            mpvPath(),
            "--no-video",
            "--no-terminal",
            "--really-quiet",
            arquivo
        ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        # sem mpv no PATH não tem milagre, só avisa e segue o baile
        logging.error("mpv não encontrado; faixa não tocada: %s", arquivo)
        log("mpv não encontrado (procurei BOTMUSIC_MPV, botMusic/bin/mpv[.exe] e o PATH), essa faixa vai passar em branco")
        return

    # guarda o processo atual pra poder matar no .skip e no .exit
    with lock:
        currentProcess = process

    try:
        process.wait()
    finally:
        with lock:
            currentProcess = None
            skipRequested = False

    # código 0 é fim normal, negativo é a gente matando, o resto é mpv chiando
    if process.returncode and process.returncode > 0 and not stopped:
        logging.warning("mpv terminou com erro (código %s): %s", process.returncode, arquivo)
        log(f"mpv terminou com erro (código {process.returncode})")


def killCurrent():
    global currentProcess

    with lock:
        process = currentProcess

    if process and process.poll() is None:
        process.terminate()

        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            # não quis sair de boa? vai sair de mal
            process.kill()


def skip():
    global skipRequested

    with lock:
        skipRequested = True

    killCurrent()


def consumeSkip():
    global skipRequested

    with lock:
        pediu = skipRequested
        skipRequested = False
        return pediu


def stop():
    global stopped

    with lock:
        stopped = True

    killCurrent()
