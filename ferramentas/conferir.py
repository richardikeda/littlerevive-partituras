"""Confere as partituras e gera indice.tsv, licencas/, listas/ e o resumo do README.

Uso:
    python3 ferramentas/conferir.py           gera os arquivos
    python3 ferramentas/conferir.py --check   só confere se estão em dia
"""
import argparse
from collections import Counter
from pathlib import Path
import sys

from classificar import INSTRUMENTOS, NIVEIS, TEMAS, classificar

RAIZ = Path(__file__).resolve().parent.parent
LICENCAS = {
    "PD": "Domínio público. Pode copiar, tocar, imprimir, mudar e vender.",
    "CC0-1.0": "CC0 1.0 (dedicada ao domínio público). Pode copiar, tocar, imprimir, mudar e vender, "
               "sem pedir licença. Texto: https://creativecommons.org/publicdomain/zero/1.0/deed.pt-br",
    "CC-BY-4.0": "CC BY 4.0. Pode copiar, mudar e vender, desde que cite o autor. "
                 "Texto: https://creativecommons.org/licenses/by/4.0/deed.pt-br",
    "CC-BY-SA-4.0": "CC BY-SA 4.0. Pode copiar, mudar e vender, desde que cite o autor e use a mesma licença "
                    "no que fizer. Texto: https://creativecommons.org/licenses/by-sa/4.0/deed.pt-br",
}
CAMPOS = (("T:", "titulo"), ("C:", "autor"), ("%%license ", "licenca"), ("%%tags ", "assuntos"),
          ("S:", "origem"), ("Z:", "transcricao"))
CLASSES = ("nivel", "temas", "instrumentos", "tom", "compasso", "notas")
COMECO, FIM = "<!-- resumo: gerado por ferramentas/conferir.py -->", "<!-- fim do resumo -->"


def ler(caminho):
    texto = caminho.read_bytes().decode("utf-8")
    if "\r" in texto or "\t" in texto:
        raise ValueError(f"{caminho.name}: use fim de linha LF e nenhuma tabulação")
    peca = {}
    for linha in texto.split("\n"):
        if linha.startswith("K:"):
            break
        for prefixo, nome in CAMPOS:
            if linha.startswith(prefixo):
                peca.setdefault(nome, linha[len(prefixo):].strip())
    falta = [prefixo.strip() for prefixo, nome in CAMPOS if not peca.get(nome)]
    if falta:
        raise ValueError(f"{caminho.name}: falta {', '.join(falta)}")
    if peca["licenca"] not in LICENCAS:
        raise ValueError(f"{caminho.name}: a licença {peca['licenca']} não está entre as aceitas")
    return {**peca, **classificar(texto, peca["assuntos"])}


