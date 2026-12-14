# AGENTS.md — Contexto Persistente de Engenharia (Projeto 3 - FW)

> **Diretriz para Agentes de IA:** Este arquivo é a fonte primária de contexto persistente deste repositório (`Projeto 3 - FW`). **Não utilize `GEMINI.md`**. Sempre atualize este `AGENTS.md` quando novas decisões de arquitetura, protocolo ou calibração forem tomadas.

---

## 1. Objetivo e Escopo do Projeto

Desenvolvimento do firmware de tempo real (RP2040) e do software de supervisão (Raspberry Pi Compute Module 5 — CM5) para a placa-base **CM5 Photonic Bias (Revisão R6)**, destinada ao ajuste e estabilização automática do ponto de operação (*BIAS*) de moduladores eletro-ópticos Mach-Zehnder (MZM simples ou modulador IQ).

- **Princípio de Funcionamento:** Injeção digital de um pequeno sinal periódico de baixa frequência (*dither* senoidal) somado ao nível DC de BIAS no DAC, leitura sincronizada da fotocorrente de saída via TIA + filtro antialiasing + ADC de 24 bits, demodulação síncrona (*lock-in* digital no 1º e 2º harmônicos: $1f$ e $2f$) para extração do erro de ponto de operação e fechamento de malha digital (PI/PID lento) com busca inicial (*sweep*), *anti-windup*, congelamento por perda óptica (*hold*) e desligamento seguro por hardware/firmware.
- **Escopo Mínimo (MVP Obrigatório):** Controle completo de **1 canal de BIAS** (Canal I — MZM simples) com arquitetura modular expansível, todos os mecanismos de proteção/estado seguro e supervisão/GUI/datalogging no CM5.
- **Escopo Recomendado:** Operação simultânea dos **3 canais de BIAS** ($I$, $Q$ e $\Phi$ — modulador IQ) com dithers ortogonais livres de intermodulação até ordem 5 ($f_I = 17\text{ Hz}$, $f_Q = 42\text{ Hz}$, $f_\Phi = 45\text{ Hz}$ — ver [`ADR-001`](Projeto%203%20-%20FW/docs/decisoes/ADR-001-arquitetura-firmware.md)), 3 demoduladores lock-in paralelos e controle multicanal coordenado.
- **Fora do Escopo:** Modulação de RF/alta velocidade e plataforma Red Pitaya.

---

## 2. Estrutura de Diretórios e Repositório de Hardware (Somente Leitura)

As pastas de Firmware e Hardware ficam **lado a lado** dentro de `CLI-Gemini/`:

- **Repositório de Firmware (este repo — Leitura e Escrita):**
  `../Projeto 3 - FW/` (`C:/Users/pdnv2/Documents/CLI-Gemini/Projeto 3 - FW`)
  - Especificação Acadêmica (PDF): [`Projeto 3 - FW/docs/referencia/Propostas_Projetos_PCB_Fotonica_v1_1.pdf`](Projeto%203%20-%20FW/docs/referencia/Propostas_Projetos_PCB_Fotonica_v1_1.pdf) (ler apenas Seção 7 e seções gerais 1, 2, 3, 4, 8, 9, 10, 11).
  - Requisitos de Firmware: [`Projeto 3 - FW/docs/REQUISITOS.md`](Projeto%203%20-%20FW/docs/REQUISITOS.md)
  - Roadmap e Tasks: [`Projeto 3 - FW/docs/ROADMAP.md`](Projeto%203%20-%20FW/docs/ROADMAP.md)
  - Decisões de Arquitetura: [`Projeto 3 - FW/docs/decisoes/ADR-001-arquitetura-firmware.md`](Projeto%203%20-%20FW/docs/decisoes/ADR-001-arquitetura-firmware.md) e validador [`Projeto 3 - FW/docs/decisoes/verifica_dither.py`](Projeto%203%20-%20FW/docs/decisoes/verifica_dither.py)
  - Script de Provisionamento GitHub (`gh` CLI): [`scripts/criar_issues.ps1`](scripts/criar_issues.ps1)
