# CM5 / RP2040 / MZM-IQ · V2.7

> Cópia do LEIA-ME do pacote da revisão V2.7 enviado para o Altium. Os links foram ajustados para a estrutura deste repositório.

**Revisão de engenharia para validação no Altium Designer** · 13/12/2026

Abra [CM5_RP2040_MZM_12V.PrjPcb](../../altium/CM5_RP2040_MZM_12V.PrjPcb) com as 17 folhas e a [placa editável](../../altium/CM5_RP2040_MZM_12V.PcbDoc). A entrada de J200 é de 12 Vcc no pino 1 e GND no pino 2. A montagem usa as duas faces.

A V2.7 reserva Ø 6 mm em H5 a H8 nas duas faces, adota a antena externa e retira a pasta de SH500 na montagem DNP. Confira o [mapa dos quatro furos](../../montagem/Mapa_Ferragem_V2_7.png). O [roteiro de fechamento](Fechamento_Altium.md) cobre o Repour All, o DRC, o ERC, a fabricação e o SHA-256. Todas essas etapas nativas estão pendentes.

## Antena externa obrigatória nesta montagem

1. Com o equipamento desligado, conecte o cabo do kit Raspberry Pi SC0480 ao U.FL do CM5102016. Instale a antena no gabinete e mantenha o cabo e a antena afastados de REF_ADC, VDARK e da entrada do TIA. Confira o espaço para a curvatura do cabo e para a fixação M2,5.
2. No Raspberry Pi OS atual, edite `/boot/firmware/config.txt`. Na seção `[all]` aplicável ao CM5, substitua eventual seleção conflitante `dtparam=ant1` pela linha abaixo. Evite definições duplicadas.

```ini
dtparam=ant2
```

3. Reinicie o CM5. Com o gabinete fechado, confirme o enlace Wi-Fi e compare o ruído do ADC e de VDARK com o rádio ocioso e durante transmissão. Registre as condições e os resultados. A janela de 15 × 8 mm foi preservada como reserva. A instalação externa e a seleção no sistema fazem parte da configuração de uso.

[Instruções da Raspberry Pi](https://www.raspberrypi.com/documentation/computers/compute-module.html) · [Kit de antena](https://www.raspberrypi.com/products/antenna-kit/)

## Ajuste após a V2.7: C510 montado

C510 (15 pF C0G, KEMET C0805C150J5GACTU, Bottom) passa a ser montado. Com R506 ele forma o filtro de RF da entrada do fotodiodo, com corte em cerca de 10,6 MHz, bem acima da banda de cerca de 7,2 kHz do TIA. O cobre, a máscara e a pasta da placa já estavam prontos para ele, e o PcbDoc não mudou. Foram atualizadas as duas BOMs e Coordenadas_Montagem.csv. No Altium, retire "DNP" da descrição de C510 em TIA.SchDoc e não o marque como Not Fitted na variante de montagem, onde ficam apenas SH500 e os 16 pontos de teste. No protótipo, compare o ruído de PHOTO_ADC no ganho de 1 MΩ com e sem C510.

## Arquivos de referência

| Arquivo ou pasta | Conteúdo |
| --- | --- |
| [Fechamento de engenharia](Fechamento_Engenharia.md) | Alterações, medições, limites e validações pendentes |
| [Especificação para a PCBWay](../../fabricacao/Fabricacao_PCBWay.md) | Empilhamento, ENIG, VIPPO, máscara e estêncil |
| [BOM da placa](../../altium/BOM_PCB.csv) e [BOM do sistema](../../altium/BOM_Sistema.csv) | Componentes da placa e itens externos, inclusive antena e ferragens |
| [Coordenadas de montagem](../../montagem/Coordenadas_Montagem.csv) e [desenho das duas faces](../../../docs/relatorios/PDF/DWF.pdf) | Centros, rotações e inspeção visual |
| [VIPPO](../../fabricacao/VIPPO.csv) e [pontes de máscara](../../fabricacao/Mask_webs.csv) | Pontos de processo para cotação e aprovação |
| Verificacao/ | Cópia de conferência importada no KiCad 10.0.8 |
| [INVENTARIO_V2_0.csv](../../../docs/INVENTARIO_V2_0.csv) | No repositório, substitui o SHA256SUMS.txt do pacote: tamanho e SHA-256 de cada arquivo da branch V2.0 |

A placa desta revisão tem SHA-256 `f09a7dfe4039a0f76fad544eeaec6d329825537e11abb9d478cadf45061da654`. Use a cópia salva pelo Altium para gerar os arquivos finais de fabricação e os relatórios correspondentes.
