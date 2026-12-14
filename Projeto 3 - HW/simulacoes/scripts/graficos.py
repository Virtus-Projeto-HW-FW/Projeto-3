# -*- coding: utf-8 -*-
"""Graficos das simulacoes da V2.0 (ngspice), no estilo dos relatorios da V1.1."""
import csv, os, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
R = os.path.join(BASE, 'resultados') + os.sep
OUT = os.path.join(BASE, 'graficos') + os.sep
os.makedirs(OUT, exist_ok=True)

TEAL, ORANGE, PURPLE, BLUE, MAG, GRAY, GREEN, RED, NAVY = (
    '#127F7A', '#D97716', '#7E4E9E', '#2A6FAB', '#A43A7E', '#546E7A', '#1A8E55', '#C0392B', '#12355B')
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.titlesize': 11, 'axes.titleweight': 'bold',
    'axes.titlecolor': NAVY, 'axes.labelsize': 10, 'axes.grid': True, 'grid.color': '#DDE3E8',
    'grid.linewidth': 0.7, 'axes.edgecolor': '#55606A', 'axes.spines.top': False, 'axes.spines.right': False,
    'legend.fontsize': 8.5, 'legend.frameon': True, 'legend.framealpha': 0.9, 'figure.dpi': 100,
    'savefig.dpi': 200, 'savefig.bbox': 'tight', 'lines.linewidth': 1.6})

from matplotlib.ticker import FuncFormatter

def br(x, nd=3, sinal=False):
    t = f'{x:+.{nd}f}' if sinal else f'{x:.{nd}f}'
    return t.replace('.', ',').replace('-', '−')

def _fmt(v, pos=None):
    if abs(v) < 1e-12:
        return '0'
    t = f'{v:.6g}'
    return t.replace('.', ',').replace('-', '−')

_old_subplots = plt.subplots
def _subplots(*a, **k):
    fig, axs = _old_subplots(*a, **k)
    for ax in np.atleast_1d(axs).ravel():
        if ax.get_xscale() == 'linear':
            ax.xaxis.set_major_formatter(FuncFormatter(_fmt))
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt))
    return fig, axs
plt.subplots = _subplots

def load(n):
    rows = list(csv.reader(open(R + n + '.csv')))
    h = rows[0]
    d = np.array([[float(x) for x in r] for r in rows[1:]])
    return {k: d[:, i] for i, k in enumerate(h)}

def amostra(D, nome, ts):
    return np.array([np.interp(x, D['time'], D[nome]) for x in ts])

def salvar(fig, nome):
    fig.savefig(OUT + nome)
    plt.close(fig)
    print('ok', nome)

# 01 ----------------------------------------------------------------------
fig, axs = plt.subplots(1, 3, figsize=(12, 3.9))
for ax, s, rf, imax, rot in zip(axs, (1, 2, 3), (47e3, 220e3, 1e6), (100e-6, 21e-6, 4.6e-6),
                                 ('JP500 1-2 · 47 kΩ', 'JP500 3-4 · 220 kΩ', 'JP500 5-6 · 1 MΩ')):
    D = load(f'01_TIA_curva_estatica_SEL{s}')
    ts = [0.1] + [0.125 + 0.025 * (k - 1) + 0.0225 for k in range(1, 26)]
    I = amostra(D, 'v(norm)', ts) * imax * 1e6
    ax.plot(I, amostra(D, 'v(tia_out)', ts), 'o-', color=TEAL, ms=3.5, label='TIA_OUT · TP500')
    ax.plot(I, amostra(D, 'v(photo_adc)', ts), 's--', color=ORANGE, ms=3, lw=1.2, label='PHOTO_ADC · TP501')
    ax.axhline(2.6, color=RED, lw=1, ls=':')
    ilim = (2.6 - 0.2478) / rf * 1e6
    ax.axvline(ilim, color=RED, lw=1, ls=':')
    ax.text(ilim, 0.35, f' {br(ilim, 2)} µA', color=RED, fontsize=8)
    ax.text(I.max() * 0.02, 2.68, 'limite operacional do ADC (2,6 V)', color=RED, fontsize=7.5)
    ax.set_title(rot)
    ax.set_xlabel('Corrente do fotodiodo (µA)')
    ax.set_ylim(0, 5)
