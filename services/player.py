import subprocess
import logging
import threading

from services.terminal import log

currentProcess = None
stopped = False
skipRequested = False
lock = threading.Lock()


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
            "mpv",
            "--no-video",
            "--no-terminal",
            "--really-quiet",
            arquivo
        ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        # sem mpv no PATH não tem milagre, só avisa e segue o baile
        logging.error("mpv não encontrado no PATH; faixa não tocada: %s", arquivo)
        log("mpv não encontrado no PATH, essa faixa vai passar em branco")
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
