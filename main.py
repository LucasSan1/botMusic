import os
import time
import queue
import shutil
import tempfile
import threading

from services.queue import listenQueue, finishTrack, add, listQueue, isPlaying, currentTrack
from services.youtubeSearch import searchMusic, downloadAudio
from services.player import play, stop, skip, consumeSkip
from services.terminal import log, readInput

# pasta temporária que segura o áudio baixado enquanto ele toca
PASTA_TEMP = tempfile.mkdtemp(prefix="botMusic-")

buscas = queue.Queue()


def searchLoop():
    while True:
        termo = buscas.get()

        result = searchMusic(termo)

        if not result:
            log(f"Nada encontrado: {termo}")
            continue

        add(result)

        log(f"Adicionado: {result['titulo']}")


def playerLoop():
    while True:
        track = listenQueue()

        if track:
            log(f"Baixando: {track['titulo']}")

            arquivo = None

            try:
                arquivo = downloadAudio(track["url"], PASTA_TEMP)

                # se deram .skip no meio do download, descarta a faixa agora
                pulada = consumeSkip()

                if not arquivo:
                    log(f"Pulei, o download falhou: {track['titulo']}")
                elif not pulada:
                    log(f"Tocando: {track['titulo']}")
                    play(arquivo)

            finally:
                finishTrack()

                # apaga o arquivo já tocado, senão a pasta temp vira cemitério
                if arquivo and os.path.exists(arquivo):
                    os.remove(arquivo)

        time.sleep(0.2)


def handleCommand(cmd):
    cmd = cmd.strip()

    parts = cmd.split(" ", 1)
    action = parts[0]
    arg = parts[1] if len(parts) > 1 else None

    if action == ".play":
        if not arg:
            log("Uso: .play <musica>")
            return

        buscas.put(arg)
        log(f"Buscando: {arg}")

    elif action == ".queue":
        log("\nFila:")
        for i, t in enumerate(listQueue()):
            log(f"{i+1}. {t['titulo']}")

    elif action == ".skip":
        # pula a faixa atual; se não tem nada tocando, só avisa
        if not isPlaying():
            log("Nada tocando no momento.")
            return

        track = currentTrack()

        log(f"Pulando: {track['titulo']}" if track else "Pulando...")

        skip()

    elif action == ".exit":
        exit()

    else:
        log(f"Comando inválido: {action}")


def main():
    log("=== Bot Music (YouTube Engine) ===")
    log("Comandos: .play, .queue, .skip, .exit")

    threading.Thread(target=playerLoop, daemon=True).start()
    threading.Thread(target=searchLoop, daemon=True).start()

    try:
        while True:
            cmd = readInput()
            handleCommand(cmd)
    except (KeyboardInterrupt, EOFError):
        log("\nEncerrando...")
    finally:
        stop()
        shutil.rmtree(PASTA_TEMP, ignore_errors=True)


if __name__ == "__main__":
    main()
