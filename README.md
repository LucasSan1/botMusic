# botMusic

**(AINDA EM DESENVOLVIMENTO)** 
Bot de música em linha de comando: busca no YouTube, baixa o áudio com `yt-dlp` e toca localmente com `mpv`.

## Como funciona

- `.play <termo>` busca no YouTube em uma thread separada, pra não travar o prompt.
- A faixa entra na fila, um worker baixa as **2 próximas** já adiantado, um download por vez.
- O player baixa (se ainda não estiver baixado), toca com `mpv` e só libera a fila quando a faixa termina.
- Cada arquivo é apagado assim que a faixa sai do player (seguro pro Windows, onde não dá pra apagar arquivo em uso).
- `.skip` mata o `mpv` atual e parte pra próxima; também funciona durante o download (descarta a faixa).

## Requisitos

- Python 3
- `yt-dlp`
- `mpv`:
  - **Linux**: instale pelo gerenciador de pacotes (ex.: `sudo apt install mpv`)
  - **Windows**: já vem no repositório comprimido em `bin/mpv-windows.zip`; no primeiro `.play` o bot extrai o `mpv.exe` pra `bin/` sozinho (veja `bin/README.md`)
  - Ordem de busca do executável: `BOTMUSIC_MPV` → `bin/mpv.exe` ou `bin/mpv` → `mpv` do PATH

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Rodando

```bash
python main.py
```

Comandos disponíveis:

| Comando | Descrição |
|---|---|
| `.play <música>` | Busca no YouTube e adiciona à fila |
| `.queue` | Mostra a fila atual |
| `.skip` | Pula a faixa atual |
| `.exit` | Encerra o bot (também sai com Ctrl+C / Ctrl+D) |

## Variáveis de ambiente

- `BOTMUSIC_TEMP`: pasta dos áudios temporários. Sem ela, usa uma pasta `botMusic-XXXX` no temp do sistema (apagada ao sair). Com ela, usa a pasta e esvazia, mas não apaga a pasta em si.
- `BOTMUSIC_MPV`: caminho explícito do executável do `mpv`.

## Logs

Arquivo em `~/botMusic/logs/app.log` (`C:\Users\<usuário>\botMusic\logs\app.log` no Windows). Registra comandos, buscas, downloads (com tamanho), falhas, erros do `mpv` e crashes.

## Estrutura

```
main.py                    loop de comandos, threads de busca e de reprodução
services/queue.py          fila e estado do player
services/youtubeSearch.py  busca e download (yt-dlp)
services/downloads.py      prefetch e limpeza dos arquivos temporários
services/player.py         execução do mpv, skip/stop e resolução do binário
services/loggerService.py  log em arquivo + captura de crashes
services/terminal.py       prompt e log no terminal sem quebrar a digitação
bin/mpv-windows.zip        mpv portátil do Windows
```
