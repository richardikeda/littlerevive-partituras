"""Confere as partituras e gera o indice.tsv e a pasta licencas/.

Uso:
    python3 ferramentas/conferir.py           gera os arquivos
    python3 ferramentas/conferir.py --check   só confere se estão em dia
"""
import argparse
from pathlib import Path
import sys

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
    return peca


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
              f"- **De onde vem a música:** {peca['origem']}",
              f"- **Quem escreveu a partitura:** {peca['transcricao']}"]
    linhas += [f"- **Onde as notas foram conferidas:** {endereco}" for endereco in fontes]
    return "\n".join(linhas + [f"- **Licença:** {LICENCAS[peca['licenca']]}", ""])


def montar():
    pecas = {caminho.name: ler(caminho) for caminho in sorted((RAIZ / "partituras").glob("*.abc"))}
    if not pecas:
        raise ValueError("a pasta partituras/ está vazia")
    fontes = ler_fontes(pecas)
    colunas = [nome for _, nome in CAMPOS]
    indice = ["\t".join(["arquivo", *colunas])]
    indice += ["\t".join([arquivo, *(peca[nome] for nome in colunas)]) for arquivo, peca in pecas.items()]
    saida = {RAIZ / "indice.tsv": "\n".join(indice) + "\n"}
    for arquivo, peca in pecas.items():
        saida[RAIZ / "licencas" / (Path(arquivo).stem + ".md")] = ficha(arquivo, peca, fontes.get(arquivo, []))
    return saida


def main():
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--check", action="store_true", help="só confere, sem gravar")
    conferir = opcoes.parse_args().check
    try:
        saida = montar()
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
        (RAIZ / "licencas").mkdir(exist_ok=True)
        for caminho, texto in saida.items():
            caminho.write_bytes(texto.encode("utf-8"))
        for caminho in sobras:
            caminho.unlink()
    print(f"{len(saida) - 1} partituras em ordem")
    return 0


if __name__ == "__main__":
    sys.exit(main())
