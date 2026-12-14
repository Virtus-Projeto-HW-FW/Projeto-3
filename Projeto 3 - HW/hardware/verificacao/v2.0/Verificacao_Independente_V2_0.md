# Verificação independente da V2.0

Placa CM5–RP2040–MZM, revisão de projeto V2.7, salva no Altium em 13/12/2026.
PcbDoc verificado: `hardware/altium/CM5_RP2040_MZM_12V.PcbDoc`, SHA-256 `9a391403e1044f90b2d8880ca4df8502cd9febaef333d05c2993968b522d4160`.

As medições abaixo foram feitas lendo a geometria diretamente do arquivo binário do PcbDoc, sem passar pelo Altium nem pelo KiCad. Elas complementam o DRC nativo do Altium e não o substituem.

## DRC nativo do Altium

| Item | Resultado |
| --- | --- |
| Relatório | [DRC_Altium_V2_7.html](DRC_Altium_V2_7.html) e [DRC_Altium_V2_7.drc](DRC_Altium_V2_7.drc), de 13/12/2026 às 10:15:43 |
| Violações | 0 |
| Avisos | 0 |
| Regras incluídas | Folga de 0,15 mm, curto-circuito, rede não roteada, polígono modificado, larguras por rede, vias de 0,3/0,6 mm, máscara, pasta, furo a furo de 0,30 mm, filetes de máscara, serigrafia, antenas de rede, folga entre componentes e altura |

O PcbDoc foi salvo de novo às 10:25, depois desse DRC. A comparação com a versão anterior mostra que o cobre, as vias, os pads e as redes não mudaram. Mudaram o texto de identificação na serigrafia superior e a formatação de alguns campos. O texto movido ("CM5 / RP2040 / MZM-IQ", em X 10,3 mm e Y 3,6 mm) fica a 1,84 mm dos logotipos, a 2,25 mm da via mais próxima, a mais de 4 mm do pad mais próximo e a 3,5 mm da borda, longe das folgas de serigrafia de 0,15 mm.

## Conferência independente

| Verificação | Resultado |
| --- | --- |
| Folga entre cobres de redes diferentes (≥ 0,15 mm) nas quatro camadas | 0 violações |
| Redes abertas | 0 |
| Filetes de máscara abaixo da regra aplicável, por prioridade | 0 |
| Serigrafia (trilhas e regiões) sobre aberturas de máscara | 0 |
| Menor distância entre bordas de furos | 0,305 mm (regra: 0,30 mm) |
| Vias | 908, todas de 0,60/0,30 mm; 450 de GND |
| Vias que exigem VIPPO (furo a menos de 0,10 mm de uma abertura de pad) | 60, todas listadas em `hardware/fabricacao/VIPPO.csv` e nenhuma a mais |
| Distância máxima de um pad SMD de GND até a via de GND mais próxima | 0,87 mm |
| Cobre na janela da antena do CM5 (X 22,3–37,3 mm, Y 38,8–46,8 mm) | 0 mm² nas quatro camadas |
| Objetos de cobre ou componentes dentro de Ø 6 mm dos furos H5–H8 | Nenhum; o mais próximo está a 3,19 mm do centro |
| Pinos do esquemático (`Conectividade_pinos.csv`) × pads da placa | 1.069 pinos, 0 divergências (184 pinos NC sem rede na placa) |
| Coordenadas de montagem × PcbDoc | 299 componentes, 0 divergências |
| Redes dos pads entre a V2.7 entregue e a salva no Altium | Idênticas |

## Antena do CM5

O lado da antena não aparece no texto do datasheet. Para localizá-la, o layout do CM5 obtido por engenharia reversa foi encaixado nesta placa pelos 200 pinos de J100 e J101, com erro máximo de 0,06 mm. Os quatro furos do módulo coincidiram com H5–H8 a menos de 0,08 mm, e o encaixe não exigiu espelhamento.

| Elemento | Posição na placa |
| --- | --- |
| Área da antena do CM5 | X 24,46–35,12 mm, Y 40,80–46,06 mm |
| U.FL do CM5 | X 21,3–24,3 mm, Y 41,1–44,2 mm |
| Janela sem cobre da V2.0 | X 22,3–37,3 mm, Y 38,8–46,8 mm |

A janela cobre a antena com folga. Como os circuitos de referência do ADC e do VDARK ficam a menos de 10 mm da antena interna, a V2.0 usa a antena externa (kit SC0480) com `dtparam=ant2`.

## Pontos a acertar no Altium

1. A descrição de C510 em `TIA.SchDoc` ainda diz "15 pF / C0G DNP". C510 é montado.
2. O campo de revisão das folhas do esquemático mostra V1.4.
3. Ao salvar no Altium, sumiram as notas de texto do VDARK e do filtro Sallen-Key em `TIA.SchDoc`, do TMR 3-1223 em `Power_Neg15.SchDoc` e do desacoplamento em `CM5_GPIO.SchDoc`. Isso não mudou nenhuma ligação.
4. TP500 e TP501 foram acrescentados à variante "Not Fitted" no `.PrjPcb` desta versão. A BOM exportada antes disso ainda os listava.
5. O cabeçalho da folha `Power_Neg15.SchDoc` ainda diz "Alimentacao analogica bipolar a partir de +15 V"; na V2.0 os ±15 V internos vêm do TMR 3-1223, alimentado por 12 V.
6. A referência de biblioteca (Design Item ID) de C200 ainda é "22 uF". O Comment, a descrição e o MPN (C1210C106K5RACTU) estão corretos, com 10 µF.

## Referências

- Raspberry Pi Ltd. *Compute Module 5 Datasheet* (DS-8). https://pip-assets.raspberrypi.com/categories/944-raspberry-pi-compute-module-5/documents/RP-008180-DS-8-cm5-datasheet.pdf
- schlae. *cm5-reveng*: layout do CM5 obtido por engenharia reversa. https://github.com/schlae/cm5-reveng
- Raspberry Pi SC0480, kit de antena para CM4 e CM5. https://www.digikey.co.uk/en/products/detail/raspberry-pi/SC0480/13281684
