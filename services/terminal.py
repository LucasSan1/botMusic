import sys
import threading

try:
    # no Windows isso não existe de padrão, aí a gente se vira
    import readline
except ImportError:
    readline = None

PROMPT = "> "

# as threads do player e do input escrevem no mesmo terminal sem essa trava as mensagens saem misturadas
lock = threading.Lock()

# só fica True enquanto o usuário está de fato digitando no prompt
reading = False


def readInput():
    global reading

    with lock:
        reading = True

    try:
        return input(PROMPT)
    finally:
        with lock:
            reading = False


def log(message):
    # imprime a mensagem sem destruir o que o cara tá digitando
    with lock:
        if readline and reading and sys.stdout.isatty():
            # limpa a linha atual e escreve a mensagem
            print(f"\r\033[K{message}")

            sys.stdout.write(PROMPT + readline.get_line_buffer())
            sys.stdout.flush()
            return

        print(message)
