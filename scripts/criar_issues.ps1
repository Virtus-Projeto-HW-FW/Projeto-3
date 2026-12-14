#Requires -Version 5.1
<#
.SYNOPSIS
    Cria labels, milestones e issues do Roadmap de Firmware (Projeto 3 - BIAS MZM/IQ)
    no repositório GitHub Virtus-Projeto-HW-FW/Projeto-3 usando o GitHub CLI (gh).
.DESCRIPTION
    Script gerado na Etapa 3 do planejamento de firmware.
    Inclui:
    - 24 Labels (tipo, prioridade, área CM5/MCU, esforço, hardware/mock e milestone)
    - 10 Milestones (M0 a M9)
    - 30 Issues (T01 a T30) com descrição detalhada, requisitos rastreáveis,
      critérios de aceitação, dependências e checklist.
#>

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Repo = "Virtus-Projeto-HW-FW/Projeto-3"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " Provisionamento do GitHub: $Repo" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# Verifica autenticação do gh CLI
gh auth status | Out-Null

# -------------------------------------------------------------------------
# 1. CRIAÇÃO DE LABELS (24 labels)
# -------------------------------------------------------------------------
$Labels = @(
    # Tipo (5)
    @{ Name = "tipo:setup-ci";       Color = "cfd3d7"; Description = "Infraestrutura de repositório, build, HAL e CI" },
    @{ Name = "tipo:driver";         Color = "1d76db"; Description = "Drivers de periféricos (SPI, UART, GPIO, I2C, ADC, DAC)" },
    @{ Name = "tipo:controle-dsp";   Color = "5319e7"; Description = "Dither, demodulação lock-in, varredura, PID e simulador MZM" },
    @{ Name = "tipo:seguranca";      Color = "d93f0b"; Description = "Watchdog, janela de tensão, FAULT_N, relés e máquina de estados" },
    @{ Name = "tipo:validacao-docs"; Color = "0e8a16"; Description = "Ensaios de bancada (Seção 7.3 / E01-E19), GUI, logs e documentação" },

    # Prioridade / Escopo (2)
    @{ Name = "prioridade:minimo-mvp";     Color = "b60205"; Description = "Escopo mínimo obrigatório (1 canal MZM + proteções + supervisão)" },
    @{ Name = "prioridade:recomendado-iq"; Color = "fbca04"; Description = "Escopo recomendado (3 canais IQ simultâneos e extras)" },

    # Área / Responsável (3)
    @{ Name = "area:cm5-linux";  Color = "0052cc"; Description = "Responsável A: Software no Raspberry Pi CM5 (Linux, API, GUI, Logs)" },
    @{ Name = "area:mcu-rp2040"; Color = "006b75"; Description = "Responsável B: Firmware tempo real no RP2040 (ADC/DAC, Lock-in, PID)" },
    @{ Name = "area:ambos-ab";   Color = "c2e0c6"; Description = "Integração conjunta entre Responsável A (CM5) e Responsável B (RP2040)" },

    # Esforço (3)
    @{ Name = "esforco:P"; Color = "c5def5"; Description = "Esforço Pequeno (~2 a 4 horas)" },
    @{ Name = "esforco:M"; Color = "bfd4f2"; Description = "Esforço Médio (~1 a 2 dias)" },
    @{ Name = "esforco:G"; Color = "d4c5f9"; Description = "Esforço Grande (~3 a 5 dias)" },

    # Hardware / Simulação (1)
    @{ Name = "hw:mock-disponivel"; Color = "f9d0c4"; Description = "Interage com HW R6 mas possui alternativa em Simulação/Mock" },

    # Milestones (10)
    @{ Name = "milestone:M0"; Color = "ededed"; Description = "M0: Setup, Toolchain, HAL e CI" },
    @{ Name = "milestone:M1"; Color = "ededed"; Description = "M1: Bring-up, Watchdog e Link UART" },
    @{ Name = "milestone:M2"; Color = "ededed"; Description = "M2: Drivers DAC80504, ADS1256 e Calibração" },
    @{ Name = "milestone:M3"; Color = "ededed"; Description = "M3: Geração Digital de Dither e Aquisição 1 kHz" },
    @{ Name = "milestone:M4"; Color = "ededed"; Description = "M4: Demodulação Lock-In (1f/2f) e Simulador MZM" },
    @{ Name = "milestone:M5"; Color = "ededed"; Description = "M5: Busca Inicial, Controlador PID, Hold e Anti-Windup" },
    @{ Name = "milestone:M6"; Color = "ededed"; Description = "M6: Máquina de Estados, Alarmes e Proteções" },
    @{ Name = "milestone:M7"; Color = "ededed"; Description = "M7: Software CM5 (API, GUI e Datalogging)" },
    @{ Name = "milestone:M8"; Color = "ededed"; Description = "M8: Expansão 3 Canais IQ (Recomendado)" },
    @{ Name = "milestone:M9"; Color = "ededed"; Description = "M9: Testes de Validação em Bancada e Docs Finais" }
)

Write-Host "`n[1/3] Criando/atualizando $($Labels.Count) labels..." -ForegroundColor Yellow
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$TempJsonFile = [System.IO.Path]::GetTempFileName()

try {
    $ExistingLabelsJson = gh api "repos/$Repo/labels?per_page=100"
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao listar labels do repositório $Repo."
    }
    $ExistingLabels = @{}
    foreach ($el in ($ExistingLabelsJson | ConvertFrom-Json)) {
        $ExistingLabels[$el.name] = $true
    }

    foreach ($lbl in $Labels) {
        $Payload = @{
            name        = $lbl.Name
            color       = $lbl.Color
            description = $lbl.Description
        } | ConvertTo-Json -Depth 3 -Compress
        [System.IO.File]::WriteAllText($TempJsonFile, $Payload, $Utf8NoBom)

        if ($ExistingLabels.ContainsKey($lbl.Name)) {
            Write-Host "  -> Atualizando Label: $($lbl.Name)"
            $EncodedName = [System.Uri]::EscapeDataString($lbl.Name)
            gh api "repos/$Repo/labels/$EncodedName" --method PATCH --input $TempJsonFile | Out-Null
        } else {
            Write-Host "  -> Criando Label: $($lbl.Name)"
            gh api "repos/$Repo/labels" --method POST --input $TempJsonFile | Out-Null
        }
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao criar/atualizar a label '$($lbl.Name)' (exit code $LASTEXITCODE)."
        }
    }

    # -------------------------------------------------------------------------
    # 2. CRIAÇÃO / ATUALIZAÇÃO DE MILESTONES (10 milestones)
    # -------------------------------------------------------------------------
    $Milestones = @(
        @{ Title = "M0 - Setup, Toolchain, HAL e CI";                          Description = "Estrutura do repositório, CMake + Pico SDK, ambiente Python/pytest no CM5, cabeçalhos R6, protocolo base e GitHub Actions." },
        @{ Title = "M1 - Bring-up, Watchdog e Link UART";                      Description = "Boot em estado seguro (MCU_ARM=0), heartbeats de 10 Hz (GP5 e GPIO4) para o CD74HCT123 e comunicação UART 115200 8N1 CM5 <-> RP2040." },
        @{ Title = "M2 - Drivers DAC80504, ADS1256 e Calibracao";              Description = "Drivers SPI0 compartilhados para DAC80504 (16-bit) e ADS1256 (24-bit com BUFEN=1 obrigatório e teto de 2,60 V), calibração e I2C/Fan." },
        @{ Title = "M3 - Geracao Digital de Dither e Aquisicao 1 kHz";         Description = "Síntese digital NCO de dither senoidal somado ao BIAS DC e laço determinístico de 1000 Hz sincronizado a ADC_DRDY_N (GP22)." },
        @{ Title = "M4 - Demodulacao Lock-In (1f/2f) e Simulador MZM";         Description = "Demodulação síncrona em fase/quadratura (1f e 2f) com compensação de fase do Sallen-Key e simulador matemático cos^2 do MZM." },
        @{ Title = "M5 - Busca Inicial, Controlador PID, Hold e Anti-Windup";  Description = "Varredura automática (Coarse Sweep), seleção de Mín/Máx/Quadratura, controlador PI/PID com anti-windup e congelamento (HOLD) por perda óptica." },
        @{ Title = "M6 - Maquina de Estados, Alarmes e Protecoes";             Description = "Máquina de estados determinística no RP2040, ISR de FAULT_N (<100 us), diagnóstico pós-falha via MON_I/Q/PHI e gerenciador de alarmes no CM5." },
        @{ Title = "M7 - Software CM5 (API, GUI e Datalogging)";               Description = "Backend FastAPI/WebSocket, Dashboard GUI/Web para operação local/remota e datalogger contínuo em CSV/SQLite na eMMC." },
        @{ Title = "M8 - Expansao 3 Canais IQ (Recomendado)";                  Description = "Operação simultânea dos 3 canais (I, Q e PHI) com dithers ortogonais (17 Hz, 42 Hz, 45 Hz — ADR-001), 3 lock-ins e controle coordenado IQ." },
        @{ Title = "M9 - Testes de Validacao em Bancada e Docs Finais";        Description = "Execução automatizada e documentada do Plano Mínimo de Testes (Seção 7.3) e Ensaios de Bancada (E01 a E19) + documentação final." }
    )

    Write-Host "`n[2/3] Criando/atualizando $($Milestones.Count) milestones..." -ForegroundColor Yellow
    $ExistingMilestonesJson = gh api "repos/$Repo/milestones?state=all&per_page=100"
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao listar milestones do repositório $Repo (exit code $LASTEXITCODE)."
    }
    $ExistingMilestones = $ExistingMilestonesJson | ConvertFrom-Json
    $MilestoneNumbers = @{}
    foreach ($m in $ExistingMilestones) {
        $MilestoneNumbers[$m.title] = $m.number
    }

    foreach ($ms in $Milestones) {
        $MsPayload = @{
            title       = $ms.Title
            state       = "open"
            description = $ms.Description
        } | ConvertTo-Json -Depth 3 -Compress
        [System.IO.File]::WriteAllText($TempJsonFile, $MsPayload, $Utf8NoBom)

        if ($MilestoneNumbers.ContainsKey($ms.Title)) {
            $MsNum = $MilestoneNumbers[$ms.Title]
            Write-Host "  -> Atualizando Milestone #$MsNum`: $($ms.Title)"
            gh api "repos/$Repo/milestones/$MsNum" --method PATCH --input $TempJsonFile | Out-Null
        } else {
            Write-Host "  -> Criando Milestone: $($ms.Title)"
            $CreatedMs = gh api "repos/$Repo/milestones" --method POST --input $TempJsonFile | ConvertFrom-Json
            $MilestoneNumbers[$ms.Title] = $CreatedMs.number
        }
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao criar/atualizar o milestone '$($ms.Title)' (exit code $LASTEXITCODE)."
        }
    }
}
finally {
    if (Test-Path $TempJsonFile) {
        Remove-Item $TempJsonFile -Force
    }
}

