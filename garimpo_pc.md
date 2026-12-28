# Garimpo pelo navegador do PC (Claude)

Roda no navegador embutido do PC do Felipe (Shein abre sem captcha por lá; do GitHub não). Passos:
1. navigate (aba seed) para https://br.shein.com/pdsearch/organizador%20cozinha/?sort=9
2. javascript_tool: window.__K = Set com os números de produto já usados (regex -p-(\d+) em fila/produtos.json), window.__G={out:[],log:[],done:false}.
3. Loop async (em background, consultar depois com chamada curta): para cada busca [esteira, termo] (A · Casa: organizador cozinha, utensilios cozinha praticos, organizador banheiro, organizador guarda roupa; B · Beleza e moda: acessorios cabelo, skincare ferramenta rosto, colar aco inox, bolsa tiracolo; troque os termos a cada rodada pra variar):
   fetch('https://br.shein.com/pdsearch/'+encodeURIComponent(q)+'/?sort=9',{credentials:'include'}) -> regex dos links /...-p-\d+\.html; pula os de __K; fetch da página do produto; título = <title> sem "| SHEIN"; imagens = img.ltwebstatic.com com /v4/[a-z]+/(spmp|pi)/, sem sufixo _thumbnail/_NxN, sem duplicata; exige >=4 imagens; até 2 por busca.
4. Escolher 8 a 9 itens bons (sem eletrônico, sem frágil, sem roupa, sem item infantil estranho, sem Natal depois de 25/12), título curto em português, "por_que_vale" de 1 frase sem preço.
5. Acrescentar em fila/produtos.json: {id: uuid4, titulo, esteira, link_produto, imagem, imagens_extras (uma por linha), por_que_vale}; commit "Garimpo: N produto(s)" e push (chama o Roteirista sozinho).
6. Depois, links de afiliado (m.shein.com/br/affiliate/convert-link, modo mobile, window.__conv) para os ids novos; salvar em fila/afiliados.json.
Só garimpar se aprovados-não-postados < 12.

## Aprendizado de 22/12
- Dá pra garimpar também pelo Chrome do Mac (extensão), sem captcha.
- Buscar por relevância (sem ?sort=9): vem mais foto de uso. Montar uma página com as miniaturas e escolher pelo olho: só fotos de uso, sem texto, medida ou inglês por cima.
- Medido em 25/12 (81 vídeos): casa 9 views por vídeo, beleza/moda 7,5. Cabelo não é garantia: misturar metade casa/cozinha, metade beleza. Mais vistos: tiara preta 110, capinha de escova de dente 104, escova de frestas 59, forro de gaveta 57, tesoura 5 lâminas 49 (objeto curioso, com uso óbvio).
- Teste A/B de formato desde 25/12: campo `formato` em fila/resultados.json (A antigo, B legenda falada). Comparar views por vídeo em 28/12.

## Meta do Felipe (22/12): no mínimo 15 posts por dia
- Metade dos produtos garimpados passa na Qualidade (11 de 22), então são precisos uns 30 produtos por dia.
- Esta regra vale no lugar do limite antigo de 12: garimpar se houver menos de 20 vídeos prontos, uns 14 produtos por rodada, 3 rodadas por dia.
- Em toda conferência, contar os posts das últimas 24h. Se der menos de 15, achar a causa e avisar.
- 25/12: a voz do Gemini lia a instrução de estilo em voz alta em 45 de 102 posts. Agora o pipeline ouve tudo (Whisper), corta e confere com o roteiro. Em toda checagem, olhar no log da Esteira as linhas "voz confere com o roteiro".
- Só garimpar produto com 4+ fotos boas e diferentes, da MESMA cor da foto principal, com o produto grande e pelo menos 1 em uso. Foto única ou cor misturada reprova.
- 26/12: depois de ~20 buscas seguidas a Shein passa a devolver página vazia (~93 mil letras, sem foto). Quando vier isso em 2 buscas seguidas, parar e deixar pra próxima rodada; no máximo 15 buscas por rodada.
- 26/12 13h: a Shein passou a pedir CAPTCHA nas páginas de produto (a "página vazia" de 93 mil letras É o CAPTCHA). Não resolver nem contornar; abrir UM produto normal na próxima conferência e, se ainda pedir, parar. Estoque reserva: refazer produtos com foto que ficaram com nota 7 a 7,9 ou deram erro de conexão.
- Plano se a Shein seguir no CAPTCHA (26/12 noite): na conferência das 5h, com a cota de voz renovada, devolver pra fila uns 15 produtos nota 6 a 6,8 com 5+ fotos (reprovados na esteira antiga), sem repetir produto já postado; tirar o resultado deles e recriar o pedido pelo fila/roteiros.json.
- 26/12 noite: vídeo 3D (Blender) mora em video3d/<produto>/ (cena.py, rotulos.py, montagem.py); render pelo workflow "Render 3D" (16 máquinas, ~50 min). Formato "3D" em resultados.json: comparar views com A e B.
- Reserva (27/12): ainda há uns 60 produtos nota 5 a 6 da esteira velha (formato "-" em resultados.json) pra refazer se a Shein seguir no CAPTCHA; passa cerca de metade.
- 27/12 13h: lote 2 da reserva refeito (9 de 28 passaram). Sobram uns 19 de beleza nota 5 a 6; casa acabou.

## Escolha de produto pros 3D (28/12, pedido do Felipe: só produto em alta)
- Fonte: painel de afiliado da Shein > Mais vendidos (m.shein.com/br/affiliate/product-ranking), aba Casa e Decoração. Ficha e fotos: m.shein.com/br/affiliate/product/<código>.
- Comissão tem dois valores: "New" (cliente novo, uns 20% + R$ 30 de bônus) e "Ret." (cliente antigo, uns 2%). fila/comissao.json guarda o "New".
- Próximos: bolsa impermeável de praia 507078183; fivela ajustável de cintura 225285219; suporte de cintos e bolsas; expositor de colares; escova pra limpar ventilador; borrifador de azeite 442811623.
- Produto novo não tem voz: gerar com pipeline.tts_melhor. Cereja foi recusada (sem apelo).
- Nunca cortar a voz no meio de frase; só tirar frase inteira.