- **Repositório de Hardware (SOMENTE LEITURA — NUNCA MODIFICAR):**
  `../Projeto 3 - HW/Projeto3-CM5-RP2040-MZM/` (dentro de `../Projeto 3 - HW/`)
  - Relatório Técnico Principal (R6): `../Projeto 3 - HW/Projeto3-CM5-RP2040-MZM/docs/relatorios/Relatorio_CM5_RP2040_MZM.docx`
  - Procedimentos de Bancada (`E01`–`E19`): `../Projeto 3 - HW/Projeto3-CM5-RP2040-MZM/docs/relatorios/Ensaios_de_Bancada_CM5_Photonic_Bias.docx`
  - Relatório de Simulações LTspice (Casos `01`–`14`): `../Projeto 3 - HW/Projeto3-CM5-RP2040-MZM/docs/relatorios/Relatorio_LTspice_CM5_RP2040_MZM.docx`
  - Netlist e Pinout Oficial R6: `../Projeto 3 - HW/Projeto3-CM5-RP2040-MZM/hardware/altium/Conectividade_pinos_R6.csv`
  - BOM da Placa e do Sistema R6: `../Projeto 3 - HW/Projeto3-CM5-RP2040-MZM/hardware/altium/BOM_PCB_R6.csv` e `BOM_Sistema_R6.csv`

---

## 3. Arquitetura de Hardware (Revisão R6) e Regras Críticas de Segurança

1. **Supervisão (`MOD_CM5`) + Tempo Real (`U300`):**
   - **CM5 (`CM5102016`):** 2 GB RAM, 16 GB eMMC onboard (sem microSD na placa; gravação via USB Device `J102` com jumper `JP100` fechado + `rpiboot`).
   - **RP2040 (`U300` — Raspberry Pi Pico):** Controle determinístico a `1000 Hz`, conectado ao ADC e DAC via `SPI0` e ao CM5 via `UART0` (`115200 bps, 8N1`).
2. **Cadeia de Aquisição Óptica (`TIA.SchDoc`, `ADC.SchDoc`):**
   - Fotodiodo reverso em `J500` $\rightarrow$ TIA `OPA380` (`U500`, $R_f = 220\text{ k}\Omega$, $C_f = 100\text{ pF}$) referenciado a `VDARK = 0,2478 V` (`U501`) $\rightarrow$ Filtro Sallen-Key Butterworth de 2ª ordem (`U502`, $f_c \approx 232\text{ Hz}$, atraso de fase de $-5,77^\circ$ a $17\text{ Hz}$) $\rightarrow$ `PHOTO_ADC` no canal `AIN0` do `ADS1256IDB` (`U400`, 24 bits, $V_{\text{ref}} = 2,500\text{ V}$ de `U601`).
   - Equação do TIA: $V_{\text{TIA}} = 0,2478\text{ V} + 220\text{ k}\Omega \cdot I_{\text{PD}}$.
3. **Obrigatoriedade de `BUFEN = 1` e Teto de `2,60 V` no `ADS1256`:**
   - Os divisores de monitoramento `MON_I/Q/PHI` (`AIN1..AIN3`, $Z_{\text{th}} \approx 10,014\text{ k}\Omega$) são compartilhados com as entradas dos comparadores de janela `LM339B`. Sem o buffer interno do `ADS1256`, a impedância do ADC carrega o divisor em $\approx 6,26\%$ e altera o limiar de proteção.
   - **Regra mandatória:** Configurar sempre `STATUS = 0x06` (`ORDER=0, ACAL=1, BUFEN=1`) e `ADCON = 0x00` (`PGA=1`). Com `BUFEN=1`, a entrada máxima absoluta do ADC é `AVDD5 - 2,0 V` ($\ge 2,75\text{ V}$). O firmware impõe teto operacional em **`2,60 V`** ($I_{\text{PD}} \le 10,69\ \mu\text{A}$).
