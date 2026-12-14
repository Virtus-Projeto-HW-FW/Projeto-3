# Especificação para cotação e fabricação · CM5 V2.7

**CM5_RP2040_MZM_12V** · placa de 135 × 100 mm · montagem nas duas faces

Os arquivos de envio, já conferidos, estão em [PCBWay_V2_7](PCBWay_V2_7/LEIA-ME.md). A liberação depende da aprovação dos relatórios nativos e da revisão dos arquivos CAM exportados no Altium. Confirmar por escrito a construção abaixo, o custo do VIPPO e a capacidade de fabricar as pontes finas antes de emitir o pedido.

## Placa e acabamento

| Parâmetro | Especificação |
| --- | --- |
| Material | FR-4, quatro camadas, espessura nominal de 1,60 mm |
| Cobre | 35 µm nominal (1 oz) em cada uma das quatro camadas |
| Acabamento | **ENIG obrigatório** pelo passo de 0,4 mm de J100/J101 e pela planicidade das ilhas VIPPO. Excluir HASL da cotação e da produção. |
| Máscara | Verde nas duas faces. Ponte mínima nominal de 0,10 mm entre aberturas separadas. |
| Serigrafia | Branca nas duas faces |
| Trilha / espaço entre redes | Mínimos de 0,155 mm e 0,150 mm |
| Menor furo | Ø 0,30 mm. Via padrão Ø 0,30 mm com ilha Ø 0,60 mm. |
| VIPPO | IPC-4761 tipo VII nas 60 posições listadas, preenchidas, planarizadas e recobertas com cobre |
| Referencial | X cresce para a direita e Y para cima, origem inferior esquerda em vista Top. Todas as cotas em mm. |

### Empilhamento nominal do PcbDoc

| Do Top para o Bottom | Espessura |
| --- | ---: |
| L1 · Top Layer | 0,035 mm |
| Dielétrico L1–L2 | 0,150 mm |
| L2 · GND L2 | 0,035 mm |
| Núcleo L2–L3 | 1,160 mm |
| L3 · GND L3 | 0,035 mm |
| Dielétrico L3–L4 | 0,150 mm |
| L4 · Bottom Layer | 0,035 mm |
| **Soma nominal** | **1,600 mm** |

Confirmar com a fábrica as espessuras finais e comunicar qualquer proposta de substituição do empilhamento antes de produzir.

## Furação, máscara e arquivos auxiliares

- Separar metalizados (PTH) e não metalizados (NPTH). H5 a H8 são quatro NPTH de Ø 2,70 mm do CM5. H1 a H4 são NPTH de Ø 3,20 mm. Preservar os demais furos do NC Drill. A referência geométrica conta 1.013 furos, dos quais 908 são vias de Ø 0,30 mm.
- Fazer o registro das 60 posições de via preenchida por X, Y e rede. Nas demais vias, aplicar a cobertura de máscara das duas faces prevista no projeto. A lista usa índice de via iniciado em zero. [VIPPO.csv](VIPPO.csv)
- Conferir as 249 pontes de máscara com largura abaixo de 0,15 mm. A menor ponte separada mede 0,100 mm nominal. Há aberturas contíguas da mesma rede entre J700 e R706 e em elementos da moldura SH500. Examinar essas aberturas com o montador. [Mask_webs.csv](Mask_webs.csv) · [Verificação de máscara](../verificacao/v2.0/Verificacao_mascara.json)
- A janela de antena de X 22,30 a 37,30 e Y 38,80 a 46,80 mm é uma reserva sem metal nas quatro camadas. O substrato permanece inteiro. Os círculos de Ø 6,0 mm nos furos do CM5 representam a reserva de montagem. Perfurar ali apenas os NPTH indicados.

## Montagem e estêncil

SH500 (BMI-S-201-F) é DNP. Suprimir todas as 16 aberturas de SH500 no estêncil inferior. Manter as duas aberturas de C509 e conferir a parede em X 50,27 / Y 31,13 mm no CAM. Qualquer variante com SH500 montado requer nova análise da pasta junto a C509. [Pasta_SH500.csv](../montagem/Pasta_SH500.csv)

Verificar as janelas próprias dos pads térmicos U200.9 e U600.17. Usar o pick-and-place nativo validado contra as BOMs. Instalar os quatro espaçadores e o CM5 após a montagem da placa. Conectar a antena externa conforme o [LEIA-ME](../verificacao/v2.0/LEIA-ME_pacote_V2_7.md).
