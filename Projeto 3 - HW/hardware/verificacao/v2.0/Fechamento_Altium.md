# Fechamento no Altium Designer · V2.7

**Estado da entrega** — validação e exportações nativas pendentes. Este roteiro usa os nomes dos comandos em inglês. A apresentação dos painéis varia conforme a versão do Altium Designer.

## 1. Preparar a revisão e preencher o cobre

1. Extraia o ZIP e mantenha a cópia original para comparação. Abra a cópia de trabalho por **File → Open Project** e selecione `Altium/CM5_RP2040_MZM_12V.PrjPcb`. Abra o PcbDoc pelo painel **Projects**. Confira as 17 folhas do projeto.
2. Confira a origem X/Y no canto inferior esquerdo em vista Top. Use **Edit → Origin → Set** se precisar ajustar a origem de saída. Confirme as coordenadas de H5 (17,30 / 91,50 mm) e H8 (50,30 / 43,50 mm). Use a mesma referência em todas as exportações.
3. Em **Design → Layer Stack Manager**, confirme quatro camadas de cobre e as espessuras da [especificação](../../fabricacao/Fabricacao_PCBWay.md). Em **Design → Rules**, confira `Mask_Buck_C201_C202`, `GND_Vias_Direct`, `Mask_Vias_Tented` e `Via_060_030`. O [inventário](Regras_Altium.csv) lista as 62 regras do arquivo e as 60 habilitadas. As duas desativadas na base tratam do uso de pontos de teste.
4. No editor PCB, execute **Tools → Polygon Pours → Repour All**. Aguarde a conclusão e use **File → Save All**. Em **Tools → Polygon Pours → Polygon Manager**, confira GND_L2, GND_L3 e o polígono de BUCK_SW.
5. Isole as camadas com **Shift+S**. Confira a conexão direta das vias GND nos dois planos e os três recortes em cada plano. Verifique a ausência de metal na janela de X 22,30 a 37,30 / Y 38,80 a 46,80 mm em L1 a L4. Reconfira a via de U501.4 em X 17,020 / Y 34,245 mm, as S01 a S22 e a continuidade do +5V_SYS em L3. [Lista de vias](Vias_GND_V2_7.csv)
6. Selecione as regiões `CM5_M25_H5_TOP` a `CM5_M25_H8_BOTTOM` e confira **Properties → Keepout Restrictions** em cada face. São oito regiões com restrição de vias, trilhas, cobre e pads SMD. O NPTH central precisa permanecer livre da restrição de pad passante. Confira também todas as bordas de pads e os corpos na vista 3D (tecla **3**, retorno com **2**). Inclua a ferragem real e a saída do cabo do U.FL na avaliação mecânica. O raio livre é de 3,00 mm. [Mapa](../../montagem/Mapa_Ferragem_V2_7.png)