# -------------------------------------------------------------------------
# 3. DEFINIÇÃO E CRIAÇÃO DAS 30 ISSUES (T01 a T30)
# -------------------------------------------------------------------------
$Issues = @(
    @{
        Title = "[T01] Estruturar repositório, build CMake/Pico SDK, ambiente Python e pipeline CI"
        Milestone = "M0 - Setup, Toolchain, HAL e CI"
        Labels = @("tipo:setup-ci", "prioridade:minimo-mvp", "area:ambos-ab", "esforco:P", "milestone:M0")
        Body = @"
## Descrição
Estruturar a árvore de diretórios do repositório de firmware (`firmware-rp2040/`, `software-cm5/`, `common/`, `tests/`), configurar o sistema de build CMake + Pico SDK para o RP2040 (`U300`), configurar o projeto Python (`pyproject.toml`, `pytest`, `ruff`) para o Raspberry Pi CM5 (`MOD_CM5`) e criar o workflow de Integração Contínua no GitHub Actions.

## Rastreabilidade
- **Requisitos:** `RNF-006` (Testabilidade e Testes Unitários/Integrados)
- **Referência PDF:** Seções 7.2 e 10 (`Propostas_Projetos_PCB_Fotonica_v1_1.pdf`)
- **Responsável Sugerido:** A e B (`area:ambos-ab`) | **Esforço:** P
- **Dependências:** Nenhuma (Task inicial)

## Critérios de Aceitação
- [ ] Árvore de diretórios criada com separação clara entre `firmware-rp2040/`, `software-cm5/`, `common/` e `tests/`.
- [ ] Build do RP2040 gera artefato `.uf2` e executa testes unitários em host via CMake/CTest.
- [ ] Projeto Python do CM5 executa `pytest` sem erros.
- [ ] Workflow `.github/workflows/ci.yml` executa build + testes automaticamente a cada push/PR.
"@
    },
    @{
        Title = "[T02] Criar mapa de pinos R6 (pinout_r6.h / hw_constants.py) e interfaces da HAL com suporte a mocks"
        Milestone = "M0 - Setup, Toolchain, HAL e CI"
        Labels = @("tipo:setup-ci", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:P", "milestone:M0")
        Body = @"
## Descrição
Codificar em cabeçalhos compartilhados (`common/pinout_r6.h` e `software-cm5/hw_constants.py`) todas as atribuições de pinos e constantes elétricas da Revisão R6 (`Conectividade_pinos_R6.csv` e Apêndice C do `Relatorio_CM5_RP2040_MZM.docx`), além de definir os contratos da camada de abstração de hardware (`hal_spi`, `hal_gpio`, `hal_uart`, `hal_time`) para permitir injeção de mocks em testes no PC.

## Rastreabilidade
- **Requisitos:** `RF-001`, `RNF-005`, `RNF-006`
- **Referência Hardware:** `Conectividade_pinos_R6.csv` (`CM5_GPIO.SchDoc`, `MCU_RP2040.SchDoc`, `Safety_Window.SchDoc`)
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** P
- **Dependências:** `T01`

## Critérios de Aceitação
- [ ] Todos os GPIOs do RP2040 (`GP0..GP7`, `GP16..GP22`) e do CM5 (`GPIO2, 3, 4, 14, 15, 17, 26`) mapeados com direção e nível ativo exatos.
- [ ] Constantes elétricas documentadas no código: `VDARK = 0.2478 V`, `R_TIA = 220 kOhm`, ganho diferencial `6.34`, janela de hardware `[-7.877 V, +7.849 V]`, clamp de software `[-7.50 V, +7.50 V]` e teto do ADC `2.60 V`.
- [ ] Interfaces `hal_*` compilam tanto para o alvo RP2040 quanto para o host x86/ARM com mocks em memória.
"@
    },
    @{
        Title = "[T03] Implementar biblioteca comum do protocolo CM5 <-> RP2040 (framing binário, CRC-16 e CLI ASCII)"
        Milestone = "M0 - Setup, Toolchain, HAL e CI"
        Labels = @("tipo:driver", "prioridade:minimo-mvp", "area:cm5-linux", "esforco:M", "milestone:M0")
        Body = @"
## Descrição
Implementar o codec do protocolo de comunicação serial entre CM5 e RP2040 (em C para o RP2040 e em Python para o CM5), suportando quadros binários (`SOF = 0xAA 0x55`, `MSG_TYPE`, `SEQ`, `REG_OR_CMD`, `LEN`, `PAYLOAD`, `CRC-16/CCITT-FALSE`) e comandos ASCII de diagnóstico para uso rápido nos ensaios de bancada.

## Rastreabilidade
- **Requisitos:** `RF-102`, `RNF-006`
- **Referência PDF / HW:** Seções 7.2 e 8 do PDF; Seção 4 de `Ensaios_de_Bancada_CM5_Photonic_Bias.docx`
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** M
- **Dependências:** `T01`

## Critérios de Aceitação
- [ ] Parser e serializador em C e Python interoperam com os mesmos vetores de teste de CRC-16.
- [ ] Testes unitários validam 100% de rejeição para bytes corrompidos, truncados ou com `LEN > 64`.
- [ ] Mapa de registradores (`0x00` a `0x53`) e comandos (`0x01` a `0x09`) definidos em arquivo único de constantes.
"@
    },
    @{
        Title = "[T04] Implementar boot seguro de GPIOs no RP2040, MCU_HEARTBEAT (10 Hz) e watchdog interno"
        Milestone = "M1 - Bring-up, Watchdog e Link UART"
        Labels = @("tipo:seguranca", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "hw:mock-disponivel", "milestone:M1")
        Body = @"
## Descrição
Implementar a rotina de inicialização segura do RP2040 garantindo `MCU_ARM = 0` (`GP4`) desde o primeiro ciclo de boot, `ADC_CS_N = 1` (`GP17`), `DAC_CS_N = 1` (`GP20`), configuração de `FAULT_N` (`GP6`) e `ARM_REQUEST` (`GP7`) como entradas, mover logs `stdio` para USB (`stdio_usb 1`, `stdio_uart 0` — liberando `UART0` para o protocolo binário), iniciar Core 1 com geração de `MCU_HEARTBEAT` a 10 Hz (`GP5`, 50% duty cycle) para o monoestável `CD74HCT123` (`U1000`) e watchdog interno de 200 ms condicionado ao avanço de Core 0 e Core 1 (ADR-001).

## Rastreabilidade
- **Requisitos:** `RF-001`, `RF-002`, `RNF-003`, `RNF-004`
- **Referência PDF / HW:** Seção 7.3 (Teste 5); Ensaios de Bancada `E05`, `E06`, `E12` (`Safety_Watchdog.SchDoc`)
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T02`

## Critérios de Aceitação
- [ ] No power-up, `GP4` (`MCU_ARM`) inicia em `0` sem glitch, mantendo `RELAY_EN = 0` e os relés `K700..K900` em estado seguro (1 kOhm para GND).
- [ ] `GP5` (`MCU_HEARTBEAT`) gera onda quadrada de `10.0 Hz +/- 0.2 Hz` apenas enquanto os dois núcleos reportarem sanidade.
- [ ] Simulação de travamento do loop principal cessa `GP5` e reinicia o RP2040 em estado seguro (`IDLE_SAFE`).
"@
    },
    @{
        Title = "[T05] Implementar servidor UART0 no RP2040 (115200 8N1), timeout de 300 ms e bootloader seguro"
        Milestone = "M1 - Bring-up, Watchdog e Link UART"
        Labels = @("tipo:driver", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "hw:mock-disponivel", "milestone:M1")
        Body = @"
## Descrição
Implementar no Core 1 do RP2040 o serviço de comunicação `UART0` (`GP0` TX, `GP1` RX a `115200 bps, 8N1`) integrado ao parser do protocolo (`T03`) e à fila estática `queue_t` para troca de comandos/telemetria com o Core 0, respondendo a leituras/escritas de registradores com deduplicação por `SEQ`, monitorando timeout de comunicação com o CM5 (desarma `MCU_ARM = 0` se ficar `> 300 ms` sem pacote válido quando armado) e tratando o comando `CMD_ENTER_BOOTLOADER` (`reset_usb_boot`) (ADR-001).

## Rastreabilidade
- **Requisitos:** `RF-102`, `RNF-003`, `RNF-007`
- **Referência PDF / HW:** Seções 7.2 e 8 do PDF; Ensaios `E06` e `E12`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T03`, `T04`

## Critérios de Aceitação
- [ ] Comunicação UART 115200 8N1 responde a `READ_REG`/`WRITE_REG`/`EXEC_CMD` em `< 5 ms`.
- [ ] Se o cabo/processo UART do CM5 for interrompido por `> 300 ms` durante operação armada, o RP2040 força `MCU_ARM = 0` (`GP4`) e registra flag `CM5_COMM_TIMEOUT`.
- [ ] Comando `CMD_ENTER_BOOTLOADER` é rejeitado se o sistema não estiver em `IDLE_SAFE` (`MCU_ARM == 0`).
"@
    },
    @{
        Title = "[T06] Implementar daemon systemd no CM5 para CM5_HEARTBEAT (GPIO4), CM5_ARM_REQ (GPIO17) e cliente UART/PTY"
        Milestone = "M1 - Bring-up, Watchdog e Link UART"
        Labels = @("tipo:seguranca", "prioridade:minimo-mvp", "area:cm5-linux", "esforco:M", "hw:mock-disponivel", "milestone:M1")
        Body = @"
## Descrição
Desenvolver o serviço de supervisão de baixo nível no Raspberry Pi CM5 que controla `GPIO4` (`CM5_HEARTBEAT` a 10 Hz para o monoestável `U1000.2B`) e `GPIO17` (`CM5_ARM_REQ`), gerencia a porta serial `/dev/ttyAMA0` (115200 8N1) com keep-alive/PING a cada `100 ms`, timeout de ACK de `50 ms` com até 3 tentativas e deduplicação por `SEQ` (ADR-001), e oferece um modo de emulação via pseudo-terminal (`--mock-pty`) para desenvolvimento no PC/CM5 antes da chegada da placa física.

## Rastreabilidade
- **Requisitos:** `RF-101`, `RF-102`, `RNF-003`, `RNF-004`
- **Referência PDF / HW:** Seção 7.2 e 8; Ensaios `E06` e `E12` (`CM5_GPIO.SchDoc`, `Safety_Watchdog.SchDoc`)
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** M
- **Dependências:** `T03`

## Critérios de Aceitação
- [ ] Serviço inicia com `CM5_ARM_REQ = 0` (`GPIO17`) e pulsa `CM5_HEARTBEAT` (`GPIO4`) a 10 Hz.
- [ ] Encerramento normal ou abrupto (`SIGKILL`/exceção) do daemon cessa os pulsos em `GPIO4`, fazendo o hardware desarmar `WD_CM5` em `<= 450 ms`.
- [ ] Modo `--mock-pty` permite rodar toda a pilha de software do CM5 em qualquer máquina Linux/Windows sem hardware conectado.
"@
    },
    @{
        Title = "[T07] Implementar driver SPI0 para o DAC80504 (U600) com atualização síncrona LDAC e clamp em +-7,50 V"
        Milestone = "M2 - Drivers DAC80504, ADS1256 e Calibracao"
        Labels = @("tipo:driver", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "hw:mock-disponivel", "milestone:M2")
        Body = @"
## Descrição
Implementar o driver do DAC de 4 canais e 16 bits `DAC80504RTER` (`U600`) no barramento `SPI0` (`GP16/18/19`, `DAC_CS_N = GP20`, `DAC_LDAC_N = GP21`), incluindo verificação de comunicação por leitura SDO, inicialização em *mid-scale* (`32768` -> `1,250 V` -> `0,000 V` de BIAS), conversão de Volts para código considerando o ganho diferencial de `6,34x` e a carga $R_L$ em série com $220\ \Omega$, e saturação rígida em `+-7,50 V` para nunca atingir os limiares de `-7,877 V / +7,849 V` dos comparadores `LM339B`.

## Rastreabilidade
- **Requisitos:** `RF-001`, `RF-003`, `RF-005`, `RNF-005`
- **Referência PDF / HW:** Seção 7.2 e 7.3 (Teste 1); Ensaios `E07` e `E16` (`DAC_Reference.SchDoc`, `Bias_I/Q/PHI.SchDoc`)
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T02`, `T04`

## Critérios de Aceitação
- [ ] Funções de conversão $V_{\text{BIAS}} \leftrightarrow D_{\text{DAC}}$ testadas unitariamente em toda a faixa com e sem compensação de carga $R_L$.
- [ ] Qualquer tentativa de comandar tensão fora de `[CH_LIMIT_MIN_V, CH_LIMIT_MAX_V]` ou de `[-7.50 V, +7.50 V]` sofre clamp imediato e levanta a flag `SW_CLAMP_HIT`.
- [ ] Pulso em `DAC_LDAC_N` (`GP21`) atualiza sincronicamente os canais ativos.
"@
    },
    @{
        Title = "[T08] Implementar driver SPI0 para o ADS1256 (U400) com BUFEN=1 obrigatório, árbitro SPI0 e teto de 2,60 V"
        Milestone = "M2 - Drivers DAC80504, ADS1256 e Calibracao"
        Labels = @("tipo:driver", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:G", "hw:mock-disponivel", "milestone:M2")
        Body = @"
## Descrição
Implementar o driver do ADC Delta-Sigma de 24 bits `ADS1256IDB` (`U400`, cristal `7,680 MHz`, `ADC_CS_N = GP17`, `ADC_DRDY_N = GP22`, `ADC_RESET_N = GP2`, `ADC_SYNC_N = GP3`) compartilhando `SPI0` com o `DAC80504`. Deve impor obrigatoriamente `STATUS = 0x06` (`ORDER=0, ACAL=1, BUFEN=1`) e `ADCON = 0x00` (`PGA=1`) conforme Apêndice C do relatório de hardware, executar `SELFOCAL`, ler `AIN0` (`PHOTO_ADC`) a `1000 SPS` (`DRATE=0xA1`) por interrupção de `DRDY` e ler `AIN1..AIN3` (`MON_I/Q/PHI`) a `60 SPS` (`DRATE=0x72`) sob demanda quando fora do rastreamento lock-in.

## Rastreabilidade
- **Requisitos:** `RF-004`, `RF-005`, `RNF-001`, `RNF-005`
- **Referência PDF / HW:** Seção 7.2; Apêndice C de `Relatorio_CM5_RP2040_MZM.docx`; Ensaios `E09` e `E10` (`ADC.SchDoc`, `TIA.SchDoc`)
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** G
- **Dependências:** `T02`, `T07`

## Critérios de Aceitação
- [ ] Inicialização grava e confere por leitura `STATUS = 0x06` (`BUFEN=1`) e `ADCON = 0x00` (`PGA=1`), respeitando clock SPI `<= 1.92 MHz` e atraso $t_6 \ge 6.5\ \mu\text{s}$.
- [ ] Árbitro SPI0 impede qualquer colisão entre transações do `ADS1256` (`GP17`) e do `DAC80504` (`GP20`).
- [ ] Se a tensão lida em `AIN0` ultrapassar o teto operacional de `2.60 V`, a flag `ADC_OVER_2V6` é acionada imediatamente.
"@
    },
    @{
        Title = "[T09] Implementar persistência de calibração, controle de cooler (J104) e driver de display I2C opcional (J103) no CM5"
        Milestone = "M2 - Drivers DAC80504, ADS1256 e Calibracao"
        Labels = @("tipo:driver", "prioridade:recomendado-iq", "area:cm5-linux", "esforco:M", "hw:mock-disponivel", "milestone:M2")
        Body = @"
## Descrição
Implementar no CM5 o módulo de persistência de parâmetros de calibração e configuração em arquivo JSON/TOML validado por checksum na eMMC (aplicando-os ao RP2040 no boot), o monitoramento térmico da CPU e da ventoinha PWM em `J104` (`CM5_FAN_PWM`/`CM5_FAN_TACH`) e o driver opcional para display OLED I2C em `J103` (`GPIO2`/`GPIO3`).

## Rastreabilidade
- **Requisitos:** `RF-005`, `RF-105`, `RF-106`, `RNF-008`
- **Referência PDF / HW:** Seção 7.2 do PDF; `CM5_GPIO.SchDoc` (`J103`, `J104`)
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** M
- **Dependências:** `T06`

## Critérios de Aceitação
- [ ] Perfis de calibração (`VDARK`, ganhos/offsets por canal, $R_L$, limites de tensão e ganhos PID) são salvos de forma atômica e restaurados após reboot.
- [ ] Driver I2C detecta automaticamente a presença ou ausência do display em `J103` sem interromper o serviço caso o display não esteja conectado.
"@
    },
    @{
        Title = "[T10] Implementar síntese digital NCO de dither senoidal e soma segura ao BIAS DC no RP2040"
        Milestone = "M3 - Geracao Digital de Dither e Aquisicao 1 kHz"
        Labels = @("tipo:controle-dsp", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "milestone:M3")
        Body = @"
## Descrição
Implementar no RP2040 o gerador digital de *dither* baseado em LUT senoidal inteira `int16` Q15 de `1000` pontos com passo inteiro (`n·f mod 1000`, ADR-001), permitindo configurar frequência inteira (`5` a `100 Hz`, padrão `17 Hz`, com validação anti-colisão), amplitude (padrão `20 mV` pico na saída do driver $\approx \pm 83\text{ LSB}$) e fase, somando-o ao nível DC de BIAS com verificação de limites ($|\text{BIAS}_{\text{DC}}| + A_{\text{dither}} \le V_{\text{lim}}$) e exportando as referências inteiras de `1f` e `2f` (`2·n·f mod 1000`) para o demodulador lock-in.

## Rastreabilidade
- **Requisitos:** `RF-006`, `RNF-001`, `RNF-005`
- **Referência PDF / HW:** Seção 7.1, 7.2 e 7.3 (Teste 1); Ensaio `E08` e Simulação LTspice `02`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T07`

## Critérios de Aceitação
- [ ] A `1000 Hz` de taxa de atualização, a senoide de `17 Hz` apresenta distorção harmônica total (THD) digital desprezível (`< -60 dB`) e passo exato de fase.
- [ ] Quando o BIAS DC se aproxima do limite configurado, a soma `DC + dither` nunca ultrapassa o clamp de segurança nem causa *wrap-around* no código de 16 bits do DAC.
"@
    },
    @{
        Title = "[T11] Implementar laço determinístico de 1000 Hz no Core 0 sincronizado a ADC_DRDY_N (GP22)"
        Milestone = "M3 - Geracao Digital de Dither e Aquisicao 1 kHz"
        Labels = @("tipo:controle-dsp", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "hw:mock-disponivel", "milestone:M3")
        Body = @"
## Descrição
Implementar no Core 0 do RP2040 (executando em RAM via `copy_to_ram` / `__not_in_flash_func`, sem `malloc`/`printf`/mutex — ADR-001) o escalonador de tempo real de `1000 Hz` (período de `1,000 ms`) engatilhado pela borda de descida de `ADC_DRDY_N` (`GP22`, ou por timer de hardware de 1 ms quando em modo simulador sem ADC físico). Em cada ciclo de 1 ms, o Core 0 deve: (1) drenar comandos da fila `queue_t`, (2) ler a amostra de 24 bits de `AIN0` (`PHOTO_ADC`) via `SPI0`, (3) calcular o próximo passo do dither/lock-in/controle e (4) escrever o novo código no `DAC80504` e pulsar `DAC_LDAC_N` (`GP21`).

## Rastreabilidade
- **Requisitos:** `RF-003`, `RF-004`, `RF-006`, `RNF-001`
- **Referência PDF / HW:** Seção 7.2 e 8; Ensaios `E08` e `E13`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T08`, `T10`

## Critérios de Aceitação
- [ ] Tempo total de execução da rotina de 1 kHz (leitura ADC + DSP + escrita DAC) medido em ciclos de clock é `< 400 us`, deixando `> 60%` de margem no Core 0.
- [ ] Jitter entre aquisições consecutivas é `<= 50 us`.
"@
    },
    @{
        Title = "[T12] Adicionar controle de dither e captura de forma de onda (osciloscópio virtual) na API UART do CM5"
        Milestone = "M3 - Geracao Digital de Dither e Aquisicao 1 kHz"
        Labels = @("tipo:driver", "prioridade:minimo-mvp", "area:cm5-linux", "esforco:P", "milestone:M3")
        Body = @"
## Descrição
Estender o cliente Python no CM5 e o servidor UART no RP2040 para permitir configurar em tempo real os parâmetros de dither (`DITHER_EN`, `DITHER_FREQ_HZ`, `DITHER_AMP_V`, `DITHER_PHASE_DEG`) e requisitar janelas de captura de amostras brutas de `PHOTO_ADC` e `DAC_CODE` para inspeção visual da modulação de 17 Hz na GUI e nos scripts de bancada.

## Rastreabilidade
- **Requisitos:** `RF-006`, `RF-102`
- **Referência PDF / HW:** Seção 7.3 (Teste 1); Ensaio `E08`
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** P
- **Dependências:** `T05`, `T06`, `T10`

## Critérios de Aceitação
- [ ] Comandos de alteração de frequência/amplitude de dither são aplicados sem glitch de fase no NCO.
- [ ] Captura de buffer diagnóstico permite plotar pelo menos 3 ciclos completos de 17 Hz (`~180 amostras` a 1 kHz).
"@
    },
    @{
        Title = "[T13] Implementar Simulador Interno da Função de Transferência do MZM (1 canal e 3 canais IQ)"
        Milestone = "M4 - Demodulacao Lock-In (1f/2f) e Simulador MZM"
        Labels = @("tipo:controle-dsp", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "hw:mock-disponivel", "milestone:M4")
        Body = @"
## Descrição
Implementar o modelo matemático da função de transferência eletro-óptica do MZM (`mzm_sim.c` embarcado no RP2040 e `mzm_sim.py` no CM5), calculando a fotocorrente e a tensão na saída do TIA (`VDARK = 0,2478 V` + `220 kOhm * I_PD`) e do filtro Sallen-Key de 2ª ordem (`232 Hz`, atraso de fase de `-5,77°` a `17 Hz`) a partir da tensão instantânea comandada no DAC, incluindo parâmetros ajustáveis de $V_\pi$ (padrão `4,0 V`), fase inicial $\phi_0$, deriva térmica lenta $V_{\text{drift}}(t)$ e ruído gaussiano.

## Rastreabilidade
- **Requisitos:** `RF-013`, `RNF-006`
- **Referência PDF / HW:** Seção 7.1 e 7.3; Simulações LTspice `02`, `13` e `14` (`Relatorio_LTspice_CM5_RP2040_MZM.docx`)
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T02`

## Critérios de Aceitação
- [ ] Quando `CMD_SET_SIM_MODE` está ativo no RP2040, o loop de 1 kHz alimenta o demodulador lock-in com a saída do simulador `mzm_sim` no lugar do `ADS1256` físico.
- [ ] Curva estática $V_{\text{PHOTO}} \times V_{\text{BIAS}}$ reproduz fielmente os valores do Relatório LTspice (`VDARK = 0.248 V` no nulo e `2.008 V` para $I_{\text{PD}} = 8\ \mu\text{A}$ no pico).
"@
    },
    @{
        Title = "[T14] Implementar demodulador síncrono Lock-In digital (1f e 2f) e filtros passa-baixas no RP2040"
        Milestone = "M4 - Demodulacao Lock-In (1f/2f) e Simulador MZM"
        Labels = @("tipo:controle-dsp", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:G", "milestone:M4")
        Body = @"
## Descrição
Implementar no RP2040 o bloco de demodulação síncrona (*lock-in amplifier*) com aritmética híbrida (ADR-001): a `1000 Hz` no Core 0, multiplicação inteira (`int16` Q15 × amostra `int32` de 24 bits) e média deslizante exata de `1 s` (`1000` amostras em buffer circular de `4 kB` com acumuladores `int64`: `S += ref[n] * (x[n] - x[n-1000])`); na camada lenta (`<= 100 Hz`), rotação de fase por bin ($\phi_{\text{comp}}$) em `float32` (proibindo `double` com `-Wdouble-promotion -fsingle-precision-constant`) para extrair $E_{1f}$, $E_{2f}$ e $P_{\text{DC}}$.

## Rastreabilidade
- **Requisitos:** `RF-007`, `RNF-001`
- **Referência PDF / HW:** Seção 7.1, 7.2 e 7.3 (Teste 2); Ensaio `E13` e Simulação LTspice `05`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** G
- **Dependências:** `T11`, `T13`

## Critérios de Aceitação
- [ ] Em varredura sobre o simulador MZM (`T13`), $E_{1f}$ apresenta cruzamento por zero limpo nos pontos de Mínimo (*Null*) e Máximo (*Peak*), enquanto $E_{2f}$ atinge extremos de sinais opostos nesses mesmos pontos e cruza zero nos pontos de Quadratura ($Q^+$ e $Q^-$).
- [ ] Rejeição de componente de 60 Hz e ruído branco injetados na entrada é `>= 40 dB` na saída filtrada de $E_{1f}$ e $E_{2f}$.
"@
    },
    @{
        Title = "[T15] Criar ferramenta de validação e levantamento de curvas Lock-In (1f/2f/Potência) em Python"
        Milestone = "M4 - Demodulacao Lock-In (1f/2f) e Simulador MZM"
        Labels = @("tipo:validacao-docs", "prioridade:minimo-mvp", "area:cm5-linux", "esforco:P", "milestone:M4")
        Body = @"
## Descrição
Desenvolver o script de validação automatizada `tools/lockin_validator.py` no CM5 que comanda uma varredura de tensão de BIAS (no simulador ou na placa real), coleta $P_{\text{DC}}$, $E_{1f}$ e $E_{2f}$, verifica automaticamente os cruzamentos por zero e gera o gráfico de caracterização do demodulador exigido pelo Ensaio `E13`.

## Rastreabilidade
- **Requisitos:** `RF-007`, `RF-013`, `RNF-006`
- **Referência PDF / HW:** Seção 7.3 (Teste 2); Ensaio `E13`
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** P
- **Dependências:** `T12`, `T13`, `T14`

## Critérios de Aceitação
- [ ] Script executa em modo headless no CI (contra o simulador) validando a precisão de localização de Mínimo, Máximo, $Q^+$ e $Q^-$ com erro `< 2%` de $V_\pi$.
- [ ] Gera figura PNG/CSV formatada para o relatório de validação.
"@
    },
    @{
        Title = "[T16] Implementar algoritmo de busca inicial (Coarse Sweep), identificação de V_pi e transição bumpless"
        Milestone = "M5 - Busca Inicial, Controlador PID, Hold e Anti-Windup"
        Labels = @("tipo:controle-dsp", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "milestone:M5")
        Body = @"
## Descrição
Implementar no RP2040 o estado `SWEEPING` que executa a varredura inicial de BIAS dentro de $[V_{\text{min}}, V_{\text{max}}]$, registra o perfil óptico $P_{\text{DC}}(V)$ e os sinais $E_{1f}(V)$ e $E_{2f}(V)$, estima $V_\pi$, identifica as tensões correspondentes a `MIN_NULL`, `MAX_PEAK`, `QUAD_POS`, `QUAD_NEG` ou `CUSTOM_TARGET`, move suavemente o BIAS até o ponto desejado, pré-carrega o integrador do controlador e transiciona sem sobressaltos (*bumpless transfer*) para o estado `TRACKING`.

## Rastreabilidade
- **Requisitos:** `RF-008`, `RF-011`
- **Referência PDF / HW:** Seção 7.2 e 7.3 (Teste 2); Ensaios `E13` e `E14`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T14`

## Critérios de Aceitação
- [ ] Varredura completa em faixa de `+-5 V` conclui em `<= 8 s` e localiza qualquer um dos 4 pontos de operação com erro inicial `< 5%` de $V_\pi$.
- [ ] Na transição de `SWEEPING` para `TRACKING`, o salto instantâneo na saída de BIAS é `<= 5 mV`.
"@
    },
    @{
        Title = "[T17] Implementar controlador digital PI/PID com seleção de ponto (Mín/Máx/Quad), limites e anti-windup"
        Milestone = "M5 - Busca Inicial, Controlador PID, Hold e Anti-Windup"
        Labels = @("tipo:controle-dsp", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:G", "milestone:M5")
        Body = @"
## Descrição
Implementar no RP2040 o controlador digital PI/PID discreto para rastreamento contínuo do ponto de operação selecionado:
- `MIN_NULL` e `MAX_PEAK`: fecham a malha zerando $E_{1f}$ com polaridade de ganho determinada pela concavidade ($E_{2f}$);
- `QUAD_POS` e `QUAD_NEG`: fecham a malha zerando $E_{2f}$ (ou mantendo razão $E_{1f}/P_{\text{DC}}$ na inclinação correta);
- `CUSTOM_TARGET`: rastreia razão configurável.
Inclui limitação de taxa de variação (*slew-rate*), saturação em $[V_{\text{min}}, V_{\text{max}}]$ e *anti-windup* por *clamping* condicional do termo integral.

## Rastreabilidade
- **Requisitos:** `RF-009`, `RF-011`, `RNF-005`
- **Referência PDF / HW:** Seções 7.1, 7.2 e 7.3 (Testes 2 e 3); Ensaios `E14` e `E18`; Simulação LTspice `14`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** G
- **Dependências:** `T14`, `T16`

## Critérios de Aceitação
- [ ] Malha fechada estabiliza o BIAS nos 4 modos (`MIN_NULL`, `MAX_PEAK`, `QUAD_POS`, `QUAD_NEG`) com erro estacionário `< 1%` de $V_\pi$.
- [ ] Sob deriva térmica contínua ou perturbação em degrau de `0,5 V`, o controlador compensa a deriva sem oscilações divergentes.
- [ ] Quando forçado contra o limite `CH_LIMIT_MIN_V` ou `CH_LIMIT_MAX_V`, o integrador não acumula *windup* e descola imediatamente quando o sinal de erro inverte.
"@
    },
    @{
        Title = "[T18] Implementar detecção de perda de sinal óptico (HOLD) e recuperação automática de falha"
        Milestone = "M5 - Busca Inicial, Controlador PID, Hold e Anti-Windup"
        Labels = @("tipo:seguranca", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "milestone:M5")
        Body = @"
## Descrição
Implementar o monitoramento contínuo da fotocorrente $I_{\text{PD}}$ no loop de tempo real: caso $I_{\text{PD}} < I_{\text{PD,min}}$ (`OPT_LOS_THRESH_UA`, padrão `0,2 uA`) durante o rastreamento, transicionar em `<= 50 ms` para o estado `HOLD`, congelando o integrador e mantendo a última tensão DC de BIAS válida, levantando a flag `OPTICAL_LOS` e retomando a operação (diretamente ou via nova busca, conforme configurado) quando a potência óptica retornar acima do limiar com histerese.

## Rastreabilidade
- **Requisitos:** `RF-010`, `RNF-005`
- **Referência PDF / HW:** Seção 7.2 e 7.3 (Teste 5); Ensaios `E12` e `E14`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T17`

## Critérios de Aceitação
- [ ] Ao zerar a potência óptica no simulador/bancada durante `TRACKING`, a saída de BIAS congela com variação `<= 10 mV` (não deriva para os trilhos de saturação).
- [ ] Ao restaurar a potência óptica, o sistema aguarda o tempo de validação configurável e retoma o rastreamento sem transitório abrupto.
"@
    },
    @{
        Title = "[T19] Implementar Máquina de Estados determinística completa no RP2040 com cobertura de testes unitários"
        Milestone = "M6 - Maquina de Estados, Alarmes e Protecoes"
        Labels = @("tipo:seguranca", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "milestone:M6")
        Body = @"
## Descrição
Implementar a máquina de estados central do RP2040 contemplando os 9 estados especificados (`INIT`, `IDLE_SAFE`, `PRE_ARM_CHECK`, `ARMED_MANUAL`, `SWEEPING`, `TRACKING`, `HOLD`, `FAULT_LATCHED`, `MAINTENANCE_CAL`), garantindo que `MCU_ARM` (`GP4`) só possa ser `1` nos estados armados (`ARMED_MANUAL`, `SWEEPING`, `TRACKING`, `HOLD`) e que qualquer comando inválido para o estado atual retorne `NACK` explícito.

## Rastreabilidade
- **Requisitos:** `RF-012`, `RNF-003`, `RNF-006`
- **Referência PDF / HW:** Seção 7.2 e Seção 10; Ensaios `E06`, `E11`, `E12`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T04`, `T16`, `T17`, `T18`

## Critérios de Aceitação
- [ ] Tabela de transição de estados implementada e validada com 100% de cobertura de estados e transições ilegais em testes unitários no CI.
- [ ] `PRE_ARM_CHECK` bloqueia o arme caso `FAULT_N == 0` (`GP6`), `ARM_REQUEST == 0` (`GP7`), `BIAS_SET != 0 V` ou caso `MON_I/Q/PHI` estejam fora de `0 V +/- 100 mV`.
"@
    },
    @{
        Title = "[T20] Implementar ISR de FAULT_N (<100 us), latching de falha e autodiagnóstico via MON_I/Q/PHI"
        Milestone = "M6 - Maquina de Estados, Alarmes e Protecoes"
        Labels = @("tipo:seguranca", "prioridade:minimo-mvp", "area:mcu-rp2040", "esforco:M", "hw:mock-disponivel", "milestone:M6")
        Body = @"
## Descrição
Configurar interrupção de borda de descida de máxima prioridade no **Core 1** para o pino `GP6` (`FAULT_N`, separado de `ADC_DRDY_N` no Core 0 devido ao compartilhamento de `IO_IRQ_BANK0` — ADR-001): ao disparar, a ISR deve imediatamente colocar `MCU_ARM = 0` (`GP4`, escrita atômica SIO) em `< 100 us`, sinalizar via `volatile uint32_t` para o Core 0 transicionar para `FAULT_LATCHED` e comandar os DACs para *mid-scale* (`0 V` em `<= 2 ms`), e disparar a rotina de diagnóstico que lê `AIN1..AIN3` (`MON_I`, `MON_Q`, `MON_PHI`) a `60 SPS` para identificar a causa da falha (`WIN_I_OV`, `WIN_Q_OV`, `WIN_PHI_OV` ou `RAIL_11VA_FAIL`).

## Rastreabilidade
- **Requisitos:** `RF-001`, `RF-004`, `RF-012`, `RNF-002`, `RNF-005`
- **Referência PDF / HW:** Seção 7.2, 7.3 (Teste 5) e 8; Ensaios `E11` e `E12` (`Safety_Window.SchDoc`, `Safety_Watchdog.SchDoc`)
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T08`, `T19`

## Critérios de Aceitação
- [ ] Latência entre a queda de `FAULT_N` (`GP6`) e a queda de `MCU_ARM` (`GP4`) é `<= 100 us`.
- [ ] Mesmo que `FAULT_N` volte a `1` após os DACs irem a `0 V`, o estado permanece travado em `FAULT_LATCHED` até o recebimento explícito de `CMD_CLEAR_FAULT`.
- [ ] Quadro assíncrono `ASYNC_ALARM` (`0xF0`) é enviado imediatamente ao CM5 com `SYS_FAULT_FLAGS` preenchido.
"@
    },
    @{
        Title = "[T21] Implementar gerenciador de alarmes, revogação de CM5_ARM_REQ e log de falhas no CM5"
        Milestone = "M6 - Maquina de Estados, Alarmes e Protecoes"
        Labels = @("tipo:seguranca", "prioridade:minimo-mvp", "area:cm5-linux", "esforco:M", "milestone:M6")
        Body = @"
## Descrição
Implementar no serviço supervisor do CM5 o tratamento prioritário de quadros `ASYNC_ALARM` e de mudanças para `FAULT_LATCHED` ou `HOLD`: revogar imediatamente `CM5_ARM_REQ` (`GPIO17 = 0`) em falhas elétricas, registrar um snapshot completo de pré-falha (*post-mortem fault log* com as últimas amostras de BIAS, `MON_x` e `PHOTO_ADC`) e notificar a API/GUI.

## Rastreabilidade
- **Requisitos:** `RF-101`, `RF-102`, `RF-104`, `RNF-002`, `RNF-003`
- **Referência PDF / HW:** Seção 7.2 e 7.3 (Teste 5); Ensaios `E11` e `E12`
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** M
- **Dependências:** `T06`, `T19`, `T20`

## Critérios de Aceitação
- [ ] Ao receber `ASYNC_ALARM` de janela ou falha de barramento, o CM5 derruba `GPIO17` (`CM5_ARM_REQ = 0`) em `< 20 ms` e grava evento detalhado em disco.
- [ ] Operador consegue consultar o histórico de alarmes com timestamp, causa identificada e tensões medidas no instante do evento.
"@
    },
    @{
        Title = "[T22] Implementar backend FastAPI + WebSockets no CM5 para controle e stream de telemetria a 20 Hz"
        Milestone = "M7 - Software CM5 (API, GUI e Datalogging)"
        Labels = @("tipo:validacao-docs", "prioridade:minimo-mvp", "area:cm5-linux", "esforco:M", "milestone:M7")
        Body = @"
## Descrição
Implementar o servidor de aplicação no Raspberry Pi CM5 (Python FastAPI + Uvicorn) que se comunica com o daemon UART (`T06`/`T21`), expondo endpoints REST documentados (OpenAPI/Swagger) para todos os comandos e registradores do RP2040 e um canal WebSocket para transmissão contínua de telemetria a `20 Hz` para a interface gráfica.

## Rastreabilidade
- **Requisitos:** `RF-102`, `RF-103`, `RF-105`
- **Referência PDF / HW:** Seção 7.2 e 7.3 (Teste 4)
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** M
- **Dependências:** `T06`, `T12`, `T21`

## Critérios de Aceitação
- [ ] Todos os comandos (`ARM`, `DISARM`, `CLEAR_FAULT`, `START_SWEEP`, `HOLD`, `CAL_DARK`, escrita de `BIAS_SET`, `PID`, `DITHER` e `LIMITS`) possuem endpoints REST validados por Pydantic e testes automatizados.
- [ ] Stream WebSocket sustenta `20 Hz` contínuos com uso de CPU no CM5 `< 15%`.
"@
    },
    @{
        Title = "[T23] Desenvolver Interface Gráfica / Web Dashboard para operação local e remota no CM5"
        Milestone = "M7 - Software CM5 (API, GUI e Datalogging)"
        Labels = @("tipo:validacao-docs", "prioridade:minimo-mvp", "area:cm5-linux", "esforco:G", "milestone:M7")
        Body = @"
## Descrição
Desenvolver a interface gráfica de operação e diagnóstico (Web Dashboard servida pelo CM5 e acessível localmente ou via navegador na rede) contendo:
- Painel de Estado da Máquina, status dos relés (`MCU_ARM`, `FAULT_N`, `ARM_REQUEST`) e banner de Alarmes;
- Botões de Armar, Desarmar Emergência, Limpar Falha, Calibrar Escuro (`VDARK`) e Iniciar Varredura (*Sweep*);
- Controles por canal: Modo Manual/Automático, Ponto de Operação (`MIN_NULL`, `MAX_PEAK`, `QUAD_POS`, `QUAD_NEG`, `CUSTOM`), setpoint DC, limites `[V_min, V_max]`, ganhos `Kp, Ki, Kd` e parâmetros de Dither;
- Gráficos em tempo real de $V_{\text{BIAS}}(t)$, erros demodulados $E_{1f}(t)$ e $E_{2f}(t)$, potência óptica $P_{\text{opt}}(t)$ e gráfico da curva de varredura $P_{\text{DC}} \times V_{\text{BIAS}}$.

## Rastreabilidade
- **Requisitos:** `RF-103`, `RF-011`
- **Referência PDF / HW:** Seção 7.2 e 7.3 (Teste 4); Ensaios `E13`, `E14`, `E18`
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** G
- **Dependências:** `T22`

## Critérios de Aceitação
- [ ] Interface permite realizar integralmente a operação manual e automática (incluindo visualização da curva de varredura e troca de ponto de operação) sem usar linha de comando.
- [ ] Gráficos atualizam de forma fluida (`>= 10 FPS`) sem vazamento de memória no navegador após 1 hora de operação.
"@
    },
    @{
        Title = "[T24] Implementar serviço de Datalogging contínuo (CSV/SQLite) na eMMC do CM5 com exportação"
        Milestone = "M7 - Software CM5 (API, GUI e Datalogging)"
        Labels = @("tipo:validacao-docs", "prioridade:minimo-mvp", "area:cm5-linux", "esforco:M", "milestone:M7")
        Body = @"
## Descrição
Implementar no CM5 o módulo de registro contínuo de telemetria e eventos na memória eMMC de 16 GB, gravando com *timestamp* ISO-8601 (resolução de milissegundos): estado da máquina, tensões de BIAS comandadas e monitoradas (`I, Q, PHI`), erros demodulados (`1f, 2f`), tensão do TIA, fotocorrente, potência óptica e flags de alarme, com rotação automática de arquivos e download direto em CSV pela GUI/API.

## Rastreabilidade
- **Requisitos:** `RF-104`, `RNF-008`
- **Referência PDF / HW:** Seção 7.2 e 7.3 (Testes 3 e 4); Ensaios `E14` e `E18`
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** M
- **Dependências:** `T22`

## Critérios de Aceitação
- [ ] Gravação contínua durante 1 hora a 20 Hz (`72.000 linhas`) não perde amostras nem bloqueia a thread do WebSocket/UART.
- [ ] Arquivos CSV exportados contêm cabeçalho completo com unidades e metadados da sessão (constantes PID, frequências de dither e calibração ativa).
"@
    },
    @{
        Title = "[T25] Expandir síntese NCO de dither e escrita síncrona no DAC80504 para 3 canais (I, Q, PHI)"
        Milestone = "M8 - Expansao 3 Canais IQ (Recomendado)"
        Labels = @("tipo:controle-dsp", "prioridade:recomendado-iq", "area:mcu-rp2040", "esforco:M", "milestone:M8")
        Body = @"
## Descrição
Expandir o gerador digital de dither e a rotina de atualização de `1000 Hz` no RP2040 para operar simultaneamente nos 3 canais de saída da placa Revisão R6 (`OUT0 = DAC_I`, `OUT1 = DAC_Q`, `OUT2 = DAC_PHI`), sintetizando 3 frequências inteiras ortogonais livres de intermodulação até ordem 5 dentro da banda de `232 Hz` do filtro Sallen-Key (padrão: $f_I = 17\text{ Hz}$, $f_Q = 42\text{ Hz}$, $f_\Phi = 45\text{ Hz}$ — ADR-001) e acionando `DAC_LDAC_N` (`GP21`) após carregar os 3 registradores do `DAC80504`.

## Rastreabilidade
- **Requisitos:** `RF-014`, `RNF-001`
- **Referência PDF / HW:** Seção 7.1 e 7.2 (Escopo Recomendado — 3 canais IQ); Folhas `Bias_I.SchDoc`, `Bias_Q.SchDoc`, `Bias_PHI.SchDoc`
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** M
- **Dependências:** `T11`, `T19`

## Critérios de Aceitação
- [ ] Escrita dos 3 canais no `DAC80504` + leitura de `AIN0` no `ADS1256` cabe folgadamente no orçamento de `1 ms` do Core 0 (`< 600 us` totais).
- [ ] Os 3 canais atualizam no mesmo instante físico na borda de descida de `DAC_LDAC_N` (`GP21`).
"@
    },
    @{
        Title = "[T26] Expandir demoduladores Lock-In (1f/2f), busca sequencial e controladores PID para 3 canais IQ"
        Milestone = "M8 - Expansao 3 Canais IQ (Recomendado)"
        Labels = @("tipo:controle-dsp", "prioridade:recomendado-iq", "area:mcu-rp2040", "esforco:G", "milestone:M8")
        Body = @"
## Descrição
Instanciar 3 canais paralelos de demodulação síncrona ($1f$ e $2f$) no RP2040 sintonizados em $f_I, f_Q, f_\Phi$ sobre o sinal comum do fotodetector `PHOTO_ADC` (`AIN0`), com filtros de rejeição inter-canal, algoritmo de busca inicial coordenada (varredura sequencial $I \rightarrow Q \rightarrow \Phi$) e 3 controladores PI/PID independentes para estabilizar o modulador IQ completo.

## Rastreabilidade
- **Requisitos:** `RF-014`, `RF-007`, `RF-008`, `RF-009`
- **Referência PDF / HW:** Seção 7.1 e 7.2 (Escopo Recomendado — Modulador IQ)
- **Responsável Sugerido:** B (`area:mcu-rp2040`) | **Esforço:** G
- **Dependências:** `T17`, `T25`

## Critérios de Aceitação
- [ ] Rejeição de *crosstalk* entre os canais $I (17\text{ Hz})$, $Q (42\text{ Hz})$ e $\Phi (45\text{ Hz})$ é `>= 40 dB` nos sinais de erro filtrados (bins em 17, 34, 42, 45, 84 e 90 Hz — ADR-001).
- [ ] No simulador de modulador IQ de 3 portas (`T13`), o sistema converge e mantém simultaneamente $I$ e $Q$ em *Null* (Mínimo) e $\Phi$ em *Quadratura* ($\pm \pi/2$) sob derivas térmicas independentes nos 3 braços.
"@
    },
    @{
        Title = "[T27] Atualizar API, GUI e Datalogger no CM5 para operação simultânea de 3 canais IQ e presets"
        Milestone = "M8 - Expansao 3 Canais IQ (Recomendado)"
        Labels = @("tipo:validacao-docs", "prioridade:recomendado-iq", "area:cm5-linux", "esforco:M", "milestone:M8")
        Body = @"
## Descrição
Atualizar o Dashboard Web/GUI, a API FastAPI e o Datalogger no CM5 para exibir e controlar simultaneamente os 3 canais ($I$, $Q$ e $\Phi$), adicionando presets rápidos de operação para moduladores IQ (ex.: modo `MZM_1CH`, modo `IQ_QPSK_NULL_QUAD`, modo `IQ_CUSTOM`) e visualização tripla de BIAS e erros demodulados.

## Rastreabilidade
- **Requisitos:** `RF-014`, `RF-103`, `RF-104`
- **Referência PDF / HW:** Seção 7.2 (Escopo Recomendado)
- **Responsável Sugerido:** A (`area:cm5-linux`) | **Esforço:** M
- **Dependências:** `T23`, `T24`, `T26`

## Critérios de Aceitação
- [ ] Operador pode alternar entre visualização de 1 canal (MZM simples) e 3 canais (IQ completo) na GUI e aplicar presets com um clique.
- [ ] Logs CSV registram sincronamente as colunas dos 3 canais (`BIAS_I/Q/PHI`, `ERR1F_I/Q/PHI`, `ERR2F_I/Q/PHI`).
"@
    },
    @{
        Title = "[T28] Executar e automatizar Testes 1, 2 e 3 da Seção 7.3 (BIAS/Dither, Busca/Lock e Estabilidade Temporal)"
        Milestone = "M9 - Testes de Validacao em Bancada e Docs Finais"
        Labels = @("tipo:validacao-docs", "prioridade:minimo-mvp", "area:ambos-ab", "esforco:G", "hw:mock-disponivel", "milestone:M9")
        Body = @"
## Descrição
Criar scripts automatizados de ensaio e executar os Testes 1, 2 e 3 do Plano Mínimo de Testes (Seção 7.3 do PDF) e seus equivalentes no plano de bancada (`E07`, `E08`, `E13`, `E14`, `E18`):
1. **Teste 1 — Geração de BIAS e dither:** verificação de excursão DC, passo, limites e senoide de dither;
2. **Teste 2 — Busca e estabilização do ponto de operação:** convergência automática em Mínimo, Máximo e Quadratura;
3. **Teste 3 — Estabilidade temporal:** operação contínua em malha fechada sob deriva térmica induzida, registrando evolução do BIAS, erro demodulado e potência óptica.

## Rastreabilidade
- **Requisitos:** `RF-003` a `RF-009`, `RF-104`, `RNF-001`, `RNF-008`
- **Referência PDF / HW:** Seção 7.3 (Itens 1, 2 e 3) e Seção 10; Ensaios `E07`, `E08`, `E13`, `E14`, `E18`
- **Responsável Sugerido:** A e B (`area:ambos-ab`) | **Esforço:** G
- **Dependências:** `T20`, `T24`, `T26`

## Critérios de Aceitação
- [ ] Suite automatizada executa 100% dos casos em modo HIL/Simulador e gera gráficos e tabelas de aprovação.
- [ ] Roteiro pronto e instrumentado para preenchimento imediato das tabelas de `Ensaios_de_Bancada_CM5_Photonic_Bias.docx` na placa física.
"@
    },
    @{
        Title = "[T29] Executar e documentar Testes 4 e 5 da Seção 7.3 (Interface/Logs e Proteções: HOLD, FAULT_N, Watchdog)"
        Milestone = "M9 - Testes de Validacao em Bancada e Docs Finais"
        Labels = @("tipo:seguranca", "prioridade:minimo-mvp", "area:ambos-ab", "esforco:M", "hw:mock-disponivel", "milestone:M9")
        Body = @"
## Descrição
Executar e documentar os Testes 4 e 5 do Plano Mínimo de Testes (Seção 7.3 do PDF) e os ensaios de segurança de bancada (`E05`, `E06`, `E11`, `E12`):
4. **Teste 4 — Interface:** validação de todos os comandos locais/remotos, seleção de modo/ponto e integridade do datalogging;
5. **Teste 5 — Proteções:** verificação experimental da resposta a (a) perda de sinal óptico (`HOLD`), (b) tentativa de excursão além da janela (`FAULT_N` e clamp), (c) falha de comunicação UART e (d) interrupção de `CM5_HEARTBEAT` / `MCU_HEARTBEAT` (`CD74HCT123` desarmando relés em `<= 450 ms`).

## Rastreabilidade
- **Requisitos:** `RF-001`, `RF-002`, `RF-010`, `RF-012`, `RF-101`, `RF-103`, `RNF-002` a `RNF-005`
- **Referência PDF / HW:** Seção 7.3 (Itens 4 e 5) e Seção 10; Ensaios `E05`, `E06`, `E11`, `E12`
- **Responsável Sugerido:** A e B (`area:ambos-ab`) | **Esforço:** M
- **Dependências:** `T21`, `T23`, `T28`

## Critérios de Aceitação
- [ ] Todos os 4 cenários de falha do Teste 5 levam o sistema ao estado seguro esperado sem intervenção humana e sem sobretensão nas saídas `BIAS_OUT_x`.
- [ ] Evidências (logs de eventos e capturas de tempo de resposta) anexadas ao relatório de validação.
"@
    },
    @{
        Title = "[T30] Consolidar documentação final de arquitetura, mapa de registradores, guia de bring-up e relatório de testes"
        Milestone = "M9 - Testes de Validacao em Bancada e Docs Finais"
        Labels = @("tipo:validacao-docs", "prioridade:minimo-mvp", "area:ambos-ab", "esforco:M", "milestone:M9")
        Body = @"
## Descrição
Consolidar toda a documentação final exigida pelas Seções 7.2, 8, 9 e 10 do PDF em `docs/`:
- Arquitetura final de software/firmware e máquina de estados;
- Mapa de registradores e especificação da API CM5 <-> RP2040 atualizados conforme implementação;
- Guia passo a passo de gravação inicial (`rpiboot` no CM5 e `.uf2` no RP2040), calibração e operação em bancada;
- Relatório consolidado de testes (Seção 7.3 e E01-E19) e matriz de conformidade da Seção 10.

## Rastreabilidade
- **Requisitos:** `RNF-006`, `RNF-007`
- **Referência PDF / HW:** Seções 7.2, 8, 9 e 10 (`Propostas_Projetos_PCB_Fotonica_v1_1.pdf`)
- **Responsável Sugerido:** A e B (`area:ambos-ab`) | **Esforço:** M
- **Dependências:** `T27`, `T28`, `T29`

## Critérios de Aceitação
- [ ] Documentação em `docs/` revisada pelos dois integrantes (A e B), sem links quebrados e com instruções reproduzíveis do zero.
- [ ] Todos os itens da Seção 10 (Definição de Projeto Concluído) verificados e marcados no checklist de entrega.
"@
    }
)

Write-Host "`n[3/3] Criando/atualizando $($Issues.Count) issues no repositório $Repo..." -ForegroundColor Yellow

$ExistingIssuesJson = gh api "repos/$Repo/issues?state=all&per_page=100"
if ($LASTEXITCODE -ne 0) {
    throw "Falha ao listar issues existentes em $Repo."
}
$ExistingIssuesByTag = @{}
foreach ($ei in ($ExistingIssuesJson | ConvertFrom-Json)) {
    if ($ei.title -match "^\[(T\d{2})\]") {
        $ExistingIssuesByTag[$Matches[1]] = $ei.number
    }
}

$TempBodyFile = [System.IO.Path]::GetTempFileName()
try {
    foreach ($issue in $Issues) {
        $TaskId = ""
        if ($issue.Title -match "^\[(T\d{2})\]") {
            $TaskId = $Matches[1]
        }
        $MsNum = $MilestoneNumbers[$issue.Milestone]
        $IssuePayload = @{
            title     = $issue.Title
            body      = $issue.Body
            milestone = $MsNum
            labels    = $issue.Labels
        } | ConvertTo-Json -Depth 4 -Compress
        [System.IO.File]::WriteAllText($TempBodyFile, $IssuePayload, $Utf8NoBom)

        if ($TaskId -ne "" -and $ExistingIssuesByTag.ContainsKey($TaskId)) {
            $IssueNum = $ExistingIssuesByTag[$TaskId]
            Write-Host "  -> Atualizando Issue #$IssueNum`: $($issue.Title)" -ForegroundColor Green
            gh api "repos/$Repo/issues/$IssueNum" --method PATCH --input $TempBodyFile | Out-Null
        } else {
            Write-Host "  -> Criando Issue: $($issue.Title)" -ForegroundColor Green
            gh api "repos/$Repo/issues" --method POST --input $TempBodyFile | Out-Null
        }
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao criar/atualizar a issue '$($issue.Title)' (exit code $LASTEXITCODE)."
        }
    }
}
finally {
    if (Test-Path $TempBodyFile) {
        Remove-Item $TempBodyFile -Force
    }
}

Write-Host "`n=================================================================" -ForegroundColor Cyan
Write-Host " Concluído! 24 labels, 10 milestones e 30 issues sincronizadas." -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan
