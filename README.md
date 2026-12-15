# Rodolfo Bot 🤖

Bot em português para Discord com música, jogos, economia fictícia, moderação e utilidades.

## Descobrir comandos

Use **`/ajuda`** e escolha **Todos**, **Prefixo (!)** ou **Slash (/)**. Também funciona com `!ajuda` ou `!help`. Para ver uso e atalhos: `!ajuda clima`, `!ajuda remind`.

| O que faz | Slash | Prefixo |
| --- | --- | --- |
| Rola dados | `/dados expressao:2d6` | `!dados 2d6` |
| Sorteia uma opção | `/escolher` (opções: A &#124; B) | `!escolher Pizza &#124; Hambúrguer` |
| Cria votação nativa de 24h | `/enquete` | `!enquete "Qual jogo?" Valorant &#124; CS2` |
| Calcula uma expressão | `/calc` | `!calc (2 + 3) * 4` |
| Mostra saldo, clima ou latência | `/saldo`, `/clima`, `/ping` | `!saldo`, `!clima`, `!ping` |

A enquete requer **Enviar enquetes** para quem invoca e para o bot. Atalhos como `!balance`, `!temperatura` e `!calculator` continuam funcionando. Música, lembretes e moderação continuam no prefixo; `/number` é exclusivo do slash.

## Executar

1. Use Python 3.11 ou 3.12 e instale: `python -m pip install -r requirements.txt`.
2. Copie `.env.example` para `.env` e informe `TOKEN` e `MONGO_URI`. Configure a chave de clima apenas se for usar o recurso. Nunca publique `.env`.
3. Convide o aplicativo com os escopos **bot** e **applications.commands**, concedendo só as permissões necessárias para os recursos desejados.
4. Para comandos de texto, ative **Message Content Intent** no Discord Developer Portal e configure `ENABLE_MESSAGE_CONTENT=true`. Para reproduzir voz e música, instale o FFmpeg; a configuração de voz já existente continua separada.
5. Execute `python bot.py`. Os comandos slash são sincronizados na inicialização. Para testar só em um servidor, use `DISCORD_TEST_GUILD_ID`. Defina `SYNC_SLASH_COMMANDS=false` para pular a sincronização.

O complemento legado de IA é opcional: instale `google-generativeai` separadamente se ainda usa esses comandos e configure as chaves correspondentes. Não é necessário para comandos de jogos e utilidades.

## Organização

- `cogs/prefix/`: comandos via mensagem, eventos e funcionalidades existentes.
- `cogs/slash/`: comandos que existem somente como interação.
- `cogs/hybrid/`: uma implementação por comando, disponível nas duas modalidades.
- `custom/CustomHelp.py`: índice gerado a partir dos comandos que o bot realmente carregou.

Testes offline, sem token, rede do Discord ou MongoDB em execução: `python -m unittest discover -s tests -v`.

Se já clonou antes da renomeação, atualize o endereço local com `git remote set-url origin https://github.com/faveroo/rodolfo-bot.git`.
