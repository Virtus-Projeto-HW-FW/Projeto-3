#!/usr/bin/env python3
"""Verifica colisões de intermodulação entre frequências de dither (ADR-001).

Para cada conjunto (f_I, f_Q, f_Phi) em Hz inteiros, lista os produtos
a*f_I + b*f_Q + c*f_Phi (ordem |a|+|b|+|c| <= K) que caem exatamente sobre
um dos 6 "bins" demodulados (1f e 2f de cada canal), além do próprio termo.

Uso:  python3 verifica_dither.py 17 23 29
      python3 verifica_dither.py 17 42 45 --ordem 5
"""
import argparse
import itertools

REDE_HZ = 60


def bins_de(freqs):
    nomes = ("I", "Q", "PHI")
    bins = {}
    for i, f in enumerate(freqs):
        bins[f] = (i, 1, f"1f_{nomes[i]}")
        bins[2 * f] = (i, 2, f"2f_{nomes[i]}")
    return bins


def colisoes(freqs, ordem_max):
    bins = bins_de(freqs)
    achados = []
    faixa = range(-ordem_max, ordem_max + 1)
    for coef in itertools.product(faixa, repeat=len(freqs)):
        ordem = sum(abs(c) for c in coef)
        if ordem == 0 or ordem > ordem_max:
            continue
        valor = sum(c * f for c, f in zip(coef, freqs))
        if valor <= 0 or valor not in bins:
            continue
        canal, harm, nome = bins[valor]
        proprio = [0] * len(freqs)
        proprio[canal] = harm
        if list(coef) == proprio:
            continue
        achados.append((ordem, coef, valor, nome))
    return sorted(achados)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("freqs", type=int, nargs=3, help="f_I f_Q f_PHI em Hz inteiros")
    ap.add_argument("--ordem", type=int, default=4, help="ordem máxima (padrão 4)")
    args = ap.parse_args()

    bins = bins_de(args.freqs)
    if len(bins) < 6:
        print("ERRO: bins repetidos (alguma f é igual a outra ou ao dobro de outra)")
        raise SystemExit(1)
    ordenados = sorted(bins)
    print("Bins demodulados (Hz):", ordenados)
    print("Menor distância entre bins: %d Hz" % min(b - a for a, b in zip(ordenados, ordenados[1:])))
    print("Menor distância de um bin à rede (%d Hz): %d Hz" % (REDE_HZ, min(abs(b - REDE_HZ) for b in ordenados)))

    achados = colisoes(args.freqs, args.ordem)
    if not achados:
        print("OK: nenhuma colisão até a ordem %d." % args.ordem)
        return
    print("COLISÕES até a ordem %d:" % args.ordem)
    for ordem, coef, valor, nome in achados:
        print(f"  ordem {ordem}: {coef[0]:+d}*fI {coef[1]:+d}*fQ {coef[2]:+d}*fPHI = {valor} Hz -> cai em {nome}")
    raise SystemExit(2)


if __name__ == "__main__":
    main()
