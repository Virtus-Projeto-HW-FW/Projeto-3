# -*- coding: utf-8 -*-
"""Gera os desenhos .asc do LTspice a partir dos netlists .cir da V2.0 e confere a conectividade.

Cada componente usa os simbolos CV_*.asy da pasta LTspice (os mesmos da V1.1). As ligacoes sao feitas por
rotulos de rede (FLAG) em todos os pinos, como nos desenhos da V1.1: rotulos iguais unem redes.
A conferencia le o .asc gerado, monta o netlist que o LTspice produziria e compara com o .cir linha a linha.
"""
import glob, os, re, sys

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'LTspice')


def le_asy(path):
    prefixo, pinos, atual = None, [], None
    for ln in open(path, encoding='latin-1').read().splitlines():
        p = ln.split()
        if not p:
            continue
        if p[0] == 'SYMATTR' and p[1] == 'Prefix':
            prefixo = p[2]
        elif p[0] == 'PIN':
            atual = {'x': int(p[1]), 'y': int(p[2])}
            pinos.append(atual)
        elif p[0] == 'PINATTR' and p[1] == 'SpiceOrder':
            atual['ordem'] = int(p[2])
        elif p[0] == 'PINATTR' and p[1] == 'PinName':
            atual['nome'] = ' '.join(p[2:])
    pinos.sort(key=lambda q: q['ordem'])
    return prefixo, pinos


SIMB = {os.path.basename(f)[:-4]: le_asy(f) for f in glob.glob(os.path.join(PASTA, 'CV_*.asy'))}


def le_cir(path):
    linhas = open(path, encoding='latin-1').read().replace('\r', '').split('\n')
    titulo = linhas[0]
    comentarios, diretivas, elementos = [], [], []
    bloco_sub = None
    for ln in linhas[1:]:
        s = ln.strip()
        if not s:
            continue
        if bloco_sub is not None:
            bloco_sub.append(s)
            if s.lower().startswith('.ends'):
                diretivas.append('\\n'.join(bloco_sub))
                bloco_sub = None
            continue
        if s.startswith('*'):
            comentarios.append(s[1:].strip())
        elif s.lower().startswith('.subckt'):
            bloco_sub = [s]
        elif s.startswith('.'):
            if s.lower() != '.end':
                diretivas.append(s)
        else:
            elementos.append(s)
    return titulo, comentarios, diretivas, elementos


def simbolo(el):
    nome = el.split()[0]
    t = nome[0].upper()
    if t == 'R':
        return 'CV_RH', 2
    if t == 'C':
        return 'CV_CH', 2
    if t == 'L':
        return 'CV_LH', 2
    if t == 'V':
        return 'CV_V', 2
    if t == 'I':
        return 'CV_I', 2
    if t == 'B':
        return ('CV_BI' if re.search(r'\bI\s*=', el) else 'CV_B'), 2
    if t == 'E':
        return 'CV_E', 4
    if t == 'S':
        return 'CV_SW', 4
    if t == 'X':
        p = el.split()
        modelo = [w for w in p[1:] if '=' not in w][-1]
        if modelo in ('OPA380', 'OPAx197', 'OP_FUNC'):
            return 'CV_OP', 5
        if modelo == 'CMP_OC':
            return 'CV_CMP', 4
        if modelo in ('MONO_FUNC', 'LATCH_FUNC'):
            return 'CV_MONO', 4
    raise ValueError('sem simbolo para: ' + el)


def separa(el, npinos):
    p = el.split()
    nome, nos = p[0], p[1:1 + npinos]
    resto = ' '.join(p[1 + npinos:])
    return nome, nos, resto


