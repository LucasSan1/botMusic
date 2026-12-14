import threading

queue = []
current = None
playing = False

# RLock porque o listenQueue chama o nextTrack e o nextTrack também
# pega a trava, com Lock comum isso travava o próprio dedo na porta
lock = threading.RLock()


def add(track):
    with lock:
        queue.append(track)


def nextTrack():
    global current

    with lock:
        if queue:
            current = queue.pop(0)
            return current

        current = None
        return None


def isEmpty():
    with lock:
        return len(queue) == 0


def setPlaying(state):
    global playing

    with lock:
        playing = state


def isPlaying():
    with lock:
        return playing


# listener da fila (core do sistema)
def listenQueue():
    # usada pelo playerLoop
    # entrega a próxima música só quando o player está livre
    global current, playing

    with lock:
        if playing:
            return None

        if not queue:
            return None

        track = nextTrack()
        playing = True

        return track


def finishTrack():
    # chamado quando a música realmente termina
    # libera o player pra próxima faixa e esquece a atual
    global playing, current

    with lock:
        playing = False
        current = None


def currentTrack():
    # devolve a faixa que está tocando agora (ou None se não tem nenhuma)
    with lock:
        return current


def listQueue():
    # cópia da fila atual pra visualização
    # evita que o main mexa direto na lista interna
    with lock:
        return queue.copy()
