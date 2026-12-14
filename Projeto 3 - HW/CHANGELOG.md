# Histórico de alterações

## V2.0 — 13 de dezembro de 2026

Atualização completa da placa V1.1. A V2.0 corresponde à revisão de projeto V2.7, gravada na serigrafia da face inferior.

### Placa e layout

- Contorno de 120 × 90 mm para **135 × 100 mm**, com as mesmas quatro camadas (Top, GND L2, GND L3 e Bottom) e 1,6 mm de espessura.
- Componentes de 227 para **299** (131 no Top e 168 no Bottom) e redes de 122 para **169**.
- Todas as **908 vias** usam furo de 0,30 mm e anel de 0,60 mm. Na V1.1 eram 3.083 vias de quatro tamanhos. A rede GND tem 450 vias, distribuídas para que cada pad SMD de GND fique a no máximo 0,87 mm de uma via.
- Janela sem cobre nas quatro camadas sob a antena do CM5 (X 22,3–37,3 mm, Y 38,8–46,8 mm), conferida pelo mapeamento do layout do módulo.
- Áreas livres de Ø 6 mm nas duas faces em torno dos furos H5–H8 do CM5, gravadas como keepout no PcbDoc.
- Quadros de serigrafia identificando cada circuito, e logotipos EMBRAPII e VIRTUS CC na face superior.
- Identificação da face superior reduzida a "CM5 / RP2040 / MZM-IQ" e colocada junto aos logotipos. A face inferior mantém "CM5 / RP2040 / MZM-IQ - 12 VCC - V2.7". Essa foi a única mudança visível do PcbDoc salvo às 10:25; cobre, vias, pads, redes e posições de componentes não mudaram.

### Alimentação

- Entrada única de **12 V** no borne J200 (antes 15 V), com fusível T3 A, proteção contra inversão por P-MOSFET (AO4407A) e TVS de 13 V.
- O TMR 3-1223 substitui o TMR 3-1213 e gera ±15 V internos a partir dos 12 V.
- Reguladores LM317/LM337 em SOT-223 para ±11 V, LT1763 para 5 V analógicos e novo LDO de 3,3 V para os periféricos (PER_3V3). Os ramos são separados por resistores de 0 Ω, e há um ferrite na entrada analógica.
- Indutor do buck de 3,3 µH para 6,8 µH, com o +5V_SYS nominal mantido em 5,07 V.
- LEDs indicadores de +5V_SYS, +11VA, −11VA e AVDD5.
- Capacitor de polímero de 100 µF no +5V_SYS junto à entrada de 5 V do CM5.
- Ventilador alimentado por um ramo próprio (FAN_5V), com fusível PTC de 0,5 A e diodo Schottky.

### Fotodetecção e aquisição

- Entrada do fotodiodo por **SMA** (J500), no lugar do U.FL.
- Ganho do TIA selecionável em **JP500**: 47 kΩ/470 pF, 220 kΩ/100 pF ou 1 MΩ/22 pF, todos com corte próximo de 7,2 kHz.
- Resistor de entrada R506 de 10 kΩ para 1 kΩ, e C510 de 15 pF como filtro de RF na entrada. C510 é montado.
- Blindagem SH500 (Laird BMI-S-201-F) prevista no layout e não montada.
- O cristal do ADS1256 foi trocado por um oscilador de 7,68 MHz (SiT8008), e o ADC e o DAC passam a ser alimentados por PER_3V3.

### Saídas de BIAS e relés

- Ganho dos drivers de 6,34 para **6,04** (60,4 kΩ / 10 kΩ): faixa nominal de ±7,55 V para o DAC entre 0 e 2,5 V.
- Capacitores de 3,3 nF C0G na realimentação, com polo próximo de 800 Hz, e saída de 22 Ω com 47 nF C0G (antes 220 Ω com 1 µF).
- O segundo contato de K700, K800 e K900 forma uma cadeia que informa ao RP2040 se os três relés fecharam (RELAYS_CLOSED_N).

### Supervisão e segurança

- Trava de falha com flip-flop SN74LVC1G74 (U1002). Depois que a condição de falha desaparece, a saída só volta a ser liberada por um novo pulso de armamento do RP2040 (MCU_ARM).
- Watchdogs reajustados (330 kΩ com 3,3 µF, com diodos de descarga) e filtros de 10 nF nos divisores da janela de tensão e da supervisão das fontes.
- LED vermelho de falha (D1002) e LED verde de saída habilitada (D1003).
- A chave de armamento SW1000 passa a usar conector JST PH de duas vias.

