import os
import time
import shutil
import logging
import tempfile
import threading

from services.queue import listQueue
from services.youtubeSearch import downloadAudio

# quantas faixas já baixadas ficam esperando além da que está tocando
DOWNLOAD_AHEAD = 2

# pasta temp configurável: BOTMUSIC_TEMP manda, sem ela, cria uma pasta própria dentro do temp do sistema (e nesse caso dá pra apagar tudo no fim)
pastaConfigurada = os.environ.get("BOTMUSIC_TEMP")

if pastaConfigurada:
    PASTA_TEMP = os.path.abspath(os.path.expanduser(pastaConfigurada))
    os.makedirs(PASTA_TEMP, exist_ok=True)
    PASTA_PROPRIA = False
else:
    PASTA_TEMP = tempfile.mkdtemp(prefix="botMusic-")
    PASTA_PROPRIA = True

# registro por faixa: id(track) -> estado do download (o track é um dict, então não dá pra usar ele direto como chave)
itens = {}
lock = threading.Lock()

downloadLock = threading.Lock()

ativo = True


def _item(track):
    with lock:
        item = itens.get(id(track))

        if item is None:
            item = {
                "track": track,  # segura a referência, senão o id pode ser reaproveitado
                "arquivo": None,
                "evento": threading.Event(),
            }
            itens[id(track)] = item

        return item


def obterArquivo(track):
    # garante o arquivo da faixa e devolve o caminho (ou None se falhou)
    item = _item(track)

    if not item["evento"].is_set():
        with downloadLock:
            # outro thread pode ter baixado enquanto esperava a vez
            if not item["evento"].is_set():
                logging.info("Baixando: %s | %s", track["titulo"], track["url"])

                arquivo = downloadAudio(track["url"], PASTA_TEMP)

                if arquivo:
                    try:
                        tamanho = os.path.getsize(arquivo) / 1024 / 1024
                    except OSError:
                        tamanho = 0

                    logging.info("Download concluído: %s | %.2f MB | %s", track["titulo"], tamanho, arquivo)

                if not ativo:
                    # o bot tá encerrando, esse arquivo não serve mais pra nada
                    if arquivo and os.path.exists(arquivo):
                        os.remove(arquivo)
                    arquivo = None

                    logging.info("Download descartado (encerrando): %s", track["titulo"])

                with lock:
                    item["arquivo"] = arquivo

                item["evento"].set()

    return item["arquivo"]


def estaBaixado(track):
    # só pra interface saber se precisa mostrar "Baixando:"
    with lock:
        item = itens.get(id(track))
        return bool(item and item["arquivo"])


def liberar(track):
    with lock:
        item = itens.pop(id(track), None)

    if item and item["arquivo"] and os.path.exists(item["arquivo"]):
        try:
            os.remove(item["arquivo"])
        except OSError as error:
            # no Windows isso acontece se o mpv ainda estiver com o arquivo aberto, some no fim do bot, mas melhor deixar registrado
            logging.warning("Não consegui apagar %s: %s", item["arquivo"], error)


def workerLoop():
    while ativo:
        for track in listQueue()[:DOWNLOAD_AHEAD]:
            if not ativo:
                break

            with lock:
                item = itens.get(id(track))

            if item and item["evento"].is_set():
                continue

            obterArquivo(track)

        time.sleep(0.3)


def startWorker():
    threading.Thread(target=workerLoop, daemon=True).start()


def encerrar():
    # bot indo dormir = para o worker e apaga o que ficou baixado esperando a vez
    global ativo

    with lock:
        ativo = False
        pendentes = list(itens.values())
        itens.clear()

    removidos = 0

    for item in pendentes:
        arquivo = item["arquivo"]

        if arquivo and os.path.exists(arquivo):
            try:
                os.remove(arquivo)
                removidos += 1
            except OSError as error:
                logging.warning("Não consegui apagar %s: %s", arquivo, error)

    # só apaga a pasta inteira se foi eu quem criou
    if PASTA_PROPRIA:
        shutil.rmtree(PASTA_TEMP, ignore_errors=True)

    if removidos:
        logging.info("Downloads pendentes apagados no encerramento: %d", removidos)
