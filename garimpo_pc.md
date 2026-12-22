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
- O que deu mais view (perfil @achadinhos.shein.do.dia): cabelo (136, 134, 108). Priorizar cabelo.
