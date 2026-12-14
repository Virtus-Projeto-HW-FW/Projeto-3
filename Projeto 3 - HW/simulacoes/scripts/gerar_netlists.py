# -*- coding: utf-8 -*-
"""Gera os netlists LTspice (.cir) da V2.0 a partir dos valores dos esquematicos.

Valores conferidos em hardware/altium (Conectividade_pinos.csv e BOM_PCB.csv, V2.7).
Os arquivos ficam em ASCII, como na V1.1, para abrir sem problemas de codificacao.
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'LTspice')

HDR = """* Projeto CM5 V2.0 (revisao de projeto V2.7), entrada de 12 V no borne J200.
.include "../modelos/OPA380_TI.lib"
.include "../modelos/OPAx197_TI.lib"
.include "../modelos/funcionais.lib"
.options reltol=1e-5 abstol=1e-12 vntol=1e-6 itl1=300 method=gear
.temp 27
"""

def alim(vp='11', vn='-11', vrefa='2.5', vrefd='2.5'):
    return f"""V5 AVDD5 0 5
V33 MCU_3V3 0 3.3
VP P11 0 {vp}
VN N11 0 {vn}
VSYS V5SYS 0 5.0714932127
VREFA REF_ADC_RAW 0 {vrefa}
R400 REF_ADC_RAW REF_ADC 1m
C400 REF_ADC 0 1u
C401 REF_ADC 0 100n
VREFD REF_DAC 0 {vrefd}
C603 REF_DAC 0 150n
"""

def tia(jp='step', opa='OPA380', opb='OPAx197'):
    """TIA (U500), VDARK (U501), Sallen-Key (U502) e RC do ADC. JP500 seleciona o ganho."""
    if jp == 'step':
        j = """* JP500: SEL=1 -> pinos 1-2 (47 kohm // 470 pF); SEL=2 -> 3-4 (220 kohm // 100 pF); SEL=3 -> 5-6 (1 Mohm // 22 pF)
RJP12 FB_LOW TIA_OUT {if(SEL==1,10m,1T)}
RJP34 FB_NOM TIA_OUT {if(SEL==2,10m,1T)}
RJP56 FB_HIGH TIA_OUT {if(SEL==3,10m,1T)}
"""
    else:  # posicao fixa 3-4 (220 kohm)
        j = """* JP500 em 3-4: ganho nominal de 220 kohm. As outras redes ficam abertas.
RJP12 FB_LOW TIA_OUT 1T
RJP34 FB_NOM TIA_OUT 10m
RJP56 FB_HIGH TIA_OUT 1T
"""
    return f"""R506 PD_RAW PD_K 1k
C510 PD_RAW 0 15p
R507 PD_K FB_LOW 47.0k
C508 PD_K FB_LOW 470p
R500 PD_K FB_NOM 220k
C500 PD_K FB_NOM 100p
R508 PD_K FB_HIGH 1.00Meg
C509 PD_K FB_HIGH 22p
{j}C501 AVDD5 0 100n
R501 REF_ADC VDARK_DIV 90.9k
R502 VDARK_DIV 0 10.0k
C502 VDARK_DIV 0 1u
C503 AVDD5 0 100n
XU501 VDARK_DIV VDARK AVDD5 0 VDARK {opb}
XU500 VDARK PD_K AVDD5 0 TIA_OUT {opa}
R503 TIA_OUT SK_A 10.0k
R504 SK_A SK_B 10.0k
C504 SK_A SK_OUT 100n
C505 SK_B 0 47n
C506 AVDD5 0 100n
XU502 SK_B SK_OUT AVDD5 0 SK_OUT {opb}
R505 SK_OUT PHOTO_ADC 100
C507 PHOTO_ADC 0 10n
"""

def mid(op='OPAx197'):
    return f"""R602 REF_DAC MID_DIV 10.0k
R603 MID_DIV 0 10.0k
C604 MID_DIV 0 1u
C605 AVDD5 0 100n
XU601 MID_DIV VMID_DAC AVDD5 0 VMID_DAC {op}
C1100 AVDD5 0 100n
XU1100 REF_ADC REF_BUF AVDD5 0 REF_BUF {op}
"""

CH = {'I': ('7', '1110', '1111', '1112', '1110'),
      'Q': ('8', '1114', '1115', '1116', '1111'),
      'PHI': ('9', '1118', '1119', '1120', '1112')}

def canal(c, load='10k', op='OPAx197', cabo=None):
    p, ra, rb, rc, cm = CH[c]
    s = f"""R{p}00 VMID_DAC INV_{c} 10.0k
R{p}01 DRV_{c} INV_{c} 60.4k
C{p}03 DRV_{c} INV_{c} 3.3n
R{p}02 DAC_{c} NONINV_{c} 10.0k
R{p}03 NONINV_{c} 0 60.4k
C{p}04 NONINV_{c} 0 3.3n
XU{p}00 NONINV_{c} INV_{c} P11 N11 DRV_{c} {op}
C{p}01 P11 0 100n
C{p}02 N11 0 100n
R{p}04 DRV_{c} BIAS_F_{c} 22
C{p}00 BIAS_F_{c} 0 47n
SK{p}00NO BIAS_F_{c} BIAS_OUT_{c} ENABLE 0 CONTATO
BK{p}00NC CTL_NC_{c} 0 V={{3.3-V(ENABLE)}}
SK{p}00NC SAFE_R_{c} BIAS_OUT_{c} CTL_NC_{c} 0 CONTATO
R{p}05 SAFE_R_{c} 0 1k
R{p}06 BIAS_OUT_{c} 0 1Meg
RLOAD_{c} BIAS_OUT_{c} 0 {load}
R{ra} BIAS_F_{c} MON_{c} 80.6k
R{rb} REF_BUF MON_{c} 20.0k
R{rc} MON_{c} 0 26.7k
C{cm} MON_{c} 0 1n
"""
    if cabo:
        s += f"CCABO_{c} BIAS_OUT_{c} 0 {cabo}\n"
    return s

def janela():
    return """R1100 REF_BUF VHI 11.0k
R1101 VHI VLO 78.7k
R1102 VLO 0 11.0k
C1115 VHI 0 10n
C1116 VLO 0 10n
R1103 REF_BUF VRAIL 10.0k
R1104 VRAIL 0 15.0k
C1117 VRAIL 0 10n
R1006 P11 RAIL_POS 56.0k
R1007 RAIL_POS 0 10.0k
C1113 RAIL_POS 0 10n
R1008 N11 RAIL_NEG 113k
R1009 REF_BUF RAIL_NEG 10.0k
C1114 RAIL_NEG 0 10n
R1004 MCU_3V3 FAULT_N 10k
XU1101_1 VHI MON_I FAULT_N 0 CMP_OC
XU1101_2 MON_I VLO FAULT_N 0 CMP_OC
XU1101_3 VHI MON_Q FAULT_N 0 CMP_OC
XU1101_4 MON_Q VLO FAULT_N 0 CMP_OC
XU1102_1 VHI MON_PHI FAULT_N 0 CMP_OC
XU1102_2 MON_PHI VLO FAULT_N 0 CMP_OC
XU1102_3 RAIL_POS VRAIL FAULT_N 0 CMP_OC
XU1102_4 VRAIL RAIL_NEG FAULT_N 0 CMP_OC
"""

def mon_only(c):
    p, ra, rb, rc, cm = CH[c]
    return f"""R{ra} BIAS_F_{c} MON_{c} 80.6k
R{rb} REF_BUF MON_{c} 20.0k
R{rc} MON_{c} 0 26.7k
C{cm} MON_{c} 0 1n
"""

def pwl_steps(levels, t0=0.125, dt=0.025):
    """Patamares: nivel 0 ate t0; nivel k de t0+dt*(k-1) ate t0+dt*k."""
    pts = [(0, levels[0]), (t0 - 1e-5, levels[0])]
    for k, v in enumerate(levels[1:], start=1):
        ts = t0 + dt * (k - 1)
        pts += [(ts, v), (ts + dt - 1e-5, v)]
    pts.append((t0 + dt * (len(levels) - 1), levels[-1]))
    return 'PWL(' + ' '.join(f'{t:.5g} {v:.6g}' for t, v in pts) + ')', t0 + dt * (len(levels) - 1)

def g(v):
    return f'{v:.12g}'

GAIN = 60.4 / 10.0          # ganho do driver
DAC_M25 = 1.25 - 2.5 / GAIN  # DAC para -2,5 V no driver
DAC_P25 = 1.25 + 2.5 / GAIN
TOM = 0.02 / GAIN            # 20 mV de pico no driver

files = {}

# 01 ---------------------------------------------------------------------
lv = [k * 0.04 for k in range(26)]
pw, tend = pwl_steps(lv)
files['01_TIA_curva_estatica.cir'] = f"""TIA: curva estatica por patamares de corrente nos tres ganhos de JP500
* Fotodiodo representado por corrente ideal em J500 (PD_RAW); capacidade e fuga do detector nao modeladas.
* R506 (1 kohm) e C510 (15 pF) formam o filtro de RF da entrada.
* Patamares de 25 ms apos 100 ms de acomodacao; curva amostrada aos 90% de cada patamar. Nao e uma analise .dc.
* NORM vai de 0 a 1 em 25 patamares; IMAX e a corrente do ultimo patamar em cada ganho.
{HDR}{alim()}{tia('step')}.param IMAX={{if(SEL==1,100u,if(SEL==2,21u,4.6u))}}
VNORM NORM 0 {pw}
BIPD PD_RAW 0 I={{IMAX*V(NORM)}}
.step param SEL list 1 2 3
.tran 100u {g(tend)} 0 100u
.end
"""

# 02 ---------------------------------------------------------------------
files['02_TIA_bancada_17Hz.cir'] = f"""TIA e filtro: ensaio com gerador e resistor externo (17 Hz)
* Gerador de funcoes com resistor externo de 100 kohm ligado a J500; JP500 em 3-4 (220 kohm).
* Fontes estabilizadas e ADC de alta impedancia; nao simula SPI nem amostragem interna.
{HDR}{alim()}{tia('fixo')}VGER GER 0 SINE(0 0.1 17)
REXT GER PD_RAW 100k
.tran 100u 300m 0 100u
.meas tran MEDIA_TIA AVG V(TIA_OUT) FROM=0.1 TO=0.2764705882
.meas tran VPP_TIA PP V(TIA_OUT) FROM=0.1 TO=0.2764705882
.meas tran VPP_FILTRO PP V(PHOTO_ADC) FROM=0.1 TO=0.2764705882
.end
"""

# 03 ---------------------------------------------------------------------
files['03_TIA_filtro_AC.cir'] = f"""TIA e filtro: resposta em frequencia nos tres ganhos de JP500
* Analise de pequeno sinal em torno de 2 uA; sem parasitas de PCB, cabo ou fotodiodo.
* A faixa vai ate 100 MHz para mostrar o polo de R506 com C510 (cerca de 10,6 MHz).
{HDR}{alim()}{tia('step')}IPD PD_RAW 0 DC 2u AC 1u
.step param SEL list 1 2 3
.ac dec 100 1 100Meg
.end
"""

# 04 ---------------------------------------------------------------------
lv = [round(0.05 * k, 4) for k in range(51)]
pw, tend = pwl_steps(lv)
files['04_BIAS_I_curva_estatica.cir'] = f"""Canal I: curva estatica por patamares de DAC
* DAC substituido por fonte analogica ideal; contato de rele funcional; carga externa de 10 kohm.
* Patamares de 25 ms apos 100 ms de acomodacao; curva amostrada aos 90% de cada patamar. Nao e uma analise .dc.
{HDR}{alim()}{mid()}{canal('I')}VDAC DAC_I 0 {pw}
VEN ENABLE 0 3.3
.tran 100u {g(tend)} 0 100u
.end
"""

# 05 ---------------------------------------------------------------------
files['05_BIAS_tres_canais.cir'] = f"""Tres canais: I, Q e PHI com pequeno tom de 17 Hz
* DAC e contatos funcionais; os valores de comando nao sao limites autorizados para o MZM fisico.
* I = -2,5 V, Q = 0 V e PHI = +2,5 V no driver, cada um com tom de 20 mV de pico.
{HDR}{alim()}{mid()}VEN ENABLE 0 3.3
{canal('I')}VDAC_I DAC_I 0 SINE({g(DAC_M25)} {g(TOM)} 17)
{canal('Q')}VDAC_Q DAC_Q 0 SINE(1.25 {g(TOM)} 17)
{canal('PHI')}VDAC_PHI DAC_PHI 0 SINE({g(DAC_P25)} {g(TOM)} 17)
.tran 100u 300m 0 100u
.end
"""

# 06 ---------------------------------------------------------------------
files['06_BIAS_comparacao_cargas.cir'] = f"""Efeito da carga: sem carga externa, 10 kohm e 50 ohm
* I = sem carga externa; Q = 10 kohm; PHI = 50 ohm. Todos incluem 1 Mohm e a rede de monitoramento.
* Degrau do DAC de 1,25 V para o codigo de -2,5 V no driver aos 5 ms.
{HDR}{alim()}{mid()}VEN ENABLE 0 3.3
{canal('I', load='1e12')}VDAC_I DAC_I 0 PWL(0 1.25 5m 1.25 5.01m {g(DAC_M25)})
{canal('Q', load='10k')}VDAC_Q DAC_Q 0 PWL(0 1.25 5m 1.25 5.01m {g(DAC_M25)})
{canal('PHI', load='50')}VDAC_PHI DAC_PHI 0 PWL(0 1.25 5m 1.25 5.01m {g(DAC_M25)})
.tran 10u 30m 0 10u
.end
"""

# 07 ---------------------------------------------------------------------
files['07_BIAS_desarme.cir'] = f"""Canal I: abertura do rele e caminho de repouso
* Contatos ideais com Ron = 0,1 ohm; sem atraso mecanico nem rebote.
* CCABO_I representa cerca de 1 m de cabo coaxial (100 pF) entre J700 e a carga.
{HDR}{alim()}{mid()}{canal('I', cabo='100p')}VDAC DAC_I 0 {g(DAC_M25)}
VEN ENABLE 0 PWL(0 3.3 100m 3.3 100.001m 0)
.tran 20u 150m 0 20u
.end
"""

# 08 ---------------------------------------------------------------------
files['08_Protecao_janela_DC.cir'] = f"""Comparadores: janela de BIAS dos tres canais
* LM339B representado por comparador ideal com coletor aberto; offset, atraso e histerese nao modelados.
* U1100 ideal neste teste logico; rede resistiva preservada. Os filtros de 10 nF nao afetam a analise DC.
{HDR}{alim()}C1100 AVDD5 0 100n
E_REFBUF REF_BUF 0 REF_ADC 0 1
{mon_only('I')}{mon_only('Q')}{mon_only('PHI')}{janela()}VBI BIAS_F_I 0 0
VBQ BIAS_F_Q 0 0
VBP BIAS_F_PHI 0 0
.dc VBI -9 9 0.005
.end
"""

# 09 ---------------------------------------------------------------------
files['09_Protecao_alimentacoes.cir'] = f"""Comparadores: perda das alimentacoes analogicas
* Quedas impostas por fontes PWL; nao representam a dinamica fisica dos reguladores.
* +11VA e supervisionada por R1006/R1007; -11VA por R1008/R1009; ambas contra VRAIL = 1,5 V.
{HDR}{alim(vp='PWL(0 11 50m 11 80m 8 110m 11 200m 11)', vn='PWL(0 -11 120m -11 150m -8 180m -11 200m -11)')}C1100 AVDD5 0 100n
E_REFBUF REF_BUF 0 REF_ADC 0 1
{mon_only('I')}{mon_only('Q')}{mon_only('PHI')}{janela()}VBI BIAS_F_I 0 0
VBQ BIAS_F_Q 0 0
VBP BIAS_F_PHI 0 0
.tran 50u 200m 0 50u
.end
"""

# 10 ---------------------------------------------------------------------
hbc = 'PWL(0 0 ' + ' '.join(f'{t}m 0 {t}.001m 3.3 {t+10}m 3.3 {t+10}.001m 0' for t in range(100, 500, 100)) + ' 500m 0 500.001m 3.3)'
files['10_Watchdog_heartbeat.cir'] = f"""Watchdog: perda de bordas com heartbeat do CM5 travado em nivel alto
* Modelo funcional do CD74HCT123 (U1000), da trava U1002 e da porta AND U1001.
* tW nominal = 0,45 x 330 kohm x 3,3 uF = 0,49 s. Nao executa firmware nem valida tolerancias.
* Transicoes suavizadas apenas para convergencia; nao sao atrasos de datasheet.
{HDR}{alim()}{mid()}{canal('I')}VHBM MCU_HEARTBEAT 0 PULSE(0 3.3 100m 1u 1u 10m 100m)
VHBC CM5_HEARTBEAT 0 {hbc}
VARM MCU_ARM 0 PWL(0 0 50m 0 50.001m 3.3)
VFAULT FAULT_N 0 3.3
XWD_MCU MCU_HEARTBEAT MCU_ARM WD_MCU 0 MONO_FUNC RX=330k CX=3.3u
XWD_CM5 CM5_HEARTBEAT MCU_ARM WD_CM5 0 MONO_FUNC RX=330k CX=3.3u
XU1002 MCU_ARM FAULT_N FAULT_LATCHED_N 0 LATCH_FUNC
BEN ENABLE 0 V={{3.3*(1+tanh((V(WD_MCU)-2)/0.02))*(1+tanh((V(WD_CM5)-2)/0.02))*(1+tanh((V(FAULT_LATCHED_N)-1.65)/0.02))/8}}
VDAC DAC_I 0 {g(DAC_M25)}
.tran 100u 1.2 0 100u
.end
"""

# 11 ---------------------------------------------------------------------
files['11_Referencias_degrau.cir'] = f"""Referencias: resposta dos divisores e buffers a degrau
* Referencias ideais com degraus impostos; nao valida partida, ruido ou estabilidade do ADR431 e do DAC80504.
* Degraus de 2,5 V para 2,4 V aos 100 ms e de volta aos 130 ms, depois da acomodacao inicial.
{HDR}{alim(vrefa='PWL(0 2.5 100m 2.5 100.01m 2.4 130m 2.4 130.01m 2.5)', vrefd='PWL(0 2.5 100m 2.5 100.01m 2.4 130m 2.4 130.01m 2.5)')}R602 REF_DAC MID_DIV 10.0k
R603 MID_DIV 0 10.0k
C604 MID_DIV 0 1u
C605 AVDD5 0 100n
XU601 MID_DIV VMID_DAC AVDD5 0 VMID_DAC OPAx197
R501 REF_ADC VDARK_DIV 90.9k
R502 VDARK_DIV 0 10.0k
C502 VDARK_DIV 0 1u
C503 AVDD5 0 100n
XU501 VDARK_DIV VDARK AVDD5 0 VDARK OPAx197
.tran 20u 170m 0 20u
.end
"""

# 12 ---------------------------------------------------------------------
files['12_Alimentacoes_modelo_funcional.cir'] = f"""Alimentacoes: regime estatico a partir da entrada de 12 V
* Reguladores e TMR funcionais; Iadj=0, sem limites de corrente, perdas internas, estabilidade, ruido ou temperatura.
* Resistencias de passagem, quedas minimas e cargas sao hipoteses do modelo, indicadas abaixo.
* D201 (SMBJ13A) nao esta modelado: comeca a conduzir perto de 14,4 V e limita a faixa util de entrada.
* Projeto CM5 V2.0 (revisao de projeto V2.7), entrada de 12 V no borne J200.
.temp 27
VEXT EXT_P12 0 12
* F200 + Q200 (P-MOSFET contra inversao): 30 mohm no total
RPATH EXT_P12 VIN_P 0.03
C200 VIN_P 0 10u
C201 VIN_P 0 10u
* F220 + U220 (TMR 3-1223): +/-15 V para entrada a partir de 9 V; rampa linear abaixo disso
RF220 VIN_P VIN_DC 0.05
C220 VIN_DC 0 10u
BTMRP TMRP 0 V={{15*min(max(V(VIN_DC)/9,0),1)}}
RTMRP TMRP INT_P15 0.5
BTMRN TMRN 0 V={{-15*min(max(V(VIN_DC)/9,0),1)}}
RTMRN TMRN INT_N15 0.5
C210 INT_P15 0 10u
C222 0 INT_N15 10u
* F201 (250 mA) no ramo negativo
RF201 INT_N15 VIN_N 0.7
C212 VIN_N 0 10u
* U210 LM317 e U211 LM337: queda minima de 2 V
B317 POS_INT 0 V={{min(max(V(INT_P15)-2,0),max(1.25+V(ADJ_POS),0))}}
R317 POS_INT REG_P11 0.05
R210 REG_P11 ADJ_POS 120
R211 ADJ_POS 0 931
C211 REG_P11 0 10u
R214 REG_P11 P11 1m
B337 NEG_INT 0 V={{max(min(V(VIN_N)+2,0),min(V(ADJ_NEG)-1.25,0))}}
R337 NEG_INT REG_N11 0.05
R212 REG_N11 ADJ_NEG 120
R213 ADJ_NEG 0 931
C213 0 REG_N11 10u
R215 REG_N11 N11 1m
* U212 LT1763-5 alimentado por VIN_P atraves de FB210: queda minima de 0,3 V
RFB210 VIN_P VIN_A_FILT 0.15
C214 VIN_A_FILT 0 10u
B1763 LDO_INT 0 V={{min(max(V(VIN_A_FILT)-0.3,0),5)}}
R1763 LDO_INT REG_A5 0.05
C215 REG_A5 0 10u
R216 REG_A5 AVDD5 1m
C217 AVDD5 0 1u
* U213 TLV75533 alimentado por AVDD5: queda minima de 0,25 V
B755 LDO3_INT 0 V={{min(max(V(AVDD5)-0.25,0),3.3)}}
R755 LDO3_INT PER_3V3 0.05
C218 PER_3V3 0 1u
* Cargas representativas
ILPOS P11 0 20m
ILNEG 0 N11 20m
IL5 AVDD5 0 30m
IL3 PER_3V3 0 15m
.dc VEXT 6 15 0.05
.end
"""

# 13 ---------------------------------------------------------------------
files['13_Buck_PWM_potencia.cir'] = f"""Buck: estagio de potencia com PWM fixo a partir de 12 V
* Modelo didatico em malha aberta; nao e macromodelo do AP64501 e nao valida compensacao R204/C208/C209, partida ou EMI.
* Frequencia de 570 kHz e resistencias das chaves adotadas como hipoteses; L200 = XAL7070-682 (6,8 uH, DCR tipica 17,8 mohm).
* C205 a C207 com valor nominal; a reducao de capacitancia com a tensao continua nao esta modelada.
* Projeto CM5 V2.0 (revisao de projeto V2.7), entrada de 12 V no borne J200.
.temp 27
VEXT VIN_P 0 12
.param FSW=570k D=0.8*(1+118k/22.1k)/12
VPWM PWM 0 PULSE(0 1 0 2n 2n {{D/FSW}} {{1/FSW}})
BLOW PWM_N 0 V={{1-V(PWM)}}
SHS VIN_P BUCK_SW PWM 0 HS
SLS BUCK_SW 0 PWM_N 0 LS
.model HS SW(Ron=0.045 Roff=1e9 Vt=0.5 Vh=0)
.model LS SW(Ron=0.020 Roff=1e9 Vt=0.5 Vh=0)
L200 BUCK_SW L_OUT 6.8u IC=1
RL_DCR L_OUT V5SYS 0.0178
RESR V5SYS COUT 0.01
C205 COUT 0 22u IC=5.071493
C206 COUT 0 22u IC=5.071493
C207 COUT 0 22u IC=5.071493
R202 V5SYS BUCK_FB 118k
R203 BUCK_FB 0 22.1k
ILOAD V5SYS 0 PWL(0 1 1m 1 1.001m 2)
.tran 20n 2m 0 20n uic
.end
"""

# 14 ---------------------------------------------------------------------
lv = [round(0.5 + 0.025 * k, 4) for k in range(61)]
pw, tend = pwl_steps(lv)
files['14_MZM_malha_aberta.cir'] = f"""MZM ideal: cadeia funcional BIAS - potencia optica - fotocorrente - TIA
* MZM hipotetico: Vpi = 4 V, Pin = 1 mW, derivacao de 1%, responsividade 0,8 A/W. Nao identifica o MZM da UFCG nem simula malha fechada.
* Cadeia funcional com amplificadores ideais (ganho 1e6), sem saturacao ou ruido; JP500 em 3-4 (220 kohm).
* Patamares de 25 ms apos 100 ms de acomodacao; curva amostrada aos 90% de cada patamar.
.subckt OP_FUNC P M VP VN OUT
EGAIN OUT 0 P M 1e6
.ends OP_FUNC
{HDR}{alim()}{mid(op='OP_FUNC')}{canal('I', load='1e12', op='OP_FUNC')}{tia('fixo', opa='OP_FUNC', opb='OP_FUNC')}VEN ENABLE 0 3.3
VDAC DAC_I 0 {pw}
.param VPI=4 PIN_OPT=1m TAP=0.01 RESPONS=0.8 PHI0=0
BOPT POTENCIA_OPTICA 0 V={{PIN_OPT*0.5*(1+cos(3.141592653589793*V(BIAS_OUT_I)/VPI+PHI0))}}
BPD PD_RAW 0 I={{RESPONS*TAP*V(POTENCIA_OPTICA)}}
.tran 100u {g(tend)} 0 100u
.end
"""

# 15 ---------------------------------------------------------------------
files['15_Trava_de_falha_rearme.cir'] = f"""Trava de falha (U1002) e novo armamento pelo RP2040
* FAULT_N cai por 20 ms aos 300 ms; a saida so volta depois de uma nova borda de subida de MCU_ARM.
* MCU_ARM baixo tambem zera os monoestaveis (ARM_WD); eles voltam no proximo pulso de heartbeat.
* RELAYS_CLOSED_N representa a cadeia de contatos NA dos tres reles com pull-up de 10 kohm (R306).
* Modelos funcionais; nao executa firmware.
{HDR}{alim()}{mid()}{canal('I')}VHBM MCU_HEARTBEAT 0 PULSE(0 3.3 20m 1u 1u 10m 100m)
VHBC CM5_HEARTBEAT 0 PULSE(0 3.3 70m 1u 1u 10m 100m)
VARM MCU_ARM 0 PWL(0 0 50m 0 50.001m 3.3 600m 3.3 600.001m 0 650m 0 650.001m 3.3)
VFAULT FAULT_N 0 PWL(0 3.3 300m 3.3 300.001m 0 320m 0 320.001m 3.3)
XWD_MCU MCU_HEARTBEAT MCU_ARM WD_MCU 0 MONO_FUNC RX=330k CX=3.3u
XWD_CM5 CM5_HEARTBEAT MCU_ARM WD_CM5 0 MONO_FUNC RX=330k CX=3.3u
XU1002 MCU_ARM FAULT_N FAULT_LATCHED_N 0 LATCH_FUNC
BEN ENABLE 0 V={{3.3*(1+tanh((V(WD_MCU)-2)/0.02))*(1+tanh((V(WD_CM5)-2)/0.02))*(1+tanh((V(FAULT_LATCHED_N)-1.65)/0.02))/8}}
R306 MCU_3V3 RELAYS_CLOSED_N 10k
SREL RELAYS_CLOSED_N 0 ENABLE 0 CONTATO
VDAC DAC_I 0 {g(DAC_M25)}
.tran 100u 1.0 0 100u
.end
"""

os.makedirs(OUT, exist_ok=True)
for name, txt in files.items():
    with open(os.path.join(OUT, name), 'w', encoding='ascii', newline='\n') as f:
        f.write(txt)
print('\n'.join(sorted(files)))
print('DAC -2.5 V =', g(DAC_M25), ' +2.5 V =', g(DAC_P25), ' tom =', g(TOM))