axs[0].set_ylabel('Tensão (V)')
axs[0].legend(loc='lower right')
salvar(fig, 'S01_TIA_curva_estatica.png')

# 02 ----------------------------------------------------------------------
D = load('02_TIA_bancada_17Hz')
t = D['time'] * 1e3
m = (t >= 100) & (t <= 100 + 3000 / 17)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True, gridspec_kw={'height_ratios': [1, 1.4]})
a1.plot(t[m] - 100, D['v(ger)'][m], color=PURPLE)
a1.set_ylabel('Gerador (V)')
a1.set_title('Gerador de 17 Hz (200 mVpp) com 100 kΩ externo em J500 · JP500 em 220 kΩ')
a2.plot(t[m] - 100, D['v(tia_out)'][m], color=ORANGE, label='CH1 · TP500 (TIA_OUT)')
a2.plot(t[m] - 100, D['v(photo_adc)'][m], '--', color=TEAL, label='CH2 · TP501 (PHOTO_ADC)')
a2.set_ylabel('Tensão (V)')
a2.set_xlabel('Tempo (ms)')
a2.legend(loc='upper right')
a2.text(2, 0.56, 'média 0,788 V · 0,436 Vpp nos dois pontos', color=NAVY, fontsize=9)
salvar(fig, 'S02_TIA_17Hz.png')

# 03 ----------------------------------------------------------------------
def acload(s):
    D = load(f'03_TIA_filtro_AC_SEL{s}')
    cx = lambda n: D[f'real({n})'] + 1j * D[f'imag({n})']
    return D['frequency'], cx

fig, ax = plt.subplots(figsize=(10, 4.4))
for s, cor, rot in ((1, BLUE, '47 kΩ'), (2, TEAL, '220 kΩ'), (3, PURPLE, '1 MΩ')):
    f, cx = acload(s)
    ax.semilogx(f, 20 * np.log10(np.abs(cx('tia_out')) / 1e-6), color=cor, label=f'TIA_OUT · {rot}')
    ax.semilogx(f, 20 * np.log10(np.abs(cx('photo_adc')) / 1e-6), '--', color=cor, lw=1.1, label=f'PHOTO_ADC · {rot}')
ax.set_xlim(1, 1e8)
ax.set_ylim(-20, 130)
ax.set_xlabel('Frequência (Hz)')
ax.set_ylabel('Transimpedância (dBΩ)')
ax.set_title('Transimpedância nos três ganhos: −3 dB em 7,24 kHz; filtro Sallen-Key com −3 dB em 240 Hz')
ax.legend(ncol=3, loc='lower left')
salvar(fig, 'S03a_TIA_transimpedancia.png')

f, cx = acload(2)
H = cx('photo_adc') / cx('tia_out')
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.0), sharex=True)
a1.semilogx(f, 20 * np.log10(np.abs(H)), color=TEAL)
a1.axvline(17, color=ORANGE, ls=':', lw=1)
a1.text(18, -45, '17 Hz', color=ORANGE, fontsize=8)
a1.axhline(-3, color=GRAY, ls=':', lw=1)
a1.set_ylabel('|PHOTO_ADC / TIA_OUT| (dB)')
a1.set_ylim(-80, 5)
a1.set_title('Filtro de entrada do ADC (U502 + R505/C507)')
a2.semilogx(f, np.unwrap(np.angle(H)) * 180 / np.pi, color=PURPLE)
a2.set_ylabel('Fase (graus)')
a2.set_xlabel('Frequência (Hz)')
a2.set_xlim(1, 1e5)
salvar(fig, 'S03b_Filtro_Sallen_Key.png')