### CM5 e RP2040

- Ponte SWD com dupla alimentação (TXS0102, U303) e transistor de RUN (Q300): o CM5 pode programar e reiniciar o Pico.
- UART de depuração do CM5 em J105 e SWD do Pico em J301.
- Buffers SN74LVC125A com Ioff (U304–U306) separam os barramentos SPI do ADC e do DAC e isolam os domínios de 3,3 V.
- USB-C GCT USB4105-GF-A, I²C em JST SH (J103) e ventilador em JST XH (J104) com proteção própria.
- Wi-Fi por antena externa no U.FL do CM5 (kit SC0480, `dtparam=ant2`).

### Fabricação e verificação

- Especificação para a PCBWay: ENIG, 60 posições de VIPPO, pontes de máscara de 0,10 mm, furação mínima de 0,30 mm.
- Variante de montagem "Not Fitted" com SH500 e os 16 pontos de teste.
- DRC nativo do Altium com 0 violações e conferência independente com 0 violações de folga e 0 redes abertas.
- Desenho de fabricação e montagem (`DWF.pdf`) gerado no Altium Draftsman a partir do PcbDoc final, com as vistas das duas faces, o empilhamento, a tabela de furos (1.013) e a BOM.
- Modelos de folha VIRTUS CC do pacote da V2.7 (A3, horizontal e hierarquia) incluídos em `hardware/altium/Templates`.
- Links dos documentos de fabricação e verificação ajustados para a estrutura do repositório.
- Pacote de envio para a PCBWay (`hardware/fabricacao/PCBWay_V2_7`): Gerbers X2 exportados do Altium e conferidos contra o PcbDoc (contorno, 1.013 furos, máscara, pasta e serigrafia), BOM de montagem com os 274 componentes da variante e as saídas originais guardadas como referência.
- Pick-and-place do Altium conferido contra o PcbDoc (299 componentes, mesma posição, face e rotação) e versão de envio para a PCBWay com os 274 componentes da BOM, em mm.
- Guia narrado em vídeo da V2.0 (12 min 45 s) em `media/`, com legendas e capítulos.

### Documentação, apresentação e simulações

- Os cinco relatórios foram reescritos para a V2.0, em DOCX e PDF, seguindo a ABNT: relatório principal, conexões (um painel por conector, com a peça de acoplamento), pinagem (coordenadas do pino 1 de cada interface e vista inferior de U400 e U600), roteiro de ensaios de bancada (E01 a E21) e simulações.
- Nova apresentação de 22 slides, com notas de fala, construída sobre as vistas 3D, as camadas de cobre e os diagramas da V2.0.
- Vistas 3D das duas faces e em perspectiva recapturadas com a serigrafia final. Os relatórios, a apresentação e as figuras derivadas (mapa de conectores, pontos de teste e painéis de conexão) foram refeitos com elas.
- As simulações passam a usar os valores da V2.0: 15 casos para LTspice e ngspice, incluindo o novo caso 15 (trava de falha e novo armamento). Os netlists são gerados a partir dos valores da placa, os desenhos `.asc` são gerados dos netlists e conferidos contra eles, e a pasta traz os resultados em CSV, os gráficos e os scripts que refazem tudo.
- Pontos de atenção registrados no README e no relatório principal: ordem de J103 inversa à do Qwiic, altura de C114 na face inferior e limite de corrente do OPA197 com cargas de 50 Ω.

## R6 — atualização de 17 de outubro de 2026

- Correção dos escopos das duas regras HoleSize para os oito furos mecânicos de 2,7 mm e 3,2 mm.
- Preservação da furação menor do USB-C na regra geral.
- Preservação binária de todos os fluxos do PcbDoc exceto Rules6/Data.
- Atualização dos dois relatórios com os três autores e fontes das imagens autorais.
- Substituição da fotografia de referência por um esquema próprio, mantendo a citação de Lobo (2024).
- Organização do projeto nativo, circuitos, documentos, recursos 3D e vídeo.

## R6 — revisão de 15 de outubro de 2026

O histórico técnico do pacote registra a restauração da estrutura da PcbLib, ajustes dos planos de GND, máscara das vias, regras de máscara dos componentes de passo fino e afastamento da serigrafia de J200.
