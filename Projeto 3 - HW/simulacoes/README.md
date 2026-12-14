# Simulações da V2.0

As quinze simulações desta pasta usam os valores da placa V2.0 (revisão de projeto V2.7, entrada de 12 V). Nos netlists, ENABLE representa o sinal RELAY_EN da placa, e P11/N11 representam +11VA/−11VA. Os resultados e a análise estão no [relatório de simulações](../docs/relatorios/PDF/Relatorio_LTspice_CM5_RP2040_MZM.pdf).

## Como usar

- **LTspice:** abra o arquivo `.cir` desejado em `LTspice/` e execute Run. Os arquivos `.asc` são desenhos dos mesmos circuitos: cada pino recebe um rótulo de rede, e rótulos iguais unem redes. Os símbolos `CV_*.asy` ficam na mesma pasta.
- **ngspice (42 ou mais recente):** dentro desta pasta, rode `python3 ngspice/rodar_ngspice.py` para todos os casos ou `python3 ngspice/rodar_ngspice.py 03 10` para casos escolhidos. O script acrescenta as opções de convergência só na cópia de execução e grava os resultados em `resultados/`.
- **Gráficos:** `python3 scripts/graficos.py` refaz as figuras de `graficos/` a partir dos CSV.
- **Regenerar os arquivos:** `scripts/gerar_netlists.py` escreve os `.cir` com os valores dos esquemáticos da V2.7, conferidos na BOM e na conectividade dos pinos, e `scripts/gerar_asc.py` escreve os `.asc` e confere, para cada caso, que o netlist do desenho é igual ao `.cir`.

## Casos

| Caso | Circuito | Redes principais | Resultado da V2.0 |
| --- | --- | --- | --- |
| 01 | TIA com corrente em patamares, nos três ganhos de JP500 (`.step SEL`) | TIA_OUT, PHOTO_ADC | 47,0 kΩ, 220 kΩ e 1,00 MΩ; VDARK = 0,248 V |
| 02 | Entrada com senoide de 17 Hz e 100 kΩ externos | GER, TIA_OUT, PHOTO_ADC | 0,788 V de média; 0,436 Vpp |
| 03 | Resposta AC do TIA, do filtro e do filtro de RF | TIA_OUT, PHOTO_ADC, PD_RAW, PD_K | TIA −3 dB em 7,24 kHz; filtro em 240 Hz; RF em 10,6 MHz |
| 04 | Transferência do driver I | DAC_I, DRV_I, BIAS_OUT_I, MON_I | Ganho 6,04; ±7,55 V |
| 05 | Três canais com tom de 17 Hz | BIAS_OUT_I/Q/PHI, MON_I/Q/PHI | −2,493 V, 0,000 V e +2,494 V com 10 kΩ |
| 06 | Comparação de cargas (aberta, 10 kΩ, 50 Ω) | DRV_x, BIAS_OUT_x | Razões 0,9996, 0,9974 e 0,693 |
| 07 | Desarme do relé | ENABLE, BIAS_F_I, BIAS_OUT_I | Saída a 0 V; driver mantém −2,5 V |
| 08 | Janela de proteção (DC) | MON_I, VHI, VLO, FAULT_N | BIAS_F entre −7,88 V e +7,85 V |
| 09 | Supervisão das fontes de ±11 V | P11, N11, RAIL_POS, RAIL_NEG, FAULT_N | Falha em +9,89 V e −9,79 V |
| 10 | Watchdog com heartbeat do CM5 parado | CM5_HEARTBEAT, WD_CM5, ENABLE | Desarme 0,48 s após a última borda |
| 11 | Referências após um degrau | VDARK, VMID_DAC | τ ≈ 8,5 ms e 5,0 ms |
| 12 | Alimentações a partir de 12 V (modelo funcional) | INT_P15, P11, N11, AVDD5, PER_3V3 | ±10,93 V; 5,00 V; 3,30 V |
| 13 | Estágio buck com PWM fixo | V5SYS, BUCK_SW, I(L200) | 5,03 V e 14,8 mVpp a 1 A |
| 14 | Cadeia com um MZM ideal | BIAS_OUT_I, POTENCIA_OPTICA, PHOTO_ADC | PHOTO_ADC de 0,25 V a 2,01 V |
| 15 | Trava de falha e novo armamento (novo na V2.0) | FAULT_N, FAULT_LATCHED_N, MCU_ARM, ENABLE, RELAYS_CLOSED_N | Saída só volta após o rearme |

## Modelos

Os amplificadores usam os macromodelos da Texas Instruments em `modelos/` (OPA380 e OPAx197). DAC, referências, relés, comparadores, watchdog, trava de falha e reguladores usam os modelos funcionais de `modelos/funcionais.lib`, escritos para estes ensaios. O buck é um estágio de potência com PWM fixo, sem a malha do AP64501, e o caso 14 usa um MZM didático. As origens e condições de uso estão em [modelos/ORIGEM_E_CONDICOES.txt](modelos/ORIGEM_E_CONDICOES.txt).

## Pastas

- `LTspice/`: netlists `.cir`, desenhos `.asc` e símbolos `.asy`.
- `modelos/`: macromodelos da TI e modelos funcionais.
- `ngspice/`: script que executa os casos em lote.
- `resultados/`: formas de onda e medidas em CSV da execução de 13/12/2026 no ngspice 42.
- `graficos/`: figuras usadas no relatório de simulações.
- `scripts/`: geração dos netlists, dos desenhos e dos gráficos.
