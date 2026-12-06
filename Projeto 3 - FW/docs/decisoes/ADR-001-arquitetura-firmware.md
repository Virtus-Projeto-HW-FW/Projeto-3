# ADR-001 — Decisões de arquitetura do firmware (Passo 1)

- **Status:** Aceito — as 4 escolhas (divisão dos núcleos, UART 115200 com "grava e depois envia", aritmética híbrida e dither 17/42/45 Hz) foram feitas pela responsável em 2026-12-06, entre as opções apresentadas
- **Data:** 2026-12-06
- **Escopo:** RP2040 (Responsável B) e interface com o CM5 (Responsável A)
- **Substitui:** as marcações `[PROPOSTA / A CONFIRMAR]` de RF-006, RF-014, §5 e do registrador `0x31` em `REQUISITOS.md`

Este registro fecha três decisões antes de começar o código:

1. Como os processadores conversam (CM5 ↔ RP2040 e Core 0 ↔ Core 1 do RP2040).
2. Ponto fixo ou ponto flutuante.
3. Quais frequências de dither usar.

---

## Decisão 1 — Comunicação

### 1A. Divisão de trabalho entre os dois núcleos do RP2040

| | **Core 0 — tempo real** | **Core 1 — supervisão** |
| :--- | :--- | :--- |
| Dono de | `SPI0` (ADC e DAC), laço de 1 kHz | `UART0`, GPIOs de segurança, watchdog |
| Interrupções | `ADC_DRDY_N` (`GP22`) | `FAULT_N` (`GP6`, prioridade máxima), `UART0` RX |
| Faz | NCO de dither, leitura de `AIN0`, escrita no DAC, lock-in, PID, sweep, máquina de estados de controle | Parser do protocolo, mapa de registradores, timeout de 300 ms, `ARM_REQUEST` (`GP7`), heartbeat `GP5`, alimentação do watchdog |
| Nunca faz | `printf`, `malloc`, esperar mutex, acessar flash | Acessar `SPI0` |

**Por quê:**

- **Só o Core 0 toca o `SPI0`.** O requisito §2.5 aceita "transações concentradas em um único núcleo". Assim não há mutex no barramento e nenhuma espera dentro do laço de 1 ms. Leituras de `AIN1..AIN3` pedidas pelo CM5 viram um comando que o Core 0 executa.
- **`FAULT_N` fica no Core 1.** No RP2040 todos os pinos do banco 0 compartilham **uma** interrupção por núcleo (`IO_IRQ_BANK0`), com uma única prioridade. Se `FAULT_N` e `DRDY` ficassem no mesmo núcleo, a falha poderia esperar o tratamento do `DRDY` terminar. Com `FAULT_N` no Core 1, a ISR só faz `MCU_ARM = 0` (escrita atômica no SIO, poucos µs) e liga um flag. O Core 0 vê o flag no próximo tick e põe os DACs em *mid-scale* (≤ 2 ms, atende RNF-002). O hardware (`U1001`/`Q1000`) já corta os relés em < 1 µs de forma independente.
- **Watchdog duplo (RNF-004):** o Core 0 incrementa um contador a cada tick. O Core 1 só alimenta o watchdog interno (200 ms) e só alterna o heartbeat `GP5` se o contador do Core 0 avançou **e** o próprio laço do Core 1 está vivo. Se qualquer um travar, o `GP5` para e o `U1000` desarma.

### 1B. Como os núcleos trocam dados

| Canal | Mecanismo | Regra |
| :--- | :--- | :--- |
| Comandos e configuração (Core 1 → Core 0) | `queue_t` do Pico SDK (`pico/util/queue.h`), fila de structs | Core 0 drena no **início** do tick, no máximo N itens por tick. Configuração nova é aplicada inteira na fronteira do tick, nunca no meio. |
| Telemetria (Core 0 → Core 1) | `queue_t`, profundidade ~8, snapshot a 100 Hz | Core 0 usa `queue_try_add` (nunca bloqueia). Se a fila estiver cheia, descarta e incrementa um contador de perdas. |
| Falha urgente (Core 1 → Core 0) | `volatile uint32_t` alinhado (leitura/escrita atômica no M0+) | Lido pelo Core 0 a cada tick. |
| Captura de diagnóstico (osciloscópio virtual, T12) | Buffer estático em RAM | Core 0 enche o buffer. Depois o Core 1 envia em pedaços pela UART. |

Regras gerais:

