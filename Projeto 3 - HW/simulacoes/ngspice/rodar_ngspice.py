# -*- coding: utf-8 -*-
"""Executa os netlists de simulacoes/LTspice no ngspice e grava os resultados em CSV.

Uso:  python3 rodar_ngspice.py            (todos)
      python3 rodar_ngspice.py 03 10      (apenas os ensaios indicados)

Requer ngspice 42 ou mais recente. O modo de compatibilidade LTspice/PSpice
(ngbehavior=ltpsa) e a opcao rshunt=1e12 sao acrescentados so na copia de execucao;
os arquivos .cir continuam prontos para o LTspice.
"""
import os, re, sys, subprocess, csv, tempfile, shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)                  # simulacoes/
LT = os.path.join(RAIZ, 'LTspice')
RES = os.path.join(RAIZ, 'resultados')

# Vetores gravados por ensaio
VETORES = {
    '01': ['v(norm)', 'v(pd_k)', 'v(vdark)', 'v(tia_out)', 'v(photo_adc)'],
    '02': ['v(ger)', 'v(pd_k)', 'v(tia_out)', 'v(photo_adc)'],
    '03': ['tia_out', 'photo_adc', 'pd_raw', 'pd_k'],
    '04': ['v(dac_i)', 'v(vmid_dac)', 'v(drv_i)', 'v(bias_f_i)', 'v(bias_out_i)', 'v(mon_i)'],
    '05': ['v(dac_i)', 'v(dac_q)', 'v(dac_phi)', 'v(bias_out_i)', 'v(bias_out_q)', 'v(bias_out_phi)',
           'v(mon_i)', 'v(mon_q)', 'v(mon_phi)'],
    '06': ['v(drv_i)', 'v(drv_q)', 'v(drv_phi)', 'v(bias_out_i)', 'v(bias_out_q)', 'v(bias_out_phi)'],
    '07': ['v(enable)', 'v(bias_f_i)', 'v(bias_out_i)', 'v(mon_i)'],
    '08': ['v(bias_f_i)', 'v(mon_i)', 'v(vhi)', 'v(vlo)', 'v(fault_n)'],
    '09': ['v(p11)', 'v(n11)', 'v(rail_pos)', 'v(rail_neg)', 'v(vrail)', 'v(fault_n)'],
    '10': ['v(mcu_arm)', 'v(mcu_heartbeat)', 'v(cm5_heartbeat)', 'v(wd_mcu)', 'v(wd_cm5)',
           'v(fault_latched_n)', 'v(enable)', 'v(bias_out_i)'],
    '11': ['v(ref_adc)', 'v(ref_dac)', 'v(vdark_div)', 'v(vdark)', 'v(mid_div)', 'v(vmid_dac)'],
    '12': ['v(vin_p)', 'v(int_p15)', 'v(int_n15)', 'v(p11)', 'v(n11)', 'v(vin_a_filt)', 'v(avdd5)', 'v(per_3v3)'],
    '13': ['v(v5sys)', 'v(buck_sw)', 'l200#branch'],
    '14': ['v(dac_i)', 'v(bias_out_i)', 'v(potencia_optica)', 'v(tia_out)', 'v(photo_adc)'],
    '15': ['v(mcu_arm)', 'v(fault_n)', 'v(fault_latched_n)', 'v(wd_mcu)', 'v(wd_cm5)', 'v(enable)',
           'v(bias_out_i)', 'v(relays_closed_n)'],
}
AC = {'03'}

OPC_TRAN = '.options rshunt=1e12 reltol=1e-3 method=gear'
OPC_AC = '.options rshunt=1e12 reltol=1e-5 abstol=1e-12 vntol=1e-6 itl1=300 method=gear'

def deck(texto, sel=None, saida='out.txt', vetores=(), ac=False):
    t = re.sub(r'(?im)^\.options .*$', OPC_AC if ac else OPC_TRAN, texto)
    t = re.sub(r'(?im)^\.step .*$', '', t)
    t = re.sub(r'(?im)^\.end\s*$', '', t)
    if sel is not None:
        t += f'\n.param SEL={sel}\n'
    if vetores and vetores[0] in ('tia_out',):
        cols = ' '.join(f'real({v}) imag({v})' for v in vetores)
    else:
        cols = ' '.join(vetores)
    t += f"""
.control
set wr_singlescale
set wr_vecnames
run
wrdata {saida} {cols}
.endc
.end
"""
    return t

def executar(cod):
    nome = [f for f in sorted(os.listdir(LT)) if f.startswith(cod + '_') and f.endswith('.cir')][0]
    texto = open(os.path.join(LT, nome), encoding='ascii').read()
    passos = [None]
    m = re.search(r'(?im)^\.step param SEL list (.+)$', texto)
    if m:
        passos = [int(x) for x in m.group(1).split()]
    os.makedirs(RES, exist_ok=True)
    medidas = []
    for sel in passos:
        sufixo = '' if sel is None else f'_SEL{sel}'
        base = os.path.splitext(nome)[0] + sufixo
        with tempfile.TemporaryDirectory() as tmp:
            # o deck precisa ficar em simulacoes/LTspice para os .include relativos
            dk = os.path.join(LT, f'_run_{base}.cir')
            out = os.path.join(tmp, 'out.txt')
            open(dk, 'w').write(deck(texto, sel, out, VETORES[cod], ac=cod in AC))
            open(os.path.join(LT, '.spiceinit'), 'w').write('set ngbehavior=ltpsa\n')
            try:
                r = subprocess.run(['ngspice', '-b', dk], cwd=LT, capture_output=True, text=True, timeout=1800)
            finally:
                os.remove(dk)
                os.remove(os.path.join(LT, '.spiceinit'))
            log = r.stdout + r.stderr
            for linha in log.splitlines():
                mm = re.match(r'^\s*([a-z_0-9]+)\s*=\s*([-+0-9.eE]+)', linha)
                if mm and mm.group(1) in ('media_tia', 'vpp_tia', 'vpp_filtro'):
                    item = (base, mm.group(1).upper(), float(mm.group(2)))
                    if not any(x[:2] == item[:2] for x in medidas):
                        medidas.append(item)
            if not os.path.exists(out):
                print(log[-3000:])
                raise SystemExit(f'falhou: {base}')
            linhas = open(out).read().split('\n')
            cab = linhas[0].split()
            dados = [l.split() for l in linhas[1:] if l.strip()]
        if cod in AC:
            i = cab.index('real(tia_out)'); j = cab.index('real(photo_adc)')
            r0 = float(dados[0][j]) / float(dados[0][i])
            if abs(r0 - 1) > 0.01:
                raise SystemExit(f'ponto de operacao incorreto em {base}: PHOTO_ADC/TIA_OUT = {r0:.4f} em 1 Hz')
        with open(os.path.join(RES, base + '.csv'), 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(cab)
            w.writerows(dados)
        print(f'{base}: {len(dados)} pontos, colunas {cab}')
    if medidas:
        with open(os.path.join(RES, os.path.splitext(nome)[0] + '_medidas.csv'), 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['caso', 'medida', 'valor'])
            w.writerows(medidas)
        for m in medidas:
            print('  ', m)

if __name__ == '__main__':
    alvos = sys.argv[1:] or sorted(VETORES)
    for c in alvos:
        executar(c)
