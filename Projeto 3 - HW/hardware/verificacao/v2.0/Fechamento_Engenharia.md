# Relatório de engenharia · V2.7

**CM5_RP2040_MZM_12V** · 13/12/2026 · 135 × 100 mm · entrada de 12 V · montagem Top e Bottom

| Identificação | SHA-256 do PcbDoc |
| --- | --- |
| V2.6 de origem | `f5d9d4fdfbaf04511dd4a65d898e5fbd6088a0a8f8a9e927bad14f6f7cc4bff3` |
| V2.7 entregue para validação | `f09a7dfe4039a0f76fad544eeaec6d329825537e11abb9d478cadf45061da654` |

O PcbDoc foi editado diretamente. O preenchimento de GND foi recalculado com o KiCad 10.0.8, gravado na placa e conferido após reimportação. A aprovação no Altium Designer e os testes do equipamento montado continuam pendentes. [Fechamento no Altium](Fechamento_Altium.md)

## 1. Fixação do CM5

A placa tem oito regiões de keepout, uma por face em cada furo. Cada polígono de 360 lados circunscreve um círculo de Ø 6,0 mm centrado no NPTH de Ø 2,7 mm. As restrições no PcbDoc incluem trilhas, vias, cobre e pads SMD. A opção para pads passantes fica livre para acomodar o próprio NPTH. O teste geométrico também examinou os demais pads e as projeções dos corpos cadastrados no arquivo, descontando o próprio módulo encaixado. A checagem dos corpos inclui o que está modelado na placa e precisa de conferência 3D com as ferragens reais.

| Furo | Centro X / Y em mm | Cobre Top mais próximo | Cobre Bottom mais próximo | Corpo mais próximo |
| --- | --- | ---: | ---: | ---: |
| H5 | 17,30 / 91,50 | 3,417 mm | 3,417 mm | D100 a 7,659 mm |
| H6 | 50,30 / 91,50 | 3,226 mm | 3,260 mm | R300 a 4,030 mm |
| H7 | 17,30 / 43,50 | 3,220 mm | 3,200 mm | C503 a 3,465 mm |
| H8 | 50,30 / 43,50 | 3,193 mm | 3,193 mm | C501 a 3,725 mm |

As cotas vão do centro do furo à borda do objeto. A menor margem além do raio reservado é 0,19285 mm na via GND V808 de H8. A via GND G120, índice 782, foi afastada de H5 para que o círculo ficasse livre também de vias cobertas. [Medições por face](../../montagem/Ferragem_CM5.csv) · [Mapa dos furos](../../montagem/Mapa_Ferragem_V2_7.png)

### Peças reposicionadas

As seis peças estão no Bottom. As coordenadas são as origens do Altium vistas pelo Top e os ângulos são os do PcbDoc.

| Peça | V2.6 · X / Y (mm) | V2.7 · X / Y (mm) | Rotação inicial → final | Motivo |
| --- | --- | --- | --- | --- |
| R400 | 14,510 / 44,650 | 12,070 / 43,100 | 180° → 180° | Liberar o lado esquerdo de H7 para REF_ADC |
| C503 | 20,650 / 42,700 | 21,390 / 43,500 | 180° → 270° | Liberar H7 e manter o componente fora da janela |
| U501 | 19,150 / 37,650 | 19,800 / 36,720 | 270° → 270° | Abrir passagem para VDARK e VDARK_DIV |
| C504 | 54,000 / 42,296 | 55,620 / 42,100 | 180° → 180° | Liberar H8 e os acessos a SK_A e SK_OUT |
| R506 | 46,850 / 41,350 | 45,650 / 41,600 | 180° → 180° | Afastar PD_K de H8 |
| C501 | 51,224 / 39,323 | 51,224 / 39,150 | 180° → 180° | Deslocamento adicional de 0,173 mm para o desvio de SK_A |