- **Tudo estático** (sem `malloc`).
- **Código do laço em RAM:** usar `pico_set_binary_type(firmware_rp2040 copy_to_ram)` enquanto o binário couber, ou `__not_in_flash_func` nas funções do laço. Isso evita que uma falta de cache da flash (XIP) atrase o tick e estoure o jitter de 50 µs (RNF-001).
- **O RP2040 não grava flash em operação.** A configuração mora no CM5 (RF-105) e é reenviada a cada boot, então não precisamos de `multicore_lockout`.
- A FIFO de hardware do SIO só é usada pelo `multicore_launch_core1()` no boot.

### 1C. CM5 ↔ RP2040

Camada física já fixada pelo hardware: `UART0` a 115200 8N1 (`GP0/GP1` ↔ `GPIO14/15`) mais os sinais discretos. Ficam decididos:

1. **Formato:** o quadro binário de `REQUISITOS.md` §5.1 (`0xAA 0x55`, CRC-16/CCITT-FALSE), já em `common/include/protocol_defs.h` e no codec Python do T03. Os valores trafegam em **unidades de engenharia `float32`** (V, µA, Hz), como no mapa de registradores.
2. **Papéis:** o CM5 é mestre. O RP2040 responde a cada pedido e também envia sozinho `TELEMETRY_STREAM` a 20 Hz e `ASYNC_ALARM` imediatamente quando há falha.
3. **Vida do link:** o CM5 manda um quadro válido (ou `PING`) pelo menos a cada 100 ms. O RP2040 declara `CM5_COMM_TIMEOUT` após 300 ms sem quadro válido (RNF-003). A telemetria de 20 Hz serve de sinal de vida no sentido contrário.
4. **Retransmissão segura:** timeout de ACK de 50 ms, até 3 tentativas. O RP2040 guarda o último `SEQ` executado. Um quadro repetido com o mesmo `SEQ` recebe o ACK de novo **sem executar outra vez**. Isso importa para comandos como `CMD_ARM_RELAYS`.
5. **Orçamento de banda:** 115200 bps ≈ 11,5 kB/s. A telemetria de 3 canais (~70 B × 20 Hz ≈ 1,4 kB/s) usa ~12 %. Mandar amostras de 1 kHz ao vivo não cabe (≥ 10 kB/s), por isso a captura de alta taxa é "grava e depois envia". Uma captura de 1 s leva ~1 s para subir, o que é aceitável. 115200 se mantém. Se a captura ficar lenta no futuro, dá para subir para 460800 sem mudar o protocolo.
6. **CLI ASCII:** continua possível na mesma UART. Se o primeiro byte for `0xAA`, é quadro binário. Se for texto imprimível, é uma linha de CLI.
7. **⚠ Ação imediata:** hoje `firmware-rp2040/CMakeLists.txt` liga `pico_enable_stdio_uart(... 1)`. Isso joga os `printf` na mesma `UART0` do protocolo binário e corrompe os quadros. Logs de depuração devem ir para a USB do Pico (`stdio_usb 1`, `stdio_uart 0`). Isso entra no T04/T05.

---

## Decisão 2 — Ponto fixo **e** float (híbrido, com fronteira clara)

| Camada | Taxa | Aritmética |
| :--- | :--- | :--- |
| NCO de dither, código do DAC, amostra do ADC, multiplicação e acumulação do lock-in | 1000 Hz | **Inteiros (ponto fixo)**: LUT `int16` Q15, amostra `int32` (24 bits), acumuladores `int64` |
| Saída do lock-in em diante: rotação de fase, conversão de unidades, calibração, PID, sweep, estimativa de Vπ, telemetria | ≤ 100 Hz | **`float32`** (rotinas otimizadas do Pico SDK) |

**Por quê:**

- **Exatidão no lock-in.** O filtro escolhido é uma média deslizante de exatamente 1 s (1000 amostras). Como a referência repete a cada 1000 amostras, a soma deslizante se atualiza com uma conta só: `S += ref[n] · (x[n] − x[n−1000])`. Basta um buffer circular de 1000 amostras (4 kB). Com inteiros essa soma é **exata para sempre**. Com `float` o erro de arredondamento se acumula como uma caminhada aleatória e o sinal de erro deriva depois de horas de operação, justamente no teste de estabilidade de 1 h (RF-104).
- **Testes iguais no PC e na placa (RNF-006).** Com inteiros o resultado no host é idêntico bit a bit ao do RP2040, então os testes unitários podem comparar valores exatos.
- **Float onde é confortável.** O RP2040 (Cortex-M0+) não tem FPU, e cada operação `float` custa dezenas de ciclos. A ≤ 100 Hz esse custo é irrelevante, e o PID e as conversões ficam legíveis e batem com os registradores `float32` do protocolo.
- **Orçamento de CPU (Core 0, 125 MHz, 125 000 ciclos por tick):** SPI ≈ 30–40 µs (ADC 24 bits a 1,92 MHz + DAC 3×24 bits). Lock-in inteiro de 3 canais (12 produtos de 64 bits) ≈ 15–20 µs. Sobra muita folga para a meta de ≤ 60 % do M8.
- **Proibir `double`:** compilar com `-Wdouble-promotion` e `-fsingle-precision-constant`.

