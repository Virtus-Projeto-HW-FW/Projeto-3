# Pacote de fabricação para a PCBWay · V2.7

Placa CM5_RP2040_MZM_12V da versão 2.0 (revisão de projeto V2.7): 135 × 100 mm, quatro camadas, componentes nas duas faces e entrada de 12 V. Os Gerbers foram exportados do Altium Designer 26.11.1 em 13/12/2026, às 18:08, a partir do PcbDoc atual (SHA-256 `9a391403…`).

## O que enviar

| Pedido | Arquivo | Situação |
| --- | --- | --- |
| Placa (PCB) | [Gerber_CM5_RP2040_MZM_V2_7.zip](Gerber_CM5_RP2040_MZM_V2_7.zip) | Pronto. São os 13 arquivos de [gerber](gerber), conferidos contra o PcbDoc |
| Estêncil (Top e Bottom) | O mesmo zip, que inclui as camadas de pasta | Pronto |
| Vias preenchidas (VIPPO) | [VIPPO.csv](../VIPPO.csv) | Enviar junto. Lista só as 60 vias que precisam de VIPPO; os Gerbers não marcam essas vias como preenchidas |
| Pontes de máscara finas | [Mask_webs.csv](../Mask_webs.csv) | Enviar para o aceite da fábrica |
| Montagem (PCBA) | [BOM_PCBWay_CM5_RP2040_MZM_V2_7.xlsx](montagem/BOM_PCBWay_CM5_RP2040_MZM_V2_7.xlsx) | Pronta: 274 componentes (259 SMT e 15 THT) em 120 itens |
| Montagem (PCBA) | [PickPlace_PCBWay_CM5_RP2040_MZM_V2_7.csv](montagem/PickPlace_PCBWay_CM5_RP2040_MZM_V2_7.csv) | Pronto: os mesmos 274 componentes da BOM (107 no Top e 167 no Bottom), com centro em mm, face e rotação do pick-and-place do Altium |
| Especificação | [Fabricacao_PCBWay.md](../Fabricacao_PCBWay.md) | Preencher o pedido com esses parâmetros |
| Desenho de fabricação (opcional) | [DWF.pdf](../../../docs/relatorios/PDF/DWF.pdf) | Gerado no Altium Draftsman: vistas, empilhamento, tabela com os 1.013 furos e BOM. Pode ir anexado ao pedido |

Parâmetros do pedido: 4 camadas, FR-4 de 1,6 mm, cobre de 1 oz nas quatro camadas, **ENIG** (não aceitar HASL), máscara verde e serigrafia branca nas duas faces, trilha e espaço mínimos de 0,155/0,150 mm, menor furo de 0,30 mm e VIPPO (IPC-4761 tipo VII) em 60 vias.

## Arquivos recebidos

O ZIP `Project Outputs V2.7` tinha 32 arquivos. Ele está guardado sem alterações em [referencia/Project_Outputs_V2.7_original.zip](referencia/Project_Outputs_V2.7_original.zip).

| Arquivos | Necessário? | Destino |
| --- | --- | --- |
| Copper_Signal_Top, Copper_Signal_1 (L2), Copper_Signal_2 (L3) e Copper_Signal_Bot | Sim: as quatro camadas de cobre | `gerber/` e zip |
| Soldermask_Top e Soldermask_Bot | Sim: máscara de solda | `gerber/` e zip |
| Legend_Top e Legend_Bot | Sim: serigrafia | `gerber/` e zip |
| Profile | Sim: contorno da placa | `gerber/` e zip |
| PTH_Drill e NPTH_Drill | Sim: furação metalizada e não metalizada, em formato Gerber X2 | `gerber/` e zip |
| Paste_Top e Paste_Bot | Sim, para o estêncil e a montagem | `gerber/` e zip |
| Pads_Top e Pads_Bot | Não. Repetem os pads que já estão no cobre e podem confundir a análise | Só no original |
| Board_Outline, Keep-out, Assembly_Top, Module_Envelopes, Courtyard_Top, Notes, Route_Tool_Path e Mechanical_13 | Não. Estão vazios (nenhum elemento) | Só no original |
| Drawing_1 e Drillmap_1 | Não. São o desenho e o guia de furação, apenas informativos | Só no original |
| `.apr`, `.REP`, `.EXTREP`, `-macro.APR_LIB` e `Status Report.Txt` | Não. São relatórios do Altium | Só no original |
| Relatório de DRC (`.html` e `.drc`) | Não para a fábrica. É o registro da verificação | Já está em [verificacao/v2.0](../../verificacao/v2.0) |

A planilha `CM5_RP2040_MZM_12V.xlsx` (BOM exportada do Altium) também é necessária para a montagem, mas não deve ser enviada como está. Ela ficou em [referencia](referencia/BOM_Altium_original_CM5_RP2040_MZM_12V.xlsx), e a BOM de `montagem/` a substitui, pelos motivos abaixo:

- lista TP500 e TP501, que são pontos de teste sem componente;
- descreve C510 como "15 pF / C0G DNP", embora C510 seja montado;
- em 82 dos 132 itens, a coluna do código do fabricante está vazia. Em 10 posições não há código em lugar nenhum (C220–C223, D101, D1003, F220, R104, R1017 e R308), e em U220 o código aparece só dentro do nome;
- não tem a coluna de encapsulamento.