4. **Cadeia de Atuação Bipolar (`DAC_Reference.SchDoc`, `Bias_I/Q/PHI.SchDoc`):**
   - `DAC80504RTER` (`U600`, 16 bits, $0$ a $2,500\text{ V}$): `OUT0 = DAC_I`, `OUT1 = DAC_Q`, `OUT2 = DAC_PHI`, `OUT3 = TP600`.
   - Amplificador diferencial `OPA197` (`U700/U800/U900`) centrado em `VMID_DAC = 1,250 V` com ganho $-6,34\times$:
     $$V_{\text{DRV}} = -6,34 \cdot (V_{\text{DAC}} - 1,250\text{ V})$$
   - Código `32768` ($1,250\text{ V}$) $\Rightarrow 0,000\text{ V}$ de BIAS.
   - Impedância de saída em série: $R_{\text{out}} = 220\ \Omega$ (`R704/R804/R904`), filtro RC de $\approx 159\text{ Hz}$ e relé SPDT `G6K-2F-Y-DC5` (`K700/K800/K900`). Quando desarmado (NC), a saída externa `J700/J800/J900` fica aterrada via `1 kOhm` (`R705/R805/R905`).
5. **Supervisão Analógica (`LM339B`) e Watchdog Duplo (`CD74HCT123`):**
   - A excursão ideal do driver a vazio é $\pm 7,925\text{ V}$, mas a janela de hardware (`U1101`/`U1102`, `VLO = 0,2731 V`, `VHI = 2,2269 V`) derruba `FAULT_N` em **`-7,877 V` e `+7,849 V`**.
   - **Regra mandatória:** Saturação de software em **`[-7,50 V, +7,50 V]`** (ou menor, conforme limites do MZM) considerando $|\text{BIAS}_{\text{DC}}| + A_{\text{dither}}$.
   - Como os comparadores `LM339B` não possuem *latch* físico, qualquer pulso de baixa em `FAULT_N` (`GP6`) **deve ser travado em software (`FAULT_LATCHED`)** pela ISR do RP2040, derrubando `MCU_ARM = 0` (`GP4`) em `< 100 us` até comando explícito `CMD_CLEAR_FAULT`.
   - Os relés só fecham quando:
     $$\text{RELAY\_EN} = \text{WD\_MCU} \land \text{WD\_CM5} \land \text{MCU\_ARM} \land \text{FAULT\_N} \land \text{SW1000\_FECHADO}$$
     onde `WD_MCU` e `WD_CM5` exigem pulsos contínuos de `10 Hz` em `GP5` e `GPIO4` (monoestável `CD74HCT123` com $t_W \approx 450\text{ ms}$).

---

## 4. Pinout Resumido (Revisão R6)

### 4.1 Raspberry Pi CM5 (`MOD_CM5`)
| Pino BCM | Nome da Rede | Direção | Função |
| :--- | :--- | :--- | :--- |
| `GPIO2` / `GPIO3` | `CM5_I2C_SDA` / `SCL` | I/O | I2C1 para display local opcional (`J103`, pull-ups `4,7 kOhm`) |
| `GPIO4` | `CM5_HEARTBEAT` | Saída | Pulso de `10 Hz` para o watchdog de hardware (`U1000.2B`) |
| `GPIO14` | `UART_CM5_TX_MCU_RX` | Saída | UART TX para `GP1` do RP2040 (`115200 8N1`) |
| `GPIO15` | `UART_MCU_TX_CM5_RX` | Entrada | UART RX vindo de `GP0` do RP2040 (`115200 8N1`) |
| `GPIO17` | `CM5_ARM_REQ` | Saída | Permissão de arme do supervisor para o RP2040 (`GP7` via `R302`) |
| `GPIO26` | `CM5_SPARE_GPIO` | I/O | Pino reserva desconectado |

