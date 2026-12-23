"""Lê as notas de uma partitura ABC e sugere nível, temas e instrumentos.

O nível é uma conta simples, igual para todas as músicas, e não a opinião de
um professor. Cada item abaixo soma pontos:
  velocidade (notas por segundo), semicolcheias, tom com 3 ou mais sinais,
  notas fora do tom, saltos grandes, extensão grande e música longa.
"""
import re

NIVEIS = ("Iniciante", "Fácil", "Intermediário", "Avançado")
PONTOS_POR_NIVEL = (0, 3, 6)  # sem pontos: iniciante; até 3: fácil; até 6: intermediário

# Palavras de `%%tags` que põem a música em cada tema; ela pode estar em vários.
TEMAS = (("Cantigas brasileiras", {"brasil"}), ("Infantis", {"infantil"}), ("Natal", {"natal"}),
         ("Clássicos", {"classicos"}), ("Tradicionais do mundo", {"tradicional"}),
         ("Hinos", {"hino"}), ("Danças", {"danca", "valsa", "minueto", "marcha"}),
         ("Canções de ninar", {"ninar"}), ("Exercícios e estudos", {"exercicio", "estudo"}),
         ("Peças novas", {"nova"}))

# Nota mais grave e mais aguda escritas na pauta, em números MIDI (60 = dó central).
INSTRUMENTOS = (("Piano ou teclado", 21, 108), ("Flauta doce soprano", 60, 86), ("Flauta transversal", 60, 96),
                ("Violino", 55, 100), ("Violão", 52, 88), ("Violoncelo", 36, 81))

SEMITONS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SUSTENIDOS = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7,
              "F": -1, "Bb": -2, "Eb": -3, "Ab": -4, "Db": -5, "Gb": -6, "Cb": -7}
MENOR_PARA_MAIOR = {"A": "C", "E": "G", "B": "D", "F#": "A", "C#": "E", "G#": "B", "D#": "F#", "A#": "C#",
                    "D": "F", "G": "Bb", "C": "Eb", "F": "Ab", "Bb": "Db", "Eb": "Gb", "Ab": "Cb"}
SIMBOLO = re.compile(r'"[^"]*"|\[[^\]]*\]|\||([\^_=]?)([A-Ga-gz])([\',]*)(\d*)(/*)(\d*)(-?)|[<>]')


def sinais(tom):
    achado = re.match(r"([A-G][#b]?)(m?)", tom)
    nome = MENOR_PARA_MAIOR[achado[1]] if achado[2] else achado[1]
    return SUSTENIDOS[nome]


def ler_notas(texto):
    """Devolve (tom, compasso, batidas por minuto, [(altura ou None, duração, fora do tom)])."""
    campos = dict(re.findall(r"^([MLQK]):\s*(.*)$", texto, re.M))
    cabeca, corpo = re.split(r"^K:.*\n", texto, maxsplit=1, flags=re.M)
    corpo = "\n".join(linha for linha in corpo.split("\n") if not linha.startswith(("w:", "%")))
    cima, baixo = map(int, campos.get("L", "1/8").split("/"))
    unidade = cima / baixo
    quantos = sinais(campos["K"])
    do_tom = {letra: 1 for letra in "FCGDAEB"[:max(quantos, 0)]}
    do_tom.update({letra: -1 for letra in "BEADGCF"[:max(-quantos, 0)]})
    notas, no_compasso, ligada, sobra = [], {}, False, None
    for achado in SIMBOLO.finditer(corpo):
        simbolo = achado[0]
        if simbolo == "|":
            no_compasso = {}
        if simbolo in "<>":
            if notas:
                altura, duracao, fora = notas[-1]
                notas[-1] = (altura, duracao * (1.5 if simbolo == ">" else 0.5), fora)
                sobra = 0.5 if simbolo == ">" else 1.5
            continue
        if not achado[2]:
            continue
        sinal, letra, oitava, vezes, barras, divide = achado.groups()[:6]
        duracao = unidade * int(vezes or 1) / (int(divide) if divide else 2 ** len(barras))
        duracao, sobra = duracao * (sobra or 1), None
        if letra == "z":
            notas.append((None, duracao, False))
            ligada = False
            continue
        nome, base = letra.upper(), (72 if letra.islower() else 60)
        base += 12 * (oitava.count("'") - oitava.count(","))
        if sinal:
            no_compasso[nome, base] = {"^": 1, "_": -1, "=": 0}[sinal]
        desvio = no_compasso.get((nome, base), do_tom.get(nome, 0))
        altura, fora = base + SEMITONS[nome] + desvio, desvio != do_tom.get(nome, 0)
        if ligada and notas and notas[-1][0] == altura:
            notas[-1] = (altura, notas[-1][1] + duracao, fora)
        else:
            notas.append((altura, duracao, fora))
        ligada = bool(achado[7])
    batidas = int(re.search(r"=\s*(\d+)", campos["Q"])[1])
    return campos["K"].split()[0], campos["M"], batidas, notas


def pontuar(quantos_sinais, batidas, notas):
    tocadas = [nota for nota in notas if nota[0] is not None]
    alturas = [nota[0] for nota in tocadas]
    total = len(tocadas)
    segundos = sum(nota[1] for nota in notas) * 4 * 60 / batidas
    por_segundo = total / segundos
    saltos = sum(abs(b - a) > 7 for a, b in zip(alturas, alturas[1:])) / max(total - 1, 1)
    pontos = sum(por_segundo > limite for limite in (1.8, 2.8, 4.0))
    pontos += sum(nota[1] <= 1 / 16 for nota in tocadas) > total / 10
    pontos += abs(quantos_sinais) >= 3
    pontos += sum(nota[2] for nota in tocadas) > total * 0.03
    pontos += saltos > 0.08
    pontos += max(alturas) - min(alturas) > 19
    pontos += total > 150
    return pontos


def classificar(texto, assuntos):
    tom, compasso, batidas, notas = ler_notas(texto)
    alturas = [nota[0] for nota in notas if nota[0] is not None]
    pontos = pontuar(sinais(tom), batidas, notas)
    palavras = set(assuntos.split())
    return {
        "nivel": NIVEIS[sum(pontos > limite for limite in PONTOS_POR_NIVEL)],
        "temas": [nome for nome, chaves in TEMAS if palavras & chaves] or ["Outros"],
        "instrumentos": [nome for nome, grave, agudo in INSTRUMENTOS
                         if grave <= min(alturas) and max(alturas) <= agudo],
        "tom": tom, "compasso": compasso, "notas": len(alturas),
    }
