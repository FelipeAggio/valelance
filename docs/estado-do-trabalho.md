# Vale Lance — triagem de pequenos artigos de madeira

Atualizado em 15/12/2026. Repositório: `C:/Users/User/Documents/Projetos/valelance`.

## Recorte confirmado

Estúdio em início de atividade, voltado a peças pequenas e com pouca estrutura atualmente. Entrega em todo o Brasil se o frete compensar. Equipamentos, capacidade mensal, cidade de origem, cadastro e custos ainda não informados.

Priorizar caixas, porta-objetos, molduras, pequenas placas e lembranças de madeira/MDF com fabricação simples, embalagem viável e quantidade compatível com o prazo. Troféus com laser, acrílico, laqueação e impressão são condicionais à capacidade efetiva, não considerados simples apenas pelo tamanho. Não fixar um limite arbitrário de valor ou unidades antes de conhecer a produção.

Excluir inicialmente obras, instalação em campo, mobiliário grande, painéis, playgrounds, matéria-prima bruta, conjuntos de produtos não relacionados e volumes que exijam estrutura industrial. Conferir cada item e se a participação pode ser individual; o valor total do edital não define o porte do item.

## Base recuperada e método

`dados.js` informa geração em 12/10/2026: 4.487 registros de saúde, limpeza e alimentação, com datas de proposta entre 13/10 e 11/11/2026. Não é base atual nem cobertura do segmento madeira. Busca textual ampla encontrou 11 candidatos incidentais, insuficientes para uma lista atual.

Triagem feita em fontes públicas na web, com confirmação de cabeçalhos e itens na API do PNCP. Para cabeçalhos, a rota antiga `/api/pncp/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}` retornou 301 com indicação da rota `/api/consulta/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}`; usar esta última. Na consulta observada, itens e arquivos continuaram disponíveis na rota `/api/pncp/v1/`.

O campo de situação pode continuar como “Divulgada no PNCP” ou item “Em andamento” mesmo com prazo de proposta passado. Conferir data de encerramento e eventuais alterações, sem inferir abertura só pelo status ou data do evento.

## Candidata principal — caixas MDF, São Paulo/SP