Os textos dos designadores R300 e R501 também foram ajustados. A placa manteve 908 vias, das quais 13 mudaram de posição. A via V115 passou a atuar na costura dos planos. A menor distância da borda dos 13 furos movidos a uma abertura de máscara é 0,2264 mm. [Posições das peças](Pecas_movidas.csv) · [Vias reposicionadas](Vias_reposicionadas.csv) · [Centros de montagem](../../montagem/Coordenadas_Montagem.csv)

### Redes com trilhas alteradas

- Acesso ao ADC em H6 — ADC_CS_N e ADC_CLK_SER.
- Referência, alimentação e buffer em H7 — REF_ADC, REF_ADC_RAW, AVDD5, VDARK e VDARK_DIV.
- Fotodetector e filtro em H8 — PD_K, PD_RAW, PHOTO_ADC, SK_A e SK_OUT.
- Retornos e costura — GND.

A soma dos comprimentos dos segmentos de PD_K nas faces passou de 66,316 para 64,376 mm, redução de 1,940 mm. Essa métrica inclui as ramificações. Os maiores acréscimos foram 5,547 mm em PD_RAW e 3,410 mm em REF_ADC. A avaliação elétrica do ruído e da estabilidade do TIA depende do protótipo. [Comprimentos e índices das vias por rede](Redes_reroteadas.csv)

### Ferragens especificadas na BOM do sistema

Instalar quatro espaçadores cilíndricos M2,5 × 0,45 fêmea-fêmea com rosca passante de 4,0 mm de altura no Top, compatíveis com o empilhamento dos conectores 10164227-1004A1RLF. A BOM especifica Ø externo do espaçador e da cabeça de até 5,0 mm, quatro parafusos de 3,0 mm sob a cabeça em cada face e assento plano sem arruelas.

Considerando 1,24 mm de espessura nominal do módulo e 1,60 mm da placa, o engate nominal é 1,76 mm no Top e 1,40 mm no Bottom. Restam 0,84 mm entre as pontas dentro do espaçador. Confirmar comprimentos, tolerâncias, rosca útil, engate mínimo e torque no desenho do fornecedor e no primeiro conjunto. A escolha de comprimentos é dimensional. Os códigos de compra das ferragens dependem dessa conferência. [BOM do sistema](../../altium/BOM_Sistema.csv) · [Dados mecânicos do CM5](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf)

## 2. Wi-Fi com antena externa