---

## Decisão 3 — Frequências de dither: **I = 17 Hz, Q = 42 Hz, Φ = 45 Hz**

### O problema com 17 / 23 / 29 Hz

A curva do MZM é um cosseno, ou seja, não linear. O fotodetector vê então somas e diferenças das três frequências (intermodulação). Os 6 "bins" que o lock-in lê são 1f e 2f de cada canal. Com 17/23/29 (veja `verifica_dither.py 17 23 29`):

| Ordem | Produto | Cai em |
| :---: | :--- | :--- |
| **2** | 17 + 29 = **46 Hz** | **2f de Q** |
| 3 | 2·23 − 17 = **29 Hz** | 1f de Φ |
| 3 | 2·23 − 29 = **17 Hz** | 1f de I |
| 3 | 17 − 23 + 29 = **23 Hz** | 1f de Q |
| 4 | 17 + 2·23 − 29 = 34 Hz; −17 + 2·23 + 29 = 58 Hz | 2f de I; 2f de Φ |

As três frequências estão igualmente espaçadas (+6 Hz), o pior caso clássico para intermodulação. A colisão de **ordem 2** tem o mesmo tamanho do sinal 2f que queremos medir, então o *crosstalk* fica perto de **0 dB** (o requisito RF-014 pede ≤ −40 dB). Além disso, 2f de Φ = 58 Hz fica a só **2 Hz da rede de 60 Hz**.

### A escolha

Busca exaustiva nos inteiros de 11 a 45 Hz (script `verifica_dither.py`), com estes critérios:

- nenhum produto de ordem ≤ 5 cai sobre um bin (o primeiro só aparece na ordem 6, ~β⁶, desprezível);
- produtos de ordem ≤ 4 ficam a ≥ 3 Hz de qualquer bin;
- bins a ≥ 3 Hz entre si e a ≥ 15 Hz de 60 Hz;
- **manter 17 Hz no canal I**, para que o escopo Mínimo (RF-006, ensaio E08) não mude.

Resultado: **17 / 42 / 45 Hz** → bins em 17, 34, 42, 45, 84 e 90 Hz.

### Regras que vêm junto

- **Frequências inteiras em Hz, janela de 1 s.** Com 1000 amostras/s, qualquer par de frequências inteiras diferentes é ortogonal sobre 1 s. Por isso o registrador `DITHER_FREQ_HZ` (0x31) passa a aceitar só inteiros de 5 a 100 Hz. O firmware valida com o mesmo teste do script e recusa um conjunto que colida.
- **NCO por tabela de 1000 pontos com passo inteiro** (índice = `n·f mod 1000`) em vez do acumulador de fase de 32 bits. 17/1000 não é representável exatamente em 2³², então a fase não fecharia em 1 s e a ortogonalidade se perderia aos poucos. A referência de 2f usa o índice `2·n·f mod 1000` da mesma tabela.
- **Compensação de fase por bin, depois da demodulação:** o lock-in calcula as componentes em fase e em quadratura, e a rotação por φ_comp é feita em `float` na camada lenta. O atraso do filtro Sallen-Key de 232 Hz mais o do filtro sinc⁵ do ADC cresce com a frequência (≈ −6° em 17 Hz, ≈ −33° em 90 Hz só do Sallen-Key), por isso cada bin tem a sua fase calibrada. A atenuação em 90 Hz é ~0,1 dB, desprezível.
- O canal único (escopo Mínimo) continua em 17 Hz, sem mudança.

---

## Consequências e próximos passos

- `REQUISITOS.md` (RF-006, RF-014, registrador 0x31) e `ROADMAP.md` (T10, M8, T25, T26) foram atualizados neste mesmo PR para 17/42/45 Hz e LUT inteira.
- **T04/T05:** mover o `stdio` para a USB e criar o Core 1 com `FAULT_N`, UART e watchdog conforme 1A.
- **T10/T11:** NCO de 1000 pontos e laço do Core 0 em RAM.
- **T14:** soma deslizante inteira de 1 s + rotação de fase em float.
- **T06/T22 (CM5):** keep-alive de 100 ms, ACK de 50 ms com 3 tentativas e deduplicação por `SEQ`.
- **A confirmar na bancada:** o crosstalk real ≤ −40 dB com o MZM/IQ físico (E14/E16), e se a fase medida por bin bate com a estimativa acima.