fig, ax = plt.subplots(figsize=(10, 3.8))
for s, cor, rot in ((1, BLUE, '47 kΩ'), (2, TEAL, '220 kΩ'), (3, PURPLE, '1 MΩ')):
    f, cx = acload(s)
    w = 2 * np.pi * f
    ir = (1e-6 + 1j * w * 15e-12 * cx('pd_raw')) / 1e-6
    ax.semilogx(f, 20 * np.log10(np.abs(ir)), color=cor, label=f'JP500 · {rot}')
ax.axvline(10.6e6, color=ORANGE, ls=':', lw=1)
ax.text(11e6, -1.5, '10,6 MHz\nR506 · C510', color=ORANGE, fontsize=8)
ax.set_xlim(1e3, 1e8)
ax.set_ylim(-12, 2)
ax.set_xlabel('Frequência (Hz)')
ax.set_ylabel('I(R506) / I(fotodiodo) (dB)')
ax.set_title('Filtro de RF da entrada: parcela da corrente de J500 que chega ao TIA')
ax.legend(loc='lower left')
salvar(fig, 'S03c_Filtro_RF_C510.png')

# 04 ----------------------------------------------------------------------
D = load('04_BIAS_I_curva_estatica')
ts = [0.1] + [0.125 + 0.025 * (k - 1) + 0.0225 for k in range(1, 51)]
dac = amostra(D, 'v(dac_i)', ts)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2))
a1.plot(dac, amostra(D, 'v(drv_i)', ts), 'o-', color=TEAL, ms=3, label='DRV_I (driver)')
a1.plot(dac, amostra(D, 'v(bias_out_i)', ts), 's--', color=ORANGE, ms=2.5, lw=1.1, label='BIAS_OUT_I · TP701 (10 kΩ)')
a1.axvline(1.25, color=GRAY, ls=':', lw=1)
a1.text(1.28, -7, 'VMID = 1,25 V', color=GRAY, fontsize=8)
a1.set_xlabel('Saída do DAC, DAC_I (V)')
a1.set_ylabel('Tensão (V)')
a1.set_title('Transferência: 6,04 × (DAC − 1,25 V)')
a1.legend(loc='upper left')
bf = amostra(D, 'v(bias_f_i)', ts)
a2.plot(bf, amostra(D, 'v(mon_i)', ts), 'o-', color=PURPLE, ms=3, label='MON_I → AIN1')
a2.axhline(2.2269, color=RED, ls=':', lw=1)
a2.axhline(0.2731, color=RED, ls=':', lw=1)
a2.text(-7.6, 2.25, 'VHI = 2,227 V (+7,85 V)', color=RED, fontsize=8)
a2.text(-7.6, 0.30, 'VLO = 0,273 V (−7,88 V)', color=RED, fontsize=8)
a2.set_xlabel('BIAS_F_I (V)')
a2.set_ylabel('MON_I (V)')
a2.set_title('Monitor do canal: 1,252 V + 0,1242 × BIAS_F')
a2.legend(loc='lower right')
salvar(fig, 'S04_BIAS_I_transferencia.png')

# 05 ----------------------------------------------------------------------
D = load('05_BIAS_tres_canais')
t = D['time'] * 1e3
m = t >= 120
mp = (t >= 120) & (t <= 120 + 2000 / 17)   # dois periodos inteiros de 17 Hz
fig, axs = plt.subplots(1, 3, figsize=(12, 3.6), sharex=True)
for ax, c, cor, rot in zip(axs, ('i', 'q', 'phi'), (TEAL, BLUE, PURPLE), ('I · J700', 'Q · J800', 'PHI · J900')):
    v = D[f'v(bias_out_{c})'][m]
    vm = np.trapezoid(D[f'v(bias_out_{c})'][mp], t[mp]) / (t[mp][-1] - t[mp][0])
    ax.plot(t[m], v, color=cor)
    ax.set_title(f'{rot}: {br(vm, 3, True)} V, {br((v.max()-v.min())*1e3, 1)} mVpp')
    ax.set_xlabel('Tempo (ms)')