def gera(cir, asc):
    titulo, coms, dirs, els = le_cir(cir)
    out = ['Version 4.1']
    col, larg, alt = 6, 576, 448
    nlin = (len(els) + col - 1) // col
    y0 = 96 + 48 * (len(coms) + 4)
    out.append(f'SHEET 1 {col * larg + 256} {y0 + nlin * alt + 96 + 48 * (len(dirs) + 2)}')
    out.append(f'TEXT 64 32 Left 3 ;{titulo}')
    out.append('TEXT 64 80 Left 2 ;Desenho do netlist {}: rotulos iguais unem redes. Resultados da V2.0 obtidos no ngspice 42 a partir do .cir.'.format(os.path.basename(cir)))
    for k, c in enumerate(coms):
        out.append(f'TEXT 64 {128 + 48 * k} Left 2 ;{c}')
    for i, el in enumerate(els):
        sym, npin = simbolo(el)
        nome, nos, resto = separa(el, npin)
        pref, pinos = SIMB[sym]
        cx = 160 + (i % col) * larg
        cy = y0 + (i // col) * alt
        out.append(f'SYMBOL {sym} {cx} {cy} R0')
        inst = nome[1:] if (sym in ('CV_OP', 'CV_CMP', 'CV_MONO') and nome.upper().startswith('X')) else nome
        out.append(f'SYMATTR InstName {inst}')
        if sym in ('CV_OP', 'CV_CMP', 'CV_MONO'):
            p = resto.split()
            out.append(f'SYMATTR Value {p[0]}')
            if len(p) > 1:
                out.append('SYMATTR SpiceLine ' + ' '.join(p[1:]))
        else:
            out.append(f'SYMATTR Value {resto}')
        for pin, no in zip(pinos, nos):
            out.append(f'FLAG {cx + pin["x"]} {cy + pin["y"]} {no}')
    yd = y0 + nlin * alt + 64
    out.append(f'TEXT 64 {yd} Left 2 ;Diretivas de simulacao')
    for k, d in enumerate(dirs):
        out.append(f'TEXT 64 {yd + 48 * (k + 1)} Left 2 !{d}')
    open(asc, 'w', encoding='latin-1', newline='\n').write('\n'.join(out) + '\n')
    return len(els)


def netlist_do_asc(asc):
    """Monta o netlist como o LTspice faria: prefixo + nome, nos por SpiceOrder, Value e SpiceLine."""
    flags, simbs = {}, []
    atual = None
    for ln in open(asc, encoding='latin-1').read().replace('\r', '').split('\n'):
        p = ln.split(' ', 3)
        if p[0] == 'FLAG':
            flags[(int(p[1]), int(p[2]))] = ln.split(' ', 3)[3]
        elif p[0] == 'SYMBOL':
            atual = {'sym': p[1], 'x': int(p[2]), 'y': int(p[3].split()[0]), 'attr': {}}
            simbs.append(atual)
        elif p[0] == 'SYMATTR':
            k, v = ln.split(' ', 2)[1:]
            atual['attr'][k] = v
    linhas = []
    for s in simbs:
        pref, pinos = SIMB[s['sym']]
        nos = [flags.get((s['x'] + q['x'], s['y'] + q['y']), '?') for q in pinos]
        inst = s['attr']['InstName']
        nome = inst if inst.upper().startswith(pref.upper()) else pref + inst
        partes = [nome] + nos + [s['attr'].get('Value', '')]
        if 'SpiceLine' in s['attr']:
            partes.append(s['attr']['SpiceLine'])
        linhas.append(' '.join(x for x in partes if x != ''))
    return linhas


def normal(t):
    return ' '.join(t.split())


if __name__ == '__main__':
    erros = 0
    for cir in sorted(glob.glob(os.path.join(PASTA, '[0-9][0-9]_*.cir'))):
        asc = cir[:-4] + '.asc'
        n = gera(cir, asc)
        _, _, _, els = le_cir(cir)
        a = [normal(x) for x in netlist_do_asc(asc)]
        b = [normal(x) for x in els]
        dif = [(x, y) for x, y in zip(a, b) if x != y]
        if len(a) != len(b) or dif:
            erros += 1
            print('DIVERGE', os.path.basename(asc), len(a), len(b), dif[:3])
        else:
            print('ok', os.path.basename(asc), n, 'elementos')
    sys.exit(1 if erros else 0)
