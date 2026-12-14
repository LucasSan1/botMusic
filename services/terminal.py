import sys
import threading

try:
    # no Windows isso não existe de padrão, aí a gente se vira
    import readline
except ImportError:
    readline = None

# prompt do bot, guardado aqui pra poder reimprimir depois de cada mensagem
PROMPT = "> "

# as threads do player e do input escrevem no mesmo terminal
# sem essa trava as mensagens saem misturadas
lock = threading.Lock()

# só fica True enquanto o usuário está de fato digitando no prompt
# (fora disso o readline ainda guarda o buffer da linha anterior, mas não é pra atrapalhar a impressão de mensagens)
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

            # e devolve o prompt com o texto que já estava digitado,
            # senão o input() some da tela no meio da digitação
            sys.stdout.write(PROMPT + readline.get_line_buffer())
            sys.stdout.flush()
            return

        print(message)