### 4.2 RP2040 (`U300` — Raspberry Pi Pico)
| Pino RP2040 | Nome da Rede | Direção | Função |
| :--- | :--- | :--- | :--- |
| `GP0` / `GP1` | `UART0 TX` / `RX` | Saída / Entrada | Link serial com CM5 (`GPIO15` / `GPIO14`, `115200 8N1`) |
| `GP2` | `ADC_RESET_N` | Saída | Reset do `ADS1256` (`U400`, ativo em `0`, pull-up `10 kOhm`) |
| `GP3` | `ADC_SYNC_N` | Saída | Sync/Power-down do `ADS1256` (ativo em `0`, pull-up `10 kOhm`) |
| `GP4` | `MCU_ARM` | Saída | Habilita relés de saída na porta AND `U1002` (iniciar sempre em `0`) |
| `GP5` | `MCU_HEARTBEAT` | Saída | Pulso de `10 Hz` para o watchdog de hardware (`U1000.1B`) |
| `GP6` | `FAULT_N` | Entrada (ISR) | Falha de janela/alimentação (coletor aberto ativo em `0`, pull-up `10 kOhm`) |
| `GP7` | `ARM_REQUEST` | Entrada | Solicitação de arme vinda do CM5 (`GPIO17`, pull-down `100 kOhm`) |
| `GP16` | `SPI0_MISO` | Entrada | MISO compartilhado (`ADS1256 DOUT` + `DAC80504 SDO`) |
| `GP17` | `ADC_CS_N` | Saída | Chip Select do `ADS1256` (`U400`, ativo em `0`, pull-up `10 kOhm`) |
| `GP18` | `SPI0_SCK` | Saída | Clock `SPI0` compartilhado ($\le 1,92\text{ MHz}$ durante acesso ao `ADS1256`) |
| `GP19` | `SPI0_MOSI` | Saída | MOSI compartilhado (`ADS1256 DIN` + `DAC80504 SDI`) |
| `GP20` | `DAC_CS_N` | Saída | Chip Select do `DAC80504` (`U600`, ativo em `0`, pull-up `10 kOhm`) |
| `GP21` | `DAC_LDAC_N` | Saída | Atualização síncrona dos canais do `DAC80504` (ativo em `0`) |
| `GP22` | `ADC_DRDY_N` | Entrada (ISR) | Data Ready do `ADS1256` (ativo em `0`, cadencia o laço de `1000 Hz`) |

---

## 5. Decisões Técnicas Aceitas ([`ADR-001`](Projeto%203%20-%20FW/docs/decisoes/ADR-001-arquitetura-firmware.md))

1. **Particionamento Dual-Core e IPC no RP2040 (Pico SDK em C/C++):**
   - **Core 0 (Tempo Real — 1000 Hz, em RAM via `copy_to_ram` / `__not_in_flash_func`):** Dono exclusivo de `SPI0` (`ADS1256` e `DAC80504`) e IRQ `ADC_DRDY_N` (`GP22`). Executa NCO de dither, leitura de `AIN0`, escrita no DAC, lock-in inteiro, PID, sweep e máquina de estados de controle. Nunca usa `printf`, `malloc`, mutex ou acesso à flash.
   - **Core 1 (Supervisão e Segurança):** Dono de `UART0` (`115200 8N1`), GPIOs de segurança e watchdog. Atende `FAULT_N` (`GP6`, prioridade máxima — separado de `DRDY` porque `IO_IRQ_BANK0` é única por núcleo) e `UART0` RX; executa parser, mapa de registradores, timeout de `300 ms`, `ARM_REQUEST` (`GP7`), `MCU_HEARTBEAT` (`GP5`) e só alimenta o watchdog interno (`200 ms`) se Core 0 e Core 1 estiverem progredindo. Nunca toca `SPI0`.
   - **IPC Estático (sem `malloc`):** `queue_t` para comandos Core 1 $\rightarrow$ Core 0 (drenados na fronteira do tick) e telemetria Core 0 $\rightarrow$ Core 1 (`100 Hz`, `queue_try_add` não bloqueante); `volatile uint32_t` alinhado para falha urgente; buffer estático em RAM para captura de diagnóstico ("grava e depois envia"). `stdio` de depuração deve ir para USB (`stdio_usb 1`, `stdio_uart 0`).
2. **Protocolo CM5 $\leftrightarrow$ RP2040 (`UART0` 115200 8N1):**
   - Quadro binário `0xAA 0x55` + `CRC-16/CCITT-FALSE` em unidades de engenharia `float32` (CLI ASCII coexistente se 1º byte for texto imprimível).
   - CM5 envia quadro válido/`PING` a cada $\le 100\text{ ms}$ (timeout no RP2040 em `300 ms`); timeout de ACK `50 ms`, até 3 tentativas e deduplicação por `SEQ` no RP2040. RP2040 envia `TELEMETRY_STREAM` a `20 Hz` e `ASYNC_ALARM` imediato em falhas.
