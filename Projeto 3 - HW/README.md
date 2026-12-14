# Controlador de polarização MZM com CM5 e RP2040

**Projeto 3 · Versão V2.0 · UFCG — Departamento de Engenharia Elétrica**

Placa-base com Raspberry Pi Compute Module 5 (CM5) e Raspberry Pi Pico (RP2040) para aquisição do sinal de um fotodiodo, supervisão e geração de três tensões de polarização (**I, Q e PHI**) destinadas a um modulador Mach–Zehnder (MZM).

A V2.0 tem contorno retangular de **135 × 100 mm**, quatro camadas de cobre, montagem nas duas faces e **entrada única de 12 V** no borne J200. Ela corresponde à revisão de projeto **V2.7**, gravada na serigrafia da face inferior. Na face superior, a identificação fica junto aos logotipos, só com "CM5 / RP2040 / MZM-IQ".

![Vista 3D da placa V2.0 montada](docs/imagens/placa_v2/Placa_V2_3D_Perspectiva.png)

| Face superior | Face inferior |
| --- | --- |
| ![Face superior em 3D](docs/imagens/placa_v2/Placa_V2_3D_Top.png) | ![Face inferior em 3D](docs/imagens/placa_v2/Placa_V2_3D_Bottom.png) |

## O que mudou da V1.1 para a V2.0

- **Alimentação:** entrada de 12 V (antes 15 V), com fusível, proteção contra inversão (AO4407A) e TVS de 13 V. O TMR 3-1223 gera ±15 V internos, e os ramos de ±11 V, 5 V analógicos e 3,3 V dos periféricos ficam separados, com LEDs indicadores de +5V_SYS, ±11 V e AVDD5.
- **Fotodetecção:** entrada do fotodiodo por SMA (J500). O ganho do TIA é escolhido em JP500 entre 47 kΩ, 220 kΩ e 1 MΩ, e C510 (15 pF) filtra RF na entrada. A blindagem SH500 fica prevista, mas não é montada.
- **Saídas de BIAS:** novo ganho do driver (60,4 kΩ / 10 kΩ, ±7,55 V nominais), filtro na realimentação e saída de 22 Ω com 47 nF. Os relés agora devolvem o estado dos contatos ao RP2040.
- **Segurança:** a falha passa a ser travada por um flip-flop (U1002), os watchdogs foram reajustados e há LEDs de falha (D1002) e de saída habilitada (D1003).
- **CM5 e Pico:** o CM5 pode programar e reiniciar o Pico (ponte SWD U303 e Q300). Há UART de depuração em J105, os barramentos SPI do ADC e do DAC estão isolados por buffers com Ioff e o ADC usa um oscilador de 7,68 MHz.
- **Layout:** todas as vias com furo de 0,3 mm e anel de 0,6 mm (908 vias, 450 de GND). A janela sem cobre sob a antena do CM5 foi conferida, há áreas livres de Ø 6 mm para a fixação do CM5 e quadros de serigrafia por circuito.

O histórico completo está no [CHANGELOG](CHANGELOG.md).

## Documentação técnica

| Documento | PDF | Editável |
| --- | --- | --- |
| Relatório principal | [Ler](docs/relatorios/PDF/Relatorio_CM5_RP2040_MZM.pdf) | [DOCX](docs/relatorios/Word/Relatorio_CM5_RP2040_MZM.docx) |
| Conexões e imagens 3D | [Ler](docs/relatorios/PDF/Relatorio_Conexoes_3D.pdf) | [DOCX](docs/relatorios/Word/Relatorio_Conexoes_3D.docx) |
| Pinagem e interfaces | [Ler](docs/relatorios/PDF/Relatorio_Pinagem_CM5_RP2040_MZM.pdf) | [DOCX](docs/relatorios/Word/Relatorio_Pinagem_CM5_RP2040_MZM.docx) |
| Ensaios de bancada | [Ler](docs/relatorios/PDF/Ensaios_de_Bancada_CM5_Photonic_Bias.pdf) | [DOCX](docs/relatorios/Word/Ensaios_de_Bancada_CM5_Photonic_Bias.docx) |
| Simulações (LTspice e ngspice) | [Ler](docs/relatorios/PDF/Relatorio_LTspice_CM5_RP2040_MZM.pdf) | [DOCX](docs/relatorios/Word/Relatorio_LTspice_CM5_RP2040_MZM.docx) |
| Apresentação | [Ler](docs/relatorios/Apresentacao_Projeto3_CM5_RP2040_MZM.pdf) | [PPTX](docs/relatorios/Apresentacao_Projeto3_CM5_RP2040_MZM.pptx) |
| Guia narrado em vídeo (12 min 45 s) | [Assistir](media/CM5_V2_0_Guia_Narrado.mp4) | – |

[Desenho de fabricação e montagem (PDF)](docs/relatorios/PDF/DWF.pdf) · [Camadas de cobre e vistas 3D](docs/imagens/placa_v2)

Os relatórios e a apresentação foram reescritos para a V2.0 a partir do PcbDoc, da BOM, da conectividade dos pinos e das imagens 3D. O relatório de conexões traz um painel por conector, e o de pinagem traz as coordenadas do pino 1 de cada interface.

## Arquivos da placa

- **Projeto Altium:** [`hardware/altium/CM5_RP2040_MZM_12V.PrjPcb`](hardware/altium/CM5_RP2040_MZM_12V.PrjPcb)
- **Layout da PCB:** [`hardware/altium/CM5_RP2040_MZM_12V.PcbDoc`](hardware/altium/CM5_RP2040_MZM_12V.PcbDoc)
- **Bibliotecas:** [`CM5_Projeto_R6.PcbLib`](hardware/altium/CM5_Projeto_R6.PcbLib), [`V13_ECO.PcbLib`](hardware/altium/V13_ECO.PcbLib) e [`V16_Diodos.PcbLib`](hardware/altium/V16_Diodos.PcbLib)
- **Esquemáticos, BOM, conectividade e modelos de folha VIRTUS CC:** [hardware/altium](hardware/altium)
- **Montagem (coordenadas, polaridade, fixação do CM5):** [hardware/montagem](hardware/montagem)
- **Fabricação (PCBWay, VIPPO, pontes de máscara):** [hardware/fabricacao](hardware/fabricacao), com o [pacote de envio para a PCBWay](hardware/fabricacao/PCBWay_V2_7/LEIA-ME.md)
- **Verificação da V2.0 (DRC do Altium e conferências):** [hardware/verificacao/v2.0](hardware/verificacao/v2.0)
- **Modelos STEP do CM5, do conector e do Pico:** [hardware/modelos_3d](hardware/modelos_3d)
- **Simulações:** 15 casos para LTspice e ngspice com os valores da V2.0, resultados em CSV e gráficos em [simulacoes](simulacoes)



## Autores

Carlos Renan Correia Fidelis · Carlos Elias Fialho de Lima · Pablo Daniel Nascimento Vieira

Universidade Federal de Campina Grande · Engenharia Elétrica · 2026.
