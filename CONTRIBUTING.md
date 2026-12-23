# Como mandar uma música

1. Confirme que a música é livre: tradicional, de autor morto há mais de 70
   anos, ou sua. Para uma transcrição feita por outra pessoa, a licença dela
   também precisa ser livre.
2. Crie um arquivo em `partituras/`, com nome em minúsculas, sem acentos e com
   hífens, como `noite-feliz.abc`. Use uma música que já está lá como modelo.
3. Preencha todos os campos do começo:

   | Campo | O que escrever |
   | --- | --- |
   | `T:` | nome da música |
   | `C:` | quem compôs, ou "Tradicional" e o país |
   | `S:` | de onde vem a música e por que ela é livre |
   | `Z:` | quem fez a transcrição e com qual partitura ela foi conferida |
   | `%%license` | `CC0-1.0`, `PD`, `CC-BY-4.0` ou `CC-BY-SA-4.0` |
   | `%%tags` | palavras para a busca, sem acentos; também escolhem o tema, como `brasil`, `natal`, `classicos` ou `exercicio` |

4. Se a partitura usada na conferência está na internet, ponha o endereço em
   `fontes.tsv`.
5. Rode `python3 ferramentas/conferir.py`. Ele cria a ficha da licença,
   calcula o nível e atualiza as listas.
6. Abra um pull request.

Não aceitamos músicas protegidas, licenças que proíbem uso comercial ou
mudanças, nem letras com autor ainda protegido.