3. **Aritmética Híbrida (Ponto Fixo + `float32`):**
   - **1000 Hz (laço rápido):** 100% inteiros — LUT `int16` Q15, amostras `int32` (24 bits), média deslizante exata de `1 s` (`1000` amostras) em acumuladores `int64` (`S += ref[n] * (x[n] - x[n-1000])`).
   - **$\le 100\text{ Hz}$ (camada lenta):** `float32` para rotação de fase por bin ($\phi_{\text{comp}}$), conversões, calibração, PID, sweep e telemetria. Uso de `double` proibido (`-Wdouble-promotion -fsingle-precision-constant`).
4. **Frequências de Dither e Amostragem do `ADS1256`:**
   - **Padrão IQ aceito:** **$f_I = 17\text{ Hz}$, $f_Q = 42\text{ Hz}$, $f_\Phi = 45\text{ Hz}$** (bins em `17, 34, 42, 45, 84, 90 Hz` — sem colisão de intermodulação até ordem 5 e $\ge 15\text{ Hz}$ da rede de `60 Hz`, validado por `docs/decisoes/verifica_dither.py`). Canal único (MVP) permanece em `17 Hz`.
   - Frequências inteiras (`5` a `100 Hz`), NCO por LUT de `1000` pontos com passo inteiro (`n·f mod 1000`), janela de `1 s` e validação anti-colisão no registrador `0x31`.
   - `AIN0` fixo a `1000 SPS` durante rastreamento; `AIN1..AIN3` (`MON_I/Q/PHI`) lidos a `60 SPS` sob demanda/inicialização/pós-falha. Simulador interno $\cos^2$ do MZM (`T13`) habilita validação sem hardware físico.

---

## 6. Divisão de Responsabilidades (Equipe de 2 Pessoas: A e B)

- **Responsável A (`area:cm5-linux` — Raspberry Pi CM5):**
  Daemon de supervisão (`CM5_HEARTBEAT` em `GPIO4`, `CM5_ARM_REQ` em `GPIO17`), codec e cliente mestre UART (`115200 8N1`), gerenciador de alarmes e logs pós-falha, backend FastAPI/WebSockets, Dashboard Web/GUI, datalogger contínuo em CSV/SQLite na eMMC, persistência de calibração e drivers de cooler (`J104`) e display I2C (`J103`).
- **Responsável B (`area:mcu-rp2040` — RP2040 Tempo Real):**
  HAL e mapa de pinos R6, boot seguro (`MCU_ARM = 0` em `GP4`), `MCU_HEARTBEAT` (`GP5`), ISR de `FAULT_N` (`GP6`, `< 100 us`) com latch de falha, drivers `SPI0` (`DAC80504` e `ADS1256` com `BUFEN=1`), síntese NCO de dither, demodulação síncrona lock-in ($1f/2f$), simulador MZM, varredura inicial (*coarse sweep*), controlador PI/PID com *anti-windup*, *hold* por perda óptica e máquina de estados.

---

## 7. Convenções de Código, Testes e Commits

- **Firmware RP2040 (`firmware-rp2040/`):** C11 / C++17 (Pico SDK + CMake), alocação 100% estática (`malloc`/`free` proibidos), laço de 1 kHz em RAM (`copy_to_ram` / `__not_in_flash_func`), `stdio_usb 1` e `stdio_uart 0`, compilar com `-Wdouble-promotion -fsingle-precision-constant` (proibido `double`), `clang-format` e testes unitários em host via CTest.
- **Software CM5 (`software-cm5/`):** Python 3.11+, tipagem explícita (`mypy`/`ruff`), testes automatizados via `pytest`.
- **Commits e Pull Requests:** Padrão *Conventional Commits* em português ou inglês técnico (`feat(mcu): ...`, `fix(cm5): ...`, `docs: ...`, `test(lockin): ...`), sempre referenciando o ID da Task/Issue (`Refs #T14`) e o requisito atendido (`RF-007`).