A BOM de `montagem/` foi gerada da [BOM do projeto](../../altium/BOM_PCB.csv) e das [coordenadas de montagem](../../montagem/Coordenadas_Montagem.csv). Ela deixa de fora SH500 e os 16 pontos de teste (variante "Not Fitted") e mantém C510. Nenhum código de fabricante diverge da planilha do Altium.

### Arquivos enviados depois (13/12/2026, 21:24)

| Arquivo | Necessário? | Destino |
| --- | --- | --- |
| Pick-and-place do Altium (`.csv` e `.txt`, 18:34, variante "Not Fitted") | Sim, para a montagem, mas não como está | Original em [referencia](referencia/PickPlace_Altium_Not_Fitted.csv); a versão de envio está em `montagem/` |
| `CAMtastic2.Cam` | Não. É o documento de conferência do CAMtastic, que a fábrica não usa | [referencia](referencia/CAMtastic2.Cam) |
| `VIPPO.csv` exportado do Altium | Não como lista de VIPPO. São as 908 vias da placa, todas com os mesmos atributos, sem indicar quais precisam de preenchimento | [referencia/Lista_vias_Altium_908.csv](referencia/Lista_vias_Altium_908.csv) |

O pick-and-place do Altium confere com o PcbDoc: os 299 componentes têm a mesma posição, face e rotação, e as coordenadas batem com [Coordenadas_Montagem.csv](../../montagem/Coordenadas_Montagem.csv). Mas todos aparecem como "Fitted", inclusive SH500 (com "DNP" no comentário), os 16 pontos de teste e os furos H1–H8. Por isso, a versão de envio:

- traz só os 274 componentes da BOM;
- usa o centro do componente (Center-X/Y), que difere da origem em 11 peças: os conectores, os jumpers, SW1000 e U220;
- converte mil para mm;
- não traz o comentário, para que o "DNP" de C510 não apareça para a fábrica.

O `CAMtastic2.Cam` mostra que a furação em NC Drill já foi gerada no Altium: `RoundHoles-Plated`, `RoundHoles-NonPlated`, `SlotHoles-Plated` e `BoardEdgeRout`. Os arquivos `.TXT` em si não vieram com ele.

## Conferência dos Gerbers

| Verificação | Resultado |
| --- | --- |
| Integridade | As somas MD5 internas dos 25 arquivos Gerber conferem: nenhum foi alterado depois da exportação |
| Formato | Gerber X2, mm, 4 inteiros e 5 decimais, origem no canto inferior esquerdo |
| Contorno | Retângulo fechado de 135,000 × 100,000 mm |
| Furação | 1.013 furos, com posições idênticas às do PcbDoc: 1.003 metalizados (908 vias de Ø 0,30 mm) e 10 não metalizados (H1–H4 de Ø 3,2 mm, H5–H8 de Ø 2,7 mm e 2 pinos do USB-C de Ø 0,65 mm) |
| VIPPO | As 60 posições de `VIPPO.csv` coincidem com vias da furação |
| Máscara | 584 aberturas no Top e 638 no Bottom, uma por pad; vias cobertas |
| Pasta | Top: 466 aberturas, sem pasta nos 16 pontos de teste e com 4 janelas no pad térmico de U200. Bottom: 517 aberturas, nenhuma nos 16 pads de SH500, 2 em C509 e 1 no pad térmico de U600 |
| Cobre | Todos os pads e vias presentes nas camadas externas e internas, mais um preenchimento de GND no Top em X 127,6–130,1 mm |
| Serigrafia | Face superior com a identificação final "CM5 / RP2040 / MZM-IQ"; face inferior com "CM5 / RP2040 / MZM-IQ - 12 VCC - V2.7" |

Os arquivos foram gerados com a opção "[No Variations]". Isso não afeta a placa nem o estêncil, porque a pasta de SH500 e dos pontos de teste já é retirada nos próprios pads.

## Pendências antes do pedido

1. **Furação em Excellon.** O guia da PCBWay para o Altium pede os arquivos NC Drill. Eles já foram gerados (ver o `CAMtastic2.Cam`): falta copiar para o zip os arquivos `CM5_RP2040_MZM_12V-RoundHoles-Plated.TXT`, `-RoundHoles-NonPlated.TXT` e `-SlotHoles-Plated.TXT`, da pasta `Project Outputs V2.7`. O `BoardEdgeRout` é opcional, porque o contorno já está no Profile. Os `.gbr` de furação têm os mesmos dados e podem ficar no zip.
2. **Variante "Not Fitted" no Altium.** No pick-and-place, os 299 componentes saem como "Fitted", inclusive SH500 e os 16 pontos de teste. Na BOM exportada e na folha de BOM do `DWF.pdf`, SH500 já sai, mas TP500 e TP501 continuam. Confira, em **Project → Variants**, se SH500 e os 16 TPs estão como "Not Fitted" nessa variante, e gere o pick-and-place com ela. Aproveite para retirar "DNP" da descrição de C510. O carimbo do `DWF.pdf` também mostra a versão do projeto como V1.0.
3. **DRC.** O último DRC (10:15) é anterior ao salvamento das 10:25. Entre os dois só mudou o texto de identificação da serigrafia, e a folga dele foi conferida. Rodar o DRC de novo deixa o registro completo.
4. **Aceite da PCBWay** por escrito para o ENIG, as 60 vias VIPPO e as pontes de máscara de 0,10 mm.

Referência: [como gerar Gerber e furação no Altium, PCBWay](https://www.pcbway.com/helpcenter/technical_support/Generate_gerber_file_from_Altium.html).