axs[0].set_ylabel('BIAS_OUT (V)')
salvar(fig, 'S05_BIAS_tres_canais.png')

# 06 ----------------------------------------------------------------------
D = load('06_BIAS_comparacao_cargas')
t = D['time'] * 1e3
fig, ax = plt.subplots(figsize=(10, 4.2))
for c, cor, rot in (('i', TEAL, 'sem carga externa (1 MΩ interno)'), ('q', BLUE, 'carga de 10 kΩ'), ('phi', RED, 'carga de 50 Ω')):
    v = D[f'v(bias_out_{c})']
    ax.plot(t, v, color=cor, label=f'{rot}: {br(v[t > 25].mean(), 3)} V')
ax.plot(t, D['v(drv_i)'], ':', color=GRAY, lw=1.2, label='DRV (driver): −2,500 V')
ax.set_xlabel('Tempo (ms)')
ax.set_ylabel('BIAS_OUT (V)')
ax.set_title('Degrau para −2,5 V no driver com saída de 22 Ω')
ax.legend(loc='upper right')
ax.set_xlim(0, 12)
salvar(fig, 'S06_BIAS_cargas.png')

# 07 ----------------------------------------------------------------------
D = load('07_BIAS_desarme')
t = D['time'] * 1e3
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 4.8), sharex=True, gridspec_kw={'height_ratios': [1, 2]})
a1.plot(t, D['v(enable)'], color=GREEN)
a1.set_ylabel('ENABLE (V)')
a1.set_title('Abertura do relé K700 aos 100 ms com carga de 10 kΩ e 100 pF de cabo')
a2.plot(t, D['v(bias_f_i)'], color=ORANGE, label='BIAS_F_I · TP700 (antes do relé)')
a2.plot(t, D['v(bias_out_i)'], '--', color=TEAL, label='BIAS_OUT_I · TP701 (depois do relé)')
a2.set_ylabel('Tensão (V)')
a2.set_xlabel('Tempo (ms)')
a2.legend(loc='center left')
a2.set_xlim(80, 120)
salvar(fig, 'S07_BIAS_desarme.png')

# 08 ----------------------------------------------------------------------
D = load('08_Protecao_janela_DC')
x = D['v(bias_f_i)']
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.0), sharex=True)
a1.plot(x, D['v(mon_i)'], color=PURPLE, label='MON_I')
a1.plot(x, D['v(vhi)'], ':', color=RED, label='VHI')
a1.plot(x, D['v(vlo)'], ':', color=BLUE, label='VLO')
a1.set_ylabel('Tensão (V)')
a1.legend(loc='upper left')
a1.set_title('Janela de BIAS: FAULT_N alto entre −7,88 V e +7,85 V')
a2.plot(x, D['v(fault_n)'], color=GREEN)
a2.set_ylabel('FAULT_N (V)')
a2.set_xlabel('BIAS_F_I (V)')
for xv in (-7.88, 7.845):
    a2.axvline(xv, color=GRAY, ls=':', lw=1)
salvar(fig, 'S08_Janela_BIAS.png')

# 09 ----------------------------------------------------------------------
D = load('09_Protecao_alimentacoes')
t = D['time'] * 1e3
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.0), sharex=True)
a1.plot(t, D['v(p11)'], color=RED, label='+11VA')
a1.plot(t, -D['v(n11)'], color=BLUE, label='|−11VA|')
a1.axhline(9.9, color=RED, ls=':', lw=1)
a1.axhline(9.8, color=BLUE, ls=':', lw=1)
a1.text(2, 9.95, 'limiar +9,9 V', color=RED, fontsize=8)
a1.text(2, 9.45, 'limiar −9,8 V', color=BLUE, fontsize=8)
a1.set_ylabel('Tensão (V)')
a1.legend(loc='lower right')
a1.set_title('Supervisão das fontes analógicas (U1102, entradas 3 e 4)')
a2.plot(t, D['v(fault_n)'], color=GREEN)
a2.set_ylabel('FAULT_N (V)')
a2.set_xlabel('Tempo (ms)')
salvar(fig, 'S09_Supervisao_fontes.png')

