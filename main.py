import time
import queue
import logging
import threading

from services import downloads
from services.loggerService import setupLogger
from services.queue import listenQueue, finishTrack, add, listQueue, isPlaying, currentTrack
from services.youtubeSearch import searchMusic, logConfig
from services.player import play, stop, skip, consumeSkip
from services.terminal import log, readInput


buscas = queue.Queue()


def searchLoop():
    while True:
        termo = buscas.get()

        result = searchMusic(termo)

        if not result:
            logging.warning("Busca sem resultado: %s", termo)
            log(f"Nada encontrado: {termo}")
            continue

        add(result)

        logging.info("Adicionado à fila: %s | busca: %s", result["titulo"], termo)
        log(f"Adicionado: {result['titulo']}")


def playerLoop():
    while True:
        track = listenQueue()

        if track:
            if not downloads.estaBaixado(track):
                log(f"Baixando: {track['titulo']}")

            arquivo = downloads.obterArquivo(track)

            # se deram .skip no meio do download, descarta a faixa agora
            pulada = consumeSkip()

            try:
                if not arquivo:
                    logging.error("Faixa perdida (download falhou): %s | %s", track["titulo"], track["url"])
                    log(f"Pulei, o download falhou: {track['titulo']}")
                elif pulada:
                    logging.info("Faixa pulada durante o download: %s", track["titulo"])
                else:
                    logging.info("Tocando: %s | %s", track["titulo"], track["url"])
                    log(f"Tocando: {track['titulo']}")
                    play(arquivo)

                    logging.info("Faixa encerrada: %s", track["titulo"])

            finally:
                finishTrack()

                downloads.liberar(track)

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

        logging.info("Comando .play: %s", arg)

        buscas.put(arg)
        log(f"Buscando: {arg}")

    elif action == ".queue":
        logging.info("Comando .queue (%d na fila)", len(listQueue()))

        log("\nFila:")
        for i, t in enumerate(listQueue()):
            log(f"{i+1}. {t['titulo']}")

    elif action == ".skip":
        # pula a faixa atual; se não tem nada tocando, só avisa
        if not isPlaying():
            log("Nada tocando no momento.")
            return

        track = currentTrack()

        logging.info("Comando .skip: %s", track["titulo"] if track else "faixa desconhecida")

        log(f"Pulando: {track['titulo']}" if track else "Pulando...")

        skip()

    elif action == ".exit":
        logging.info("Comando .exit")
        exit()

    else:
        logging.warning("Comando inválido: %s", action)
        log(f"Comando inválido: {action}")


def main():
    setupLogger()

    log("=== Bot Music (YouTube Engine) ===")
    log("Comandos: .play, .queue, .skip, .exit")

    logging.info("Bot iniciado | pasta temp: %s | prefetch: %d", downloads.PASTA_TEMP, downloads.DOWNLOAD_AHEAD)
    logConfig()

    threading.Thread(target=playerLoop, daemon=True).start()
    threading.Thread(target=searchLoop, daemon=True).start()

    # worker que deixa as próximas faixas já baixadas (prefetch)
    downloads.startWorker()

    try:
        while True:
            cmd = readInput()
            handleCommand(cmd)
    except (KeyboardInterrupt, EOFError):
        log("\nEncerrando...")
    finally:
        # mata o mpv e apaga o que ficou baixado esperando a vez
        stop()
        downloads.encerrar()

        logging.info("Bot encerrado")


if __name__ == "__main__":
    main()