- Órgão: Centro de Atenção Integrada em Saúde Mental Philippe Pinel, UASG 090173.
- PNCP: [46374500000194-1-009251/2026](https://pncp.gov.br/app/editais/46374500000194/2026/9251).
- Pregão 218/2026 (90085), processo 024.00125449/2026-40.
- Propostas/sessão: 23/11/2026 às 09h, horário de Brasília, confirmado no cabeçalho e no edital consultados.
- Três itens de 80 unidades cada. A descrição complementar do TR especifica: item 1 redonda, diâmetro 15 cm e altura 10 cm; item 2 15 × 15 × 5 cm; item 3 20 × 20 × 10 cm. MDF de 3 mm.
- Ressalva: a coluna de especificação também traz 17 × 14 × 7 cm e o catálogo da API mostra outras medidas genéricas. As divergências precisam ser esclarecidas antes de orçar; não assumir dimensões definitivas pela descrição da API.
- Edital 1.2 permite concorrer somente nos itens de interesse. Assim, pode-se avaliar um item de 80, sem assumir as 240 caixas.
- TR 5.1: entrega em remessa única em 15 dias corridos da publicação da nota de empenho. TR 5.2: entrega no almoxarifado em Pirituba, São Paulo/SP.
- Participação exclusiva ME/EPP/equiparadas nos três itens; edital 3.1 exige Sicaf e Compras.gov.br, e 3.1.1 prevê atendimento das condições cadastrais até o terceiro dia útil anterior ao recebimento das propostas. Esse requisito pode inviabilizar a participação imediata de um fornecedor ainda não cadastrado; elegibilidade do estúdio não verificada.
- Orçamento sigiloso; zero na API não significa aquisição sem valor.
- Classificação: candidata para avaliação de produção e frete, não habilitação nem rentabilidade confirmadas. Item 2 parece geometricamente mais simples que a caixa redonda, mas isso depende de material, acabamento e esclarecimento das medidas.

Fontes primárias: [edital completo](https://pncp.gov.br/pncp-api/v1/orgaos/46374500000194/compras/2026/9251/arquivos/1), [TR e anexos](https://pncp.gov.br/pncp-api/v1/orgaos/46374500000194/compras/2026/9251/arquivos/2) e [cabeçalho na API](https://pncp.gov.br/api/consulta/v1/orgaos/46374500000194/compras/2026/9251). Documentos consultados por extração textual; não houve análise visual integral das páginas nem parecer de habilitação.

## Exclusões verificadas nesta amostra

| Processo PNCP | Motivo da exclusão inicial |
| --- | --- |
| 00163147000100-1-000096/2026, Araguapaz/GO | Troféus MDF de 50 unidades, mas propostas encerraram em 18/11/2026 às 08h59. |
| 18431312000620-1-000482/2026, Uberlândia/MG | Item de 26 troféus, mas propostas encerraram em 21/10/2026 às 10h30. A data do evento em dezembro não reabre o prazo. |
| 00394502000144-1-015259/2026, Florianópolis/SC | Painel de aproximadamente 2,88 × 1,60 m, iluminação LED e instalação; item já homologado. |
| 24772246000140-1-000154/2026, Lucas do Rio Verde/MT | Prazo 26/11/2026 às 08h, mas itens MDF consultados incluem 1.600, 1.040 e 840 unidades e acabamentos com laser, acrílico, PU e resina. Itens pequenos em quantidade menor são predominantemente de resina/metal. Fora do recorte inicial. |
| 01614225000109-1-000347/2026, Sapezal/MT | Prazo 30/11/2026 às 15h; itens MDF de 300 e 230 unidades com laser, laqueação, acrílico e resina. Fora do recorte inicial por complexidade e capacidade ainda desconhecida. |

## Estado e próximo passo

Pesquisa inicial, não levantamento exaustivo nacional. Uma contratação candidata com três itens; não são três editais distintos. Nenhuma alteração funcional no site, automação de coleta ou envio de proposta foi realizado.

Para transformar a candidata em decisão: confirmar situação cadastral, cidade de expedição, ferramentas disponíveis, custo/produtividade de um protótipo e frete para 80 peças; esclarecer medidas e acabamento com o órgão pelo canal oficial. Rentabilidade e viabilidade de prazo permanecem pendentes.

## Retomada em 15/12/2026 — módulos do sistema e setor madeira

Objetivo da sessão: deixar o sistema rodando para teste e fechar o ciclo do fornecedor com os módulos que faltavam. A candidata de novembro não foi disputada: o prazo do pregão 218/2026 encerrou em 23/11/2026 às 09h. A base em uso (`dados.js`) era de 12/10/2026, portanto vencida.

### Correção que destravava a coleta

`robo.py` gravava o recorte do site em `site/dados.js`. Essa pasta não existe desde a recuperação do backup de novembro, então qualquer rodada completa falharia no último passo, depois de todo o trabalho de rede. Passou a gravar em `dados.js` na raiz, que é o caminho que `index.html` e `painel.html` já usam (`<script src="dados.js">`). O `.gitignore` acompanhou a mudança. Cópia do `dados.js` de 12/10 guardada fora do repositório antes de regerar.

### Setor madeira

Entrou como sexto setor em `SETORES` (título da licitação) e `SETORES_ITENS` (descrição dos itens, que é quem decide). O vocabulário cobre MDF/MDP/HDF, compensado, madeira maciça, troféu, medalha, moldura, porta-retrato, caixa e placa de madeira ou MDF, marcenaria, entalhe e pirografia. "Lembrança", "brinde" e "kit" só valem com o material junto, senão casariam caneca e camiseta.

Em `_outros`, a palavra "madeira" solta marcava moldura e porta-retrato como obra. Passou a exigir a peça bruta ("madeira serrada", "bruta", "roliça", "de lei", "para forma", "de construção", tábua, caibro, sarrafo, vigota). Oito asserts novos em `robo.teste()` cobrem os dois lados: caixa em MDF e moldura em madeira maciça entram no setor; madeira serrada com cimento e areia continua em `_outros`; lembrança de porcelana não entra.

Efeito conhecido: mexer em `SETORES_ITENS` invalida o cache `itens.json` por hash de versão, então a rodada seguinte reconfere os itens do zero. É o custo esperado de acrescentar setor.

### Módulos novos

| Arquivo | O que faz | Entrada |
| --- | --- | --- |
| `edital.py` | Resumo do edital numa página: ficha da compra, itens e as cláusulas que decidem participação, extraídas do PDF. Gera `output/resumo-<cnpj>-<ano>-<seq>.html`. | link do PNCP |
| `viabilidade.py` | Posso participar (prazo, reserva ME/EPP, data-limite de cadastro, atestado, amostra) e vale a pena (piso, preço com margem, comparação com o estimado, lucro por hora). | link + custo, frete, imposto, margem |
| `acompanhamento.py` | Depois da disputa: proposta aberta, em julgamento, homologado para quem e por quanto, ou cancelado. Monta a mensagem do cliente a partir de `disputadas.csv`. | `disputadas.csv` ou link + item |

Os três reusam `robo.get`, `robo.PASTA` e `robo.portal_de`; `viabilidade` e `acompanhamento` reusam `edital`. O cálculo de dias úteis usa feriados nacionais derivados da Páscoa (carnaval e Corpus Christi incluídos por pararem o expediente); feriado estadual e municipal não entram e seguem exigindo conferência com o órgão.

### Verificação feita

Testes embutidos (`--teste`) de `robo`, `prospeccao`, `lembretes`, `edital`, `viabilidade` e `acompanhamento`: todos passaram.

Conferência cruzada contra a apuração manual de novembro, na mesma compra (Philippe Pinel, 46374500000194/2026/9251): `edital.py` devolveu três itens, reserva exclusiva ME/EPP, propostas até 23/11/2026 às 9h, orçamento sigiloso, disputa aberto-fechado no Compras.gov.br, e extraiu as cláusulas de entrega em 15 dias corridos em remessa única e de entrega no almoxarifado em Pirituba — os mesmos achados do levantamento feito à mão. `viabilidade.py` calculou 17/11/2026 como limite de cadastro (3º dia útil anterior, com o feriado de 20/11 no caminho), que foi a mesma leitura registrada em novembro, e marcou o prazo como vencido. `acompanhamento.py` leu um item homologado real e devolveu vencedor e valor.

Limite observado: em PDF com layout de tabela, o `pypdf` embaralha a ordem dos trechos (ex.: "o prazo de entrega é de , contados... 15 (quinze) dias corridos"). O número e a cláusula aparecem, a frase não fica literal. A página gerada avisa que é extração automática e aponta o documento.

### Primeira rodada com madeira e ajuste do vocabulário

Rodada completa de 15/12/2026: 3.940 licitações com proposta aberta nos 30 dias seguintes — saúde 1.738, alimentação 1.145, limpeza 694, eletrônica 263, consultoria 162, madeira 135. O `dados.js` voltou a ser gerado na raiz, confirmando a correção do caminho.

Das 135 de madeira, só 43 foram confirmadas pelos itens; 92 entraram pelo título. Olhando a amostra, o título era o problema: "madeira" e "marcenaria" soltos traziam caminhonete com carroceria de madeira, playground ecológico, material de construção em geral, madeira de eucalipto e pinus, controle de pragas e mesa com bancos.

O vocabulário de título passou a exigir o material junto do formato (caixa, peça, kit, lembrança, brinde, suvenir em madeira ou MDF; moldura de madeira ou MDF) e manteve soltos só os termos inequívocos (MDF, troféu, medalha, porta-retrato, placa de homenagem, artesanato). Medido sobre o mesmo CSV: cai de 132 para 50 por título, e o que se perde é mobiliário planejado sob medida, portas, plataforma de plenário, lousa com moldura de alumínio e pintura predial — tudo fora do recorte do estúdio. Oito asserts novos fixam esses casos reais.

A mudança foi só em `SETORES`; `SETORES_ITENS` não mudou, então o cache `itens.json` da rodada continua valendo. Nova rodada iniciada em 15/12 para regerar CSV, painel e `dados.js` com o filtro corrigido.

Ressalva: entre as candidatas que sobram ainda aparecem mobiliário em MDF e portas em MDF, que o recorte exclui por porte e por exigirem instalação. O corte fino depende de saber a capacidade do estúdio, que continua pendente.

### Pendências

- Rodada de reprocessamento com o título corrigido em andamento; até terminar, o `dados.js` publicado traz o setor madeira com os falsos positivos da primeira rodada.
- O site (`index.html`) só oferece limpeza, saúde e alimentação no "teste agora"; eletrônica, consultoria e madeira existem no robô e não aparecem lá.
- `prospeccao.QUANTOS` continua com saúde e limpeza: prospecção para madeira exige decidir quantos contratos puxar.
- Nada foi commitado: o trabalho de novembro e o desta sessão continuam fora do git.
- As pendências do estúdio seguem abertas (cadastro, cidade de expedição, ferramentas, custo de protótipo, frete). Sem elas, `viabilidade.py` roda só a metade de habilitação.

## Guia em PDF para fornecedores iniciantes

Em 19/11/2026, preparado `output/pdf/guia-primeira-licitacao-caixas-mdf.pdf`, com nove páginas: decisão de participação, ficha da compra, acessos, documentos, consulta sobre especificações, capacidade, formação de preço com valores fictícios, envio de proposta, lances, formalização, entrega, pagamento e checklist. Há links clicáveis para as fontes oficiais e referências às cláusulas utilizadas.

Antes da geração, o prazo de 23/11/2026 às 09h foi reconfirmado na API do PNCP. Conferidos também edital 13.1-13.7 (antecedência e canais de esclarecimento), 5.1-5.8 (campos e validade de 60 dias), 6.5-6.19.4 (lances unitários, modo aberto e fechado e proposta ajustada), 8.9.1 (documentos) e 14.2 (nota de empenho); TR 8.3-8.23 (habilitação) e 7.17-7.22 (pagamento, inclusive conta no Banco do Brasil e condição relativa ao CADIN Estadual).

Alerta destacado: considerando o feriado nacional de 20/11, a contagem regressiva usual dos três dias úteis aponta 17/11. Essa é uma leitura indicativa a confirmar com o órgão e o expediente aplicável, não decisão de habilitação. O guia não presume que um cadastro iniciado em 19/11 permita disputar esta compra e não apresenta consulta administrativa tardia como reabertura de prazo. Divergências de medidas seguem pendentes.

Validação observada: PDF reaberto com nove páginas e 24 links, texto extraído sem caracteres de substituição, nove páginas renderizadas e inspecionadas visualmente após o ajuste final de paginação e espaçamento. Documento de aproximadamente 96 KB, pronto para compartilhamento pelo usuário. Nenhuma candidatura, e-mail ou proposta foi enviado; nenhum cadastro de candidato foi acessado. O site não foi alterado. As pendências para participação continuam sendo cadastro, especificação definitiva, capacidade, custo e frete.

## Recuperação do projeto — 15/12/2026

O projeto original ficava em outro perfil do Windows (`C:\Users\Felipe Aggio\project$\PRJECT$\licitacoes\`, conforme o campo Origem de `_backup.log`). Esse perfil não existe mais nesta máquina: há apenas o perfil `User`, um único disco C:, nenhum vestígio na lixeira e nenhuma pasta `Vale Lance - backup` no OneDrive atual.

Fonte da recuperação: `Desktop\Backup-Felipe-2026-11-16\OneDrive\Vale Lance - backup`, instantâneo do robocopy de 15/11/2026 concluído sem falhas (26 arquivos, 4 diretórios). Restaurados para este repositório 20 arquivos — `robo.py`, `prospeccao.py`, `lembretes.py`, `painel.html`, `backup.cmd`, `.gitignore`, `marca/` (4 arquivos), `municipios.csv`, `itens.json`, `vistos.txt`, os cinco `licitacoes_2026-10-*.csv`, `prospects.csv` e `clientes.csv` — todos conferidos por md5 contra a origem. Nada do repositório foi sobrescrito: a cópia não permite substituição e não houve colisão de nomes.

Decisões de layout: `index.html` e `piloto.html` do repositório (19/11) foram mantidos, por serem posteriores aos de `site/` no backup (13/10 e 15/10); o site permanece na raiz, como no GitHub, e não voltou para `site/`. `_backup.log` ficou só na pasta de backup. O `.gitignore` original foi restaurado sem edição e continua excluindo `prospects.csv`, `clientes.csv` e `vale-lance.html`; confirmado por `git check-ignore` que os dois CSVs de prospect/cliente seguem fora do versionamento. Observação: a regra do arquivo é `site/dados.js`, que não cobre o `dados.js` da raiz — este já era versionado antes da recuperação.

Não recuperado: o `.git` do projeto original, excluído de propósito pelo `backup.cmd`, de modo que o histórico da automação se perdeu com o perfil. O GitHub (`FelipeAggio/valelance`) nunca teve a automação — seus seis commits cobrem apenas o site. Também ausentes `vale-lance.html` e o `dados.js` gerado, ambos derivados que o robô regera.

Verificação: `python robo.py --teste` executado nesta máquina, saída `ok`, exit 0 — são asserções offline do filtro de setores, não uma coleta no PNCP. Nada foi commitado nem enviado ao GitHub, e a tarefa agendada de backup não foi recriada.

## Áudio, vídeo e automação de ambientes — 15/12/2026

Felipe confirmou ampliar o setor de áudio para sonorização ambiente, home theater e automação relacionada. Antes do ajuste, exemplos sintéticos de home theater, multiroom e automação residencial não eram classificados pelo título nem pelos itens.

`robo.py` agora compartilha o vocabulário adicional entre os dois filtros: home theater/cinema, multiroom, áudio multizona, receiver com contexto AV, sistemas audiovisuais, distribuição de áudio/vídeo, domótica, automação residencial/de ambientes e de iluminação, cortinas e persianas. Automação genérica/industrial não foi adicionada. Automação predial continua no setor eletrônico; a chave `audio` foi preservada. Site (`index.html`), painel (`painel.html`) e texto da prospecção (`prospeccao.py`) usam o rótulo “Áudio, vídeo e automação”. As alterações anteriores de alimentação e separação do setor áudio foram preservadas.

Verificação observada nesta retomada: `python robo.py --teste` e `python prospeccao.py --teste` retornaram `ok`, exit 0, com casos sintéticos positivos nos títulos/itens e negativos para automação industrial, bombas, processos administrativos, receiver GNSS, CFTV e forno multizona. `git diff --check` passou. Não houve teste visual do site nem nova coleta no PNCP.

Pendente: executar nova coleta e conferir os itens reais; os testes sintéticos não demonstram cobertura ou precisão na base nacional. A mudança em `SETORES_ITENS` altera o hash e invalida automaticamente o cache na próxima rodada. `dados.js`, CSV e painel gerado (`vale-lance.html`) não foram regerados nesta retomada. Site e prospecção já incluem áudio e madeira, superando essas pendências da seção anterior. Sem commit, push ou publicação nesta retomada; backup automático segue pendente. Alterações locais podem ser revertidas por trechos, preservando o trabalho anterior.

## Link público para testes — 15/12/2026

Felipe solicitou publicar um link para possíveis clientes testarem. Publicação confirmada via skill Sites em https://vale-lance-teste.purple-crow-7930.chatgpt.site, acesso público por URL, sem login. O endereço GitHub Pages sugerido antes não foi comprovado e não é a referência desta entrega; o GitHub CLI local estava sem autenticação.

Checkout de publicação isolado: `C:/Users/User/Documents/Projetos/sites/vale-lance-teste`, com identidade em `.openai/hosting.json`, projeto `appgprj_6b21b9d8a97c8191a1192acbca58e628`. Publicados somente `dist/index.html`, `dist/piloto.html`, `dist/dados.js` e manifesto; nenhum cadastro de cliente/prospect, cache, documentação interna ou módulo Python. Versão Sites 1, commit de publicação `a6a1a07f81440b787d610ae15af09fe74ca3568f`, deployment `appgdep_6b21bb19fa4481918aa0b67e18e1c6b5`, resultado observado `succeeded`. Isso não é commit nem push do repositório original do Vale Lance.

A revisão independente detectou zero linhas classificadas como áudio na base e números promocionais antigos. `index.html` agora desabilita a opção áudio com “em atualização” enquanto a base não contiver esse setor, e calcula estatísticas a partir de registros com prazo aberto. A data de coleta fica explícita. Fonte e cópia publicada foram alinhadas. Revisor crítico Codex liberou o delta com ressalva: base estática e atualização automática ainda não validadas.

Validação real no Chrome, em contexto isolado sem login: site público carregou; limpeza em Curitiba/PR, raio de 150 km, retornou 27 licitações, seis com reserva ME/EPP, seis cards, link PNCP e lembrete de agenda. Áudio apareceu desabilitado e sinalizado. Teste local anterior em Riversul/SP também retornou resultados. Nenhum WhatsApp, convite ou proposta foi enviado. Rollback previsto: retirar o acesso público no Sites ou republicar uma versão anterior; não executado.

Na versão 1, a ativação de áudio dependia da nova base; resolvida na versão 2 abaixo. O link publicado não atualiza a base automaticamente. Para próximas publicações, sincronizar apenas os arquivos públicos no checkout isolado e preservar o projeto Sites existente.

## Áudio liberado no link de teste — 15/12/2026

Após a imagem da opção desabilitada, Felipe confirmou: liberar áudio e vídeo para teste. Reutilizada a coleta `python robo.py` que já estava em andamento, sem iniciar concorrente nem interrompê-la. A rodada terminou e gerou 4.135 registros, com 132 classificados como áudio: 65 reconhecidos pelos itens no cache, demais mantidos por título/fallback. Conferidos esquema de 13 colunas, links PNCP HTTPS e coordenadas em todos os registros áudio. Duas amostras consultadas diretamente na API pública continham caixas de som/microfones e locação de caixas para sonorização ambiente.

Publicado somente o novo `dist/dados.js`, preservando HTML e política pública existentes. Sites versão 2, commit `a47f5122cbb14d8c8bff7eaff45163f5f3f15748`, deployment `appgdep_6b21c2b29ecc8191b82b3ac5567b0eb5`, estado observado `succeeded`, mesmo endereço https://vale-lance-teste.purple-crow-7930.chatgpt.site. Fonte e cópia de publicação idênticas. Nenhum cadastro de clientes/prospects ou arquivo interno foi incluído. O mecanismo existente habilitou áudio automaticamente ao encontrar registros na nova base.

Teste real no Chrome local e no endereço público, em contexto isolado sem login: opção “Áudio, vídeo e automação” habilitada, busca em Curitiba/PR a 150 km retornou quatro oportunidades, uma com reserva ME/EPP, quatro cards, links PNCP e agenda. `robo.py --teste` e `prospeccao.py --teste` passaram. Parecer independente sobre o delta: PODE IR COM RESSALVA. Versão 1 permanece salva para rollback, não executado.

Limitação: a coleta iniciou antes da última ampliação de vocabulário; hash final do cache `a30ef29c5149`, diferente do código atual `bef864eb7f13`. Não foi forjado o marcador de versão nem declarada cobertura completa de home theater/automação. Uma futura rodada com o código atual reconferirá os itens por invalidação automática do cache. Classificação integral da base e precisão de todos os resultados não foram verificadas; os exemplos e contagens são candidatos para teste, não recomendação de participação. Nenhuma mensagem/proposta foi enviada. A atualização automática da hospedagem continua pendente.

## Primeiro resumo com orientação de participação — 15/12/2026

Felipe priorizou resumo, exigências e como participar, deixando novos avisos para depois. Publicado o primeiro guia completo em https://vale-lance-teste.purple-crow-7930.chatgpt.site/resumos/resumo-76919083000189-2026-208.html, sobre pregão de equipamentos de som. É um exemplo conferido, não geração automática de guias para toda a base.

`edital.py` passou a reconhecer PDFs pelo conteúdo, inclusive quando o título PNCP é apenas “EDITAL BLL”; antes o filtro pela extensão descartava esse documento. Corrigida também a busca de “Atestado(s)”. O módulo continua atendendo `viabilidade.py`. A orientação específica fica em `resumos/76919083000189-2026-208.json`, com documento ativo e SHA256 do PDF conferido; a geração recusa documento ausente/inativo ou hash local divergente. Isso não faz atualização automática do cache remoto.

O guia tem quatro partes: oportunidade, checklist de documentos, cinco passos de participação e condições após vencer. São 18 instruções com página/cláusula, cinco checkboxes e oito itens com especificações expansíveis. Há link para o portal indicado no edital e impressão pelo navegador. Resumos sem guia conferido ficam explicitamente sinalizados. O exemplo real substituiu a ilustração na página inicial; o card abre o resumo pronto e as demais compras oferecem pedido manual pelo WhatsApp, sem envio automático.

Fonte: PDF oficial atual baixado do PNCP, 65 páginas. Páginas 1, 3, 15 e 16 renderizadas e inspecionadas; demais cláusulas usadas conferidas por extração textual e revisão independente. Metadados de portal e benefícios na API divergiam do edital: o guia segue o documento por item, sem afirmar habilitação da empresa. As imagens/texto intermediários ficam em `C:/Users/User/Documents/Projetos/tmp/valelance-pdfs`, fora do repositório e da publicação.

A revisão independente encontrou confusão anterior entre encerramento de propostas e sessão de disputa. Corrigidos card e calendário: o exemplo informa propostas até 8h e sessão às 9h na BLL; as demais compras sem sessão conferida mostram prazo de propostas e geram lembrete com esse nome. O publicador inferido não é mais apresentado como portal da disputa. Metadados conferidos ficam vinculados ao link exato da compra em `RESUMOS`.

Verificações observadas: `python edital.py --teste` e `python viabilidade.py --teste` passaram; regressão com PDF sem extensão no título passou. Teste Node com JS e base reais confirmou os dois caminhos de resumo e os tipos de calendário; as primeiras comparações falharam por esperar “8h” em vez de “08h”, e foram corrigidas após inspeção do resultado. Chrome local confirmou guia, fontes e ausência de overflow em viewport 390; a captura visual mobile falhou por timeout da ferramenta e permanece não verificada. No endereço público sem login, guia carregou com 18 fontes, cinco passos, cinco checkboxes e oito itens. Busca de áudio em Siqueira Campos mostrou resumo pronto, cinco pedidos manuais e card/agenda com os horários e portal corretos. Nenhum WhatsApp, cadastro ou proposta foi enviado.

Publicação Sites versão 3, commit `333cd93b7cf9c383cb8fa896e10336620e86fd37`, deployment `appgdep_6b21c989272481919ccb5bbe568a724a`, estado `succeeded`, mesmo projeto/acesso público. Só a página inicial e o HTML do resumo foram alterados na hospedagem; manifesto e demais estáticos preservados. Python, JSON de preparação, documentação e cache ficaram locais. Revisão final: PODE IR COM RESSALVA. Rollback previsto pela versão 2 salva, não executado.

Próximo passo: Felipe validar o conteúdo e a clareza desse primeiro guia; repetir a preparação/conferência nos editais selecionados antes de ampliar a publicação. Guia datado exige verificar retificações e situação atual no portal; cache de documentos e cobertura integral de exigências não são monitorados automaticamente. Avisos novos ainda não implementados.

## Atualização automática preparada — 26/12/2026

Felipe autorizou migrar o link de teste para uma hospedagem com execução agendada, mantendo o Sites atual até validar o substituto. Foi preparado `.github/workflows/atualizar-site.yml`: coleta diária às 09:17 UTC e execução manual, testes locais do filtro, coleta PNCP em modo estrito, preparação de uma lista explícita de arquivos públicos e deploy no GitHub Pages. O resumo público já exibido no Sites foi copiado para `resumos/` como HTML estático. `publicar.py` recusa dados antigos, vazios, com colunas ou links inesperados e resumo ausente. `robo.py --estrito` interrompe a publicação se alguma consulta de itens falhar, evitando anunciar como completa uma rodada parcial. Execuções manuais anteriores mantêm o comportamento existente.

Verificação observada: `python robo.py --teste` retornou `ok`; compilação Python e `git diff --check` passaram. `python publicar.py` recusou corretamente o `dados.js` antigo com “dados.js ausente ou desatualizado”. Não houve coleta PNCP completa nesta entrega, execução do workflow, configuração de Pages, push ou novo link validado. O `gh auth status` informou ausência de autenticação nesta máquina. O repositório local já contém alterações anteriores não commitadas; preservá-las e revisar o diff antes de qualquer envio.

Pendente: concluir o workflow manual e conferir URL, data e resultados no site. Só após observar também a execução agendada e definir monitoramento de falhas/frescor substituir o link do Sites. O agendamento do GitHub pode atrasar e, em repositórios públicos sem atividade por 60 dias, ser desativado automaticamente; por isso a execução agendada isolada não comprova disponibilidade contínua. O site atual permanece como rollback.

### Ativação em andamento

O Git por conexão autorizada funcionou sem expor credenciais. Commits `e76e348`, `3272390` e `73d51d0` enviados ao `main`; o Pages existente em `https://felipeaggio.github.io/valelance/` foi configurado para GitHub Actions. A primeira execução manual (`51975717887`) falhou após 28 páginas por desconexão do PNCP; nenhum deploy ocorreu. O robô passou a repetir `RemoteDisconnected` e erros transitórios afins com o limite já existente. A segunda (`51976143420`) percorreu 228 páginas de pregões, mas a consulta nacional inicial de dispensas demorou sem resposta; foi cancelada sem deploy. Uma consulta pública de dispensa filtrada por PR respondeu rapidamente. O fluxo agora percorre as 27 UFs nessa modalidade e recusa UF divergente, compra duplicada e qualquer falha de página. O revisor independente liberou cada correção após leitura dos deltas. A terceira execução (`51978585910`) falhou em 15m13s: para uma UF sem dispensas o PNCP respondeu **HTTP 204**, que o modo estrito tratava como erro. Correção no commit `511b418`: 204 vira página vazia válida em `get()`; resposta HTTP 200 vazia continua bloqueando a publicação.

### Publicação automática funcionando — 26/12/2026

A quarta execução manual (`51981259463`, commit `511b418`) terminou com sucesso em 55m43s e fez o deploy no Pages. Observado no log: 228 páginas de pregões, dispensas percorridas UF a UF sem travar, 3.937 licitações na etapa de itens com zero falhas, `publicar.py` aprovado e `deploy-pages` concluído. O único aviso é a depreciação do Node 20 nas actions oficiais (rodaram em Node 24); nada a corrigir agora.

Verificação observada no endereço público `https://felipeaggio.github.io/valelance/`: `dados.js` com `GERADO_EM = "26/12/2026"`, 3.803 registros, todos com 13 colunas, 27 UFs e link PNCP válido; ME/EPP preenchido (729 exclusiva, 599 parcial, 2.475 não). No navegador, a guarda de base velha desligou sozinha (`BASE_FRESCA` verdadeiro) e as estatísticas bateram com a base (3.803 abertas, 1.328 com reserva ME/EPP). Busca real na interface — Madeira e MDF, Curitiba, 300 km — retornou 9 licitações, 3 com reserva ME/EPP, com prazos de 04/01 e 08/01, link do edital e lembrete. Antes do deploy, com base de 15/12, o mesmo endereço exibia “Atualização atrasada: resultados temporariamente indisponíveis” e não entregava resultados: a proteção contra base velha está comprovada nos dois estados.

Monitoramento de falha já existia e não precisou de código: nas notificações da conta, Actions está em “on GitHub, Email (Failed workflows only)”, então workflow que falhar gera e-mail. O frescor é coberto no próprio site pela guarda de dois dias.

Precisão observada: duas das nove linhas de madeira são contratos de musicoterapia classificados pelos itens, não pelo título — o limiar de 30% dos itens aceitou vocabulário de madeira nesses editais. É falso positivo de triagem, não erro de coleta; a lista continua sendo candidata a conferência, não recomendação de participação.

Pendente: observar uma execução agendada (09:17 UTC) antes de apontar clientes para o Pages; o link do Sites (`vale-lance-teste.purple-crow-7930.chatgpt.site`) permanece como rollback e ainda serve a base de 15/12. Alterações locais não commitadas em `edital.py`, `painel.html`, `prospeccao.py` e `dados.js` foram preservadas e não afetam o que o workflow publica (`publicar.py` copia só `index.html`, `piloto.html`, `dados.js` e o resumo).


## Execução agendada confirmada — 27/12/2026

A primeira execução pelo cron rodou sozinha e publicou: `GERADO_EM` 27/12/2026, 4.278 licitações, 27 UFs, 13 colunas em todas. Nada foi disparado à mão. Com isso a continuidade diária deixa de ser promessa de configuração.

Efeito medido dos ajustes na base publicada: setores novos entraram com volume real — uniformes 287, papelaria 253, gráfica 114, EPI 84 (738 ocorrências); madeira caiu de 58 para 51 com o ajuste do artesanato; e nenhuma linha traz mais sistema de gestão (IPM, Betha, Elotech e afins) como portal de disputa, contra 260 na véspera. A deduplicação por UF, município, modalidade, prazo e objeto está ativa.

Não foi possível medir a duração da rodada nem confirmar o efeito do cache de itens: a API pública do GitHub está com limite de taxa nesta máquina e o Chrome estava fechado. Fica para a próxima verificação.

A checagem agendada que eu havia criado no Paseo foi removida: o hook de início de sessão obriga a primeira resposta a perguntar a conta (TEAM ou pessoal), então o agente agendado parou nessa pergunta e não conferiu nada. Monitoramento efetivo continua sendo o e-mail de falha do GitHub Actions mais o bloqueio de base velha no próprio site.