# 10 ----------------------------------------------------------------------
D = load('10_Watchdog_heartbeat')
t = D['time']
fig, axs = plt.subplots(5, 1, figsize=(10, 7.2), sharex=True)
sig = (('v(mcu_heartbeat)', 'MCU_HEARTBEAT', PURPLE), ('v(cm5_heartbeat)', 'CM5_HEARTBEAT', BLUE),
       ('v(wd_cm5)', 'WD_CM5', ORANGE), ('v(enable)', 'RELAY_EN', GREEN), ('v(bias_out_i)', 'BIAS_OUT_I', TEAL))
for ax, (k, rot, cor) in zip(axs, sig):
    ax.plot(t, D[k], color=cor, lw=1.2)
    ax.set_ylabel(rot, fontsize=8.5)
axs[0].set_title('Heartbeat do CM5 parado em nível alto após 500 ms: desarme em 983 ms (0,48 s)')
axs[1].axvline(0.5, color=GRAY, ls=':', lw=1)
axs[2].axvline(0.983, color=GRAY, ls=':', lw=1)
axs[-1].set_xlabel('Tempo (s)')
salvar(fig, 'S10_Watchdog.png')

# 11 ----------------------------------------------------------------------
D = load('11_Referencias_degrau')
t = D['time'] * 1e3
m = t >= 90
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.8))
a1.plot(t[m], D['v(ref_adc)'][m] / 10, ':', color=GRAY, label='REF_ADC / 10')
a1.plot(t[m], D['v(vdark)'][m], color=ORANGE, label='VDARK (U501)')
a1.set_title('VDARK: τ ≈ 9 ms (9,01 kΩ × 1 µF)')
a1.set_xlabel('Tempo (ms)')
a1.set_ylabel('Tensão (V)')
a1.legend(loc='lower right')
a2.plot(t[m], D['v(ref_dac)'][m] / 2, ':', color=GRAY, label='REF_DAC / 2')
a2.plot(t[m], D['v(vmid_dac)'][m], color=TEAL, label='VMID_DAC (U601)')
a2.set_title('VMID_DAC: τ ≈ 5 ms (5 kΩ × 1 µF)')
a2.set_xlabel('Tempo (ms)')
a2.legend(loc='lower right')
salvar(fig, 'S11_Referencias.png')

# 12 ----------------------------------------------------------------------
D = load('12_Alimentacoes_modelo_funcional')
x = D['v-sweep']
fig, ax = plt.subplots(figsize=(10, 4.4))
for k, rot, cor in (('v(int_p15)', '+15 V interno (TMR)', ORANGE), ('v(p11)', '+11VA', RED), ('v(avdd5)', 'AVDD5', TEAL),
                    ('v(per_3v3)', 'PER_3V3', BLUE), ('v(n11)', '−11VA', PURPLE), ('v(int_n15)', '−15 V interno (TMR)', MAG)):
    ax.plot(x, D[k], color=cor, label=rot)
ax.axvspan(9, 13, color='#E8F4EC', zorder=0)
ax.text(9.15, 13.5, 'faixa útil: 9 V (TMR 3-1223) a 13 V (trabalho de D201)', color=GREEN, fontsize=8.5)
ax.axvline(12, color=GRAY, ls=':', lw=1)
ax.set_xlabel('Tensão em J200 (V)')
ax.set_ylabel('Tensão (V)')
ax.set_title('Fontes da placa em função da entrada (modelo funcional)')
ax.legend(ncol=3, loc='lower right', fontsize=8)
salvar(fig, 'S12_Alimentacoes.png')