A opção **(b)** preserva a conectividade do CM5102016 e permite instalar a antena no gabinete, longe de REF_ADC, VDARK e da entrada do TIA. A BOM inclui o kit Raspberry Pi SC0480. O cabo sai do U.FL do módulo. A configuração de uso exige `dtparam=ant2` em `/boot/firmware/config.txt` e reinicialização. [Instalação e teste](LEIA-ME_pacote_V2_7.md) · [Raspberry Pi](https://www.raspberrypi.com/documentation/computers/compute-module.html)

A projeção abaixo vem da revisão independente fornecida com o pedido. O ajuste pelos 200 pinos de J100/J101 teve resíduo máximo informado de 0,06 mm e desvio de até 0,08 mm nos centros de H5 a H8. [Origem da geometria do módulo](https://github.com/schlae/cm5-reveng)

| Região em vista Top | X (mm) | Y (mm) |
| --- | --- | --- |
| Antena interna projetada | 24,46 a 35,12 | 40,80 a 46,06 |
| U.FL projetado | 21,30 a 24,30 | 41,10 a 44,20 |
| Janela verificada na placa | 22,30 a 37,30 | 38,80 a 46,80 |

A janela de 15 × 8 mm está livre de cobre nas quatro camadas e dos demais corpos modelados. Os recortes internos mantêm uma ocorrência por região e por camada. A escolha de projeto para tratar a recomendação de 10 mm é usar a antena externa. A antena interna continua com menos de 10 mm de afastamento físico. O fechamento de RF depende de instalar e selecionar a externa e testar com o gabinete final. [Antena_CM5.json](Antena_CM5.json)

## 3. Estêncil de SH500

SH500 permanece DNP, com cobre e máscara de solda preservados. Os 16 pads têm redução manual de 0,60 mm por borda para uma dimensão menor de 1,00 mm. Na prévia independente de pasta do Bottom, SH500 gerou zero aberturas e C509 gerou duas. Isso elimina a deposição de pasta da moldura perto de PD_K e FB_HIGH. Conferir novamente no Gerber nativo. [Pasta_SH500.csv](../../montagem/Pasta_SH500.csv)

## 4. Fabricação e verificações independentes

| Verificação | Resultado |
| --- | --- |
| Pinos das 17 folhas × placa | 1.069 pinos comparados, zero divergências de rede |
| DRC KiCad após reimportação e após novo preenchimento | 0 erros e 0 conexões abertas em cada execução. 313 avisos por execução |
| Folga de cobre entre redes / largura | 0 violações de 0,15 mm. 7.097 segmentos conferidos, menor largura 0,155 mm |
| Máscara de solda | 935 pares próximos medidos, zero filetes separados abaixo da regra aplicável. Mínimo nominal de 0,100 mm |
| C201 e C202 | Expansão de 0,05 mm e regra Mask_Buck_C201_C202 preservadas. Filete entre C202.1 e C203.2 de 0,210276 mm |
| Furação | 1.013 furos. Mínimo de 0,3052 mm entre bordas, em V179 e V724 |
| Vias | 908 de Ø 0,30/0,60 mm. 450 de GND em ambos os planos. S01 a S22 nas posições anteriores |
| U501.4 | Via V885 a 0,875 mm de centro a centro |
| GND de L3 além de 7 mm de via da mesma ilha | 4,938 mm² na V2.6 e 4,568 mm² na V2.7 |
| Processo | 60 posições VIPPO e 249 pontes separadas abaixo de 0,15 mm. Confirmar aceite com a PCBWay |

[Especificação PCBWay](../../fabricacao/Fabricacao_PCBWay.md) · [Verificações](Verificacoes_V2_7.json) · [Máscara](Filetes_Mascara_V2_7.csv) · [Furação](../../fabricacao/Furacao.json) · [Cobertura dos planos](Cobertura_GND.json) · [Vias de GND](Vias_GND_V2_7.csv)

O levantamento de GND inclui 249 pads SMD. A coluna `Centros_mm` traz a distância reta à via GND mais próxima, com máximo de 2,487 mm em D201.2. As colunas finais estimam o percurso pelo cobre conectado da própria face até uma via, que pode ser outra. Há 248 estimativas. R706.2 chega a J700.2, um pad passante GND, e fica sem percurso exclusivamente pela face até uma via. Sua distância reta é 1,722 mm. [GND por pad](GND_por_pad_SMD.csv)

Os 313 avisos incluem 199 diferenças de footprints em relação às bibliotecas e 114 avisos de margem negativa de pasta em pads. Entre estes há 96 pads de furação, 16 pontos de teste e os pads térmicos de U200 e U600. A prévia de pasta independente contém quatro regiões próprias em U200 e uma em U600. Conferir essas formas ao gerar o estêncil nativo. Os relatórios registram as classes ignoradas pelo importador ou pela configuração de DRC. A verificação de pinos confronta as conexões dos esquemáticos e da placa. A análise da matriz elétrica do projeto requer o ERC do Altium. [DRC da importação](DRC_KiCad.json) · [DRC após preenchimento](DRC_KiCad_Repour.json) · [Conectividade independente](ERC_Independente.json)

## 5. Liberação

Executar o [roteiro do Altium](Fechamento_Altium.md) na cópia final. Guardar os relatórios nativos, as saídas de fabricação e o manifesto da mesma revisão. A validação física da ferragem e os ensaios de rádio e ruído ficam para o conjunto montado.