[Polígonos no Altium](https://www.altium.com/documentation/altium-designer/pcb/signal-layer-polygons) · [Keepouts por objeto](https://www.altium.com/documentation/altium-designer/pcb/object-specific-keepouts)

## 2. Executar DRC Online e Batch

1. Em **Preferences → PCB Editor → General**, habilite **Online DRC**. No PCB, abra **Tools → Design Rule Check**.
2. Em **Rules To Check**, marque todas as verificações aplicáveis para **Online** e **Batch** em todas as categorias. Alguns tipos só oferecem Batch. Confira os escopos e as prioridades em **Design → Rules**. Guarde uma captura das opções e identifique qualquer exclusão ou regra desativada.
3. Em **Report Options**, ative a criação do relatório e a listagem das violações. Ajuste o limite de violações para permitir uma análise completa. Execute **Run Design Rule Check**. Inspecione **Panels → PCB Rules And Violations** e **Panels → Messages**.
4. Para cada ocorrência, abra o detalhe, localize a geometria e corrija a causa. Repita o preenchimento, salve e rode o lote completo após cada alteração. O alvo é zero violações. Arquive o relatório HTML do Batch e uma captura do painel de violações com o Online habilitado, junto com a versão do Altium, data, hora e revisão.
5. Inspecione especialmente os filetes de C201/C202, os oito keepouts, o retorno de U501.4, os pares USB, as vias próximas aos pads, as folgas de 0,15 mm e a distância de 0,30 mm entre bordas de furos. Confira a expansão de máscara de +0,05 mm nos quatro pads de C201 e C202.

[Verificação do layout no Altium](https://www.altium.com/documentation/altium-designer/tutorial/verifying-board-design)

## 3. Validar o projeto e conferir a correspondência

1. Abra **Project → Project Options → Error Reporting** e **Connection Matrix**. Confira as severidades, os tipos elétricos e as diretivas No ERC. Registre as exceções intencionais.
2. Em **Projects**, clique com o botão direito em `CM5_RP2040_MZM_12V.PrjPcb` e escolha **Validate PCB Project** ou **Validate Project**. Abra **Panels → Messages** mesmo se o painel ficar recolhido.
3. Examine erros e avisos. Guarde a saída de **Messages**, copiando os registros para texto ou salvando uma captura da validação concluída. Confirme zero violações pendentes antes de liberar.
4. Com o esquemático aberto, use **Design → Update PCB Document** para inspecionar a lista de diferenças proposta. Compare redes e componentes. Feche a prévia sem executar alterações automáticas. Investigue eventuais diferenças antes de aceitar um ECO. Qualquer ECO aplicado exige novo Repour, DRC, ERC e inspeção da pasta de SH500.

[Validação do projeto no Altium](https://www.altium.com/documentation/altium-designer/tutorial/capturing-schematic)

## 4. Exportar os Gerbers e o contorno

1. Abra a placa validada e use **File → Fabrication Outputs → Gerber Files**. Escolha a pasta de saídas da revisão final. Selecione mm, precisão suficiente para 0,001 mm ou melhor, mesma origem para todas as camadas, escala 1:1 e orientação sem espelhamento.
2. Em **Layers to Plot**, habilite os conjuntos da tabela. Em versões com **Board Profile**, selecione essa saída para o perfil. Se ela estiver indisponível, crie o perfil em camada mecânica dedicada por **Design → Board Shape → Create Primitives From Board Shape** e selecione somente essa camada para o contorno. Se a placa for alterada, repita as validações e o hash.
3. Gere os arquivos e abra o conjunto num visualizador CAM. Sobreponha cobre, máscaras, pasta e contorno. Verifique dimensões, registro, polaridade de L2/L3 e o posicionamento de H5 a H8.

| Grupo | Conteúdo esperado |
| --- | --- |
| Cobre | Top Layer, GND L2, GND L3 e Bottom Layer |
| Máscara | Top Solder e Bottom Solder |
| Pasta | Top Paste e Bottom Paste |
| Serigrafia | Top Overlay e Bottom Overlay |
| Perfil | Um contorno fechado de 135 × 100 mm, com os recortes físicos efetivos da placa |

A janela RF e as reservas de Ø 6 mm ficam fora do perfil de fresagem. Em **Bottom Paste**, confirme zero aberturas nos 16 pads de SH500, duas em C509 e a abertura térmica de U600. Em **Top Paste**, confira as quatro janelas de U200. Em **Top Solder** e **Bottom Solder**, revise as 60 posições VIPPO e os 249 pares de [Mask_webs.csv](../../fabricacao/Mask_webs.csv).

## 5. Furação e montagem

1. Use **File → Fabrication Outputs → NC Drill Files**. Repita unidades, precisão e origem dos Gerbers. Marque **Generate separate NC Drill files for plated & non-plated holes** e gere os arquivos Excellon. Inclua o relatório de ferramentas.
2. Sobreponha PTH e NPTH aos Gerbers. A referência tem 1.013 centros de furação, 1.003 metalizados, incluindo 908 vias, e 10 NPTH. Confirme Ø 2,7 mm em H5 a H8 e Ø 3,2 mm em H1 a H4. Confira as 60 posições de [VIPPO.csv](../../fabricacao/VIPPO.csv) por coordenada e rede.
3. Use **File → Assembly Outputs → Generates pick and place files**. Selecione CSV, mm, **Top** e **Bottom**, designador, lado, posição e rotação. Aplique a variante de montagem correspondente e confira a seleção **Montar** e os DNP das BOMs. Exclua SH500, pontos de teste e itens de instalação externa da lista de colocação automática.
4. Compare os centros de referência e os ângulos com [Coordenadas_Montagem.csv](../../montagem/Coordenadas_Montagem.csv), que contém as 299 referências para auditoria. No arquivo nativo, confira qual par de colunas representa a origem da peça e qual representa o centro calculado. Confira as seis peças movidas, especialmente C503 no Bottom a 270° no Altium. Valide a convenção de rotação do montador em ambas as faces.

[Saídas de fabricação](https://www.altium.com/documentation/altium-designer/preparing-for-manufacture/output-jobs/fabrication-data) · [Saídas de montagem](https://www.altium.com/documentation/altium-designer/preparing-for-manufacture/output-jobs/assembly-data)

## 6. Fechar o SHA-256 no Windows

Salve tudo. Na raiz da cópia extraída, ao lado de `LEIA-ME.md`, abra o PowerShell e calcule o SHA-256 do arquivo da placa.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\Altium\CM5_RP2040_MZM_12V.PcbDoc
```

Compare o valor com o do LEIA-ME. Se o salvamento no Altium mudar o hash, preserve o pacote de origem e associe os novos relatórios e saídas ao novo hash. Revalide os dados derivados da geometria antes de atualizar os CSVs e documentos de produção. Os relatórios independentes originais identificam o arquivo que foi efetivamente verificado.

Com os arquivos finais reunidos em uma pasta limpa, execute o bloco abaixo na raiz dela. O nome `SHA256SUMS_FINAL.txt` identifica o novo manifesto. O manifesto original fica na cópia de engenharia.

```powershell
$raiz = (Get-Location).Path
$destino = Join-Path $raiz 'SHA256SUMS_FINAL.txt'
$itens = Get-ChildItem -LiteralPath $raiz -File -Recurse |
    Where-Object { $_.Name -notin @('SHA256SUMS_FINAL.txt','SHA256SUMS.txt') } |
    Sort-Object FullName
$linhas = foreach ($item in $itens) {
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $item.FullName).Hash.ToLowerInvariant()
    $relativo = $item.FullName.Substring($raiz.Length + 1).Replace('\','/')
    "$hash  $relativo"
}
[IO.File]::WriteAllLines($destino, [string[]]$linhas, [Text.UTF8Encoding]::new($false))
```

Para a conferência final, reúna o PcbDoc salvo, o projeto com os SchDoc, o relatório DRC Batch, a evidência Online, as mensagens do ERC, os Gerbers, a furação, o CSV de montagem, as BOMs, os arquivos de processo e o manifesto da mesma revisão.