# 13 ----------------------------------------------------------------------
D = load('13_Buck_PWM_potencia')
t = D['time'] * 1e3
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True)
a1.plot(t, D['v(v5sys)'], color=TEAL, lw=0.8)
a1.set_ylabel('+5V_SYS (V)')
a1.set_title('Estágio buck com PWM fixo (12 V, 570 kHz, 6,8 µH): degrau de 1 A para 2 A em 1 ms')
a2.plot(t, D['l200#branch'], color=ORANGE, lw=0.6)
a2.set_ylabel('I(L200) (A)')
a2.set_xlabel('Tempo (ms)')
salvar(fig, 'S13a_Buck_degrau.png')
m = (t > 0.95) & (t < 0.95 + 5 / 570)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 4.4), sharex=True)
a1.plot((t[m] - 0.95) * 1e3, D['v(v5sys)'][m] * 1e3 - 5000, color=TEAL)
a1.set_ylabel('+5V_SYS − 5 V (mV)')
a1.set_title('Ondulação com 1 A: 15 mVpp na saída e 0,78 App no indutor')
a2.plot((t[m] - 0.95) * 1e3, D['l200#branch'][m], color=ORANGE)
a2.set_ylabel('I(L200) (A)')
a2.set_xlabel('Tempo (µs)')
salvar(fig, 'S13b_Buck_ondulacao.png')

# 14 ----------------------------------------------------------------------
D = load('14_MZM_malha_aberta')
ts = [0.1] + [0.125 + 0.025 * (k - 1) + 0.0225 for k in range(1, 61)]
b = amostra(D, 'v(bias_out_i)', ts)
fig, a1 = plt.subplots(figsize=(10, 4.2))
a1.plot(b, amostra(D, 'v(potencia_optica)', ts) * 1e3, 'o-', color=ORANGE, ms=3, label='Potência óptica (mW)')
a1.set_xlabel('BIAS_OUT_I (V)')
a1.set_ylabel('Potência óptica (mW)', color=ORANGE)
a2 = a1.twinx()
a2.plot(b, amostra(D, 'v(photo_adc)', ts), 's--', color=TEAL, ms=2.5, lw=1.1, label='PHOTO_ADC (V)')
a2.set_ylabel('PHOTO_ADC (V)', color=TEAL)
a2.spines['right'].set_visible(True)
a1.set_title('Cadeia em malha aberta com MZM ideal (Vπ = 4 V, 1 mW, derivação de 1 %, 0,8 A/W, 220 kΩ)')
for q in (-2, 2):
    a1.axvline(q, color=GRAY, ls=':', lw=1)
a1.text(2.1, 0.08, 'quadratura\n±2 V', color=GRAY, fontsize=8)
salvar(fig, 'S14_MZM_malha_aberta.png')

# 15 ----------------------------------------------------------------------
D = load('15_Trava_de_falha_rearme')
t = D['time'] * 1e3
fig, axs = plt.subplots(6, 1, figsize=(10, 7.6), sharex=True)
sig = (('v(mcu_arm)', 'MCU_ARM', PURPLE), ('v(fault_n)', 'FAULT_N', RED), ('v(fault_latched_n)', 'FAULT_LATCHED_N', ORANGE),
       ('v(enable)', 'RELAY_EN', GREEN), ('v(relays_closed_n)', 'RELAYS_CLOSED_N', BLUE), ('v(bias_out_i)', 'BIAS_OUT_I', TEAL))
for ax, (k, rot, cor) in zip(axs, sig):
    ax.plot(t, D[k], color=cor, lw=1.2)
    ax.set_ylabel(rot, fontsize=8)
axs[0].set_title('Falha de 20 ms aos 300 ms: a saída só volta após o novo armamento (650 ms) e o próximo heartbeat (720 ms)')
for xv in (300, 650):
    for ax in axs:
        ax.axvline(xv, color=GRAY, ls=':', lw=0.8)
axs[-1].set_xlabel('Tempo (ms)')
salvar(fig, 'S15_Trava_de_falha.png')