def ler_fontes(nomes):
    fontes = {}
    for linha in (RAIZ / "fontes.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        arquivo, endereco = linha.split("\t")
        if arquivo not in nomes:
            raise ValueError(f"fontes.tsv: {arquivo} não existe em partituras/")
        fontes.setdefault(arquivo, []).append(endereco)
    return fontes


def ficha(arquivo, peca, fontes):
    linhas = [f"# {peca['titulo']}", "",
              f"- **Partitura:** [{arquivo}](../partituras/{arquivo})",
              f"- **Quem compôs:** {peca['autor']}",
              f"- **Nível:** {peca['nivel']}",
              f"- **De onde vem a música:** {peca['origem']}",
              f"- **Quem escreveu a partitura:** {peca['transcricao']}"]
    linhas += [f"- **Onde as notas foram conferidas:** {endereco}" for endereco in fontes]
    return "\n".join(linhas + [f"- **Licença:** {LICENCAS[peca['licenca']]}", ""])


def tabela(pecas):
    linhas = ["| Música | Quem compôs | Nível | Tom | Notas | Licença |", "| --- | --- | --- | --- | ---: | --- |"]
    for arquivo, peca in sorted(pecas, key=lambda par: (NIVEIS.index(par[1]["nivel"]), par[1]["titulo"])):
        ficha_da_peca = f"[{peca['licenca']}](../licencas/{Path(arquivo).stem}.md)"
        linhas.append(f"| [{peca['titulo']}](../partituras/{arquivo}) | {peca['autor']} | {peca['nivel']} "
                      f"| {peca['tom']} | {peca['notas']} | {ficha_da_peca} |")
    return linhas


def lista(titulo, aviso, grupos):
    linhas = [f"# {titulo}", "", aviso]
    for nome, pecas in grupos:
        if pecas:
            linhas += ["", f"## {nome} ({len(pecas)})", "", *tabela(pecas)]
    return "\n".join([*linhas, ""])


def montar_listas(pecas):
    itens = list(pecas.items())
    autores = sorted({peca["autor"] for peca in pecas.values()})

    def separar(nomes, campo):
        return [(nome, [item for item in itens if nome in item[1][campo]]) for nome in nomes]

    return {
        "por-nivel.md": lista("Músicas por nível", "O nível sai de uma conta automática (velocidade, saltos, extensão, "
                              "tom e tamanho). Serve de guia, não substitui um professor.",
                              [(nome, [i for i in itens if i[1]["nivel"] == nome]) for nome in NIVEIS]),
        "por-tema.md": lista("Músicas por tema", "Uma música pode aparecer em mais de um tema.",
                             separar([nome for nome, _ in TEMAS] + ["Outros"], "temas")),
        "por-compositor.md": lista("Músicas por compositor", "As tradicionais estão separadas pelo país de origem.",
                                   [(nome, [i for i in itens if i[1]["autor"] == nome]) for nome in autores]),
        "por-instrumento.md": lista("Músicas por instrumento", "Mostra em quais instrumentos as notas cabem, do jeito "
                                    "que estão escritas. Caber não quer dizer que a música foi feita para ele.",
                                    separar([nome for nome, *_ in INSTRUMENTOS], "instrumentos")),
    }


def resumir(pecas):
    niveis = Counter(peca["nivel"] for peca in pecas.values())
    temas = Counter(tema for peca in pecas.values() for tema in peca["temas"])
    linhas = [COMECO, f"Hoje são **{len(pecas)} músicas**.", "", "| Nível | Músicas |", "| --- | ---: |"]
    linhas += [f"| [{nome}](listas/por-nivel.md#{nome.lower()}-{niveis[nome]}) | {niveis[nome]} |" for nome in NIVEIS]
    linhas += ["", "| Tema | Músicas |", "| --- | ---: |"]
    linhas += [f"| [{nome}](listas/por-tema.md#{nome.lower().replace(' ', '-')}-{temas[nome]}) | {temas[nome]} |"
               for nome, _ in TEMAS if temas[nome]]
    return "\n".join([*linhas, FIM])


def montar():
    pecas = {caminho.name: ler(caminho) for caminho in sorted((RAIZ / "partituras").glob("*.abc"))}
    if not pecas:
        raise ValueError("a pasta partituras/ está vazia")
    fontes = ler_fontes(pecas)
    colunas = [nome for _, nome in CAMPOS] + list(CLASSES)
    indice = ["\t".join(["arquivo", *colunas])]
    indice += ["\t".join([arquivo, *(celula(peca[nome]) for nome in colunas)]) for arquivo, peca in pecas.items()]
    saida = {RAIZ / "indice.tsv": "\n".join(indice) + "\n"}
    for arquivo, peca in pecas.items():
        saida[RAIZ / "licencas" / (Path(arquivo).stem + ".md")] = ficha(arquivo, peca, fontes.get(arquivo, []))
    for nome, texto in montar_listas(pecas).items():
        saida[RAIZ / "listas" / nome] = texto
    leia = (RAIZ / "README.md").read_bytes().decode("utf-8")
    antes, resto = leia.split(COMECO)
    saida[RAIZ / "README.md"] = antes + resumir(pecas) + resto.split(FIM)[1]
    return saida, len(pecas)


def celula(valor):
    return ", ".join(valor) if isinstance(valor, list) else str(valor)


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--check", action="store_true", help="só confere, sem gravar")
    conferir = opcoes.parse_args().check
    try:
        saida, total = montar()
    except ValueError as erro:
        print(erro, file=sys.stderr)
        return 1
    sobras = set((RAIZ / "licencas").glob("*.md")) - set(saida)
    if conferir:
        velhos = [c for c, t in saida.items() if not c.exists() or c.read_bytes() != t.encode("utf-8")]
        for caminho in sorted([*velhos, *sobras]):
            print(f"{caminho.relative_to(RAIZ)} desatualizado: rode ferramentas/conferir.py", file=sys.stderr)
        if velhos or sobras:
            return 1
    else:
        for pasta in ("licencas", "listas"):
            (RAIZ / pasta).mkdir(exist_ok=True)
        for caminho, texto in saida.items():
            caminho.write_bytes(texto.encode("utf-8"))
        for caminho in sobras:
            caminho.unlink()
    print(f"{total} partituras em ordem")
    return 0


if __name__ == "__main__":
    sys.exit(main())
