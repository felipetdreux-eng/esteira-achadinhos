# Receita do vídeo 3D (leia inteira antes de começar)

Um vídeo por agente. Reel vertical de 8 a 12 s, 30 fps, feito em Blender pelo Python (`bpy`), com cara de propaganda.
O Felipe aprovou este padrão: kit de potes, moedor de alho, debulhador de milho, prateleira. Mantenha o nível deles.

## Preparar
- Trabalhe num clone só teu do repo (nunca dois agentes na mesma pasta).
- `pip install --break-system-packages bpy==5.3.1 numpy pillow` (bpy precisa de Python 3.13; se não houver, `uv python install 3.13` e um venv) e `ffmpeg` com libs do Blender (`libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libsm6 libxkbcommon0`).
- Todas as etapas têm comando em `python3 video3d/fabrica.py` (rode sem argumento pra ver).

## Etapas
1. `proximo "<teu nome>"`: reserva o produto. Abra a grade de fotos e estude a forma, as partes, a cor e como se usa.
2. Bole a história em 4 ou 5 cenas ANTES de modelar:
   - Cena A (0 a ~2,5 s): o problema ou o choque. O quadro 0 é a capa: produto visível, ação começando, título limpo por cima do fundo.
   - Meio: o produto funcionando de um jeito gostoso de ver (cair, encaixar, cortar, esticar, encher, pular). Um detalhe de perto.
   - Final: o produto pronto, em uso ou em várias unidades, com movimento até o último quadro. O último quadro volta pro clima do primeiro (mesma câmera e fundo), pra emendar quando o vídeo repete.
3. `voz <slug> "<texto>"`: 22 a 32 palavras, português do Brasil falado, frases curtas. Começa pela dor ou pelo choque, diz o que o produto faz, e termina com UMA frase curta (até 7 palavras, até 1,8 s) que dê vontade de mandar pra alguém daquele produto: "Manda pra quem vive perdendo tampa." NÃO fale "link na bio" nem "segue a página": isso comia 3,5 s, uns 30% do vídeo, e derruba a retenção. O link fica só escrito na tela e na legenda. Só fato que as fotos ou o título provam. Nada de preço, "barato", promessa de saúde, marca.
4. Modele `video3d/<slug>/cena.py`, com os cortes casados com os tempos da voz (some 0,32 s).
5. `testa <slug> 0,12,...` com uns 16 a 20 quadros (começo, meio e fim de cada cena). OLHE a grade. Corrija e repita até ficar bom (normal: 2 a 4 voltas).
6. Escreva `montagem.py` e `legenda.txt`.
7. `render <slug>`; se disser "AINDA RENDERIZANDO", chame `espera <slug>` até acabar. Tem que dar "OK" na conta de quadros.
8. `monta <slug> 0,...` e OLHE a grade de novo (legenda, título, cortes).
9. Passe na lista de qualidade abaixo. Só então `entrega <slug> "<gancho>"`.
Se o produto não rende (foto ruim, forma impossível), `solta <slug> "motivo"` e pegue outro.

## Código: reaproveite
- Leia `video3d/alho/cena.py`, `video3d/prateleira/cena.py` e `video3d/bolsa/cena.py`: são os modelos a seguir. O comando `main`, o estúdio e a câmera vêm de `potes/cena.py`; você importa `../alho/cena.py` como `H` e usa `B, K, G = H.B, H.K, H.G`.
- Peças prontas: `H.loft` (perfis arredondados empilhados), `H.caixas` (várias caixas numa malha), `K.tubo` (tubo por pontos), `B.rr` (retângulo arredondado), `deitado` e `fita` (bolsa), `Item.poe` (prateleira: coisa caindo no lugar com amasso e quique), `roupa` e `louca` (prateleira), `B.simula` (bolas caindo e se empilhando), `B.agua_malha` (água), `G.folha`, `G.catmull`, `G.Mole` (amassa de verdade), `voa` (milho: balística com quique).
- `cena.py` precisa de: `TOTAL = <número>` numa linha própria, `CORTES = [("A", 0.0), ...]`, `class Filme` com `__init__` (reset, materiais, estúdio, câmera, objetos) e `pose(f)`, e no fim `B.TOTAL, B.CORTES, B.Filme = TOTAL, CORTES, Filme; B.main()`.
- `pose(f)` calcula tudo a partir do quadro, sem guardar estado: 16 máquinas renderizam pedaços diferentes. Todo acaso com `random.Random(semente)`.
- Corte de cena sempre em quadro inteiro (tempo x 30 = inteiro).
- Esconda tudo com `hide_render = True` no começo de `pose` e ligue só o da cena.
- Malha que muda de forma por quadro precisa ter nome começando com `agua` (fica fora do borrão de movimento).
- Objeto que gira usa `rotation_mode = "QUATERNION"`.

## Feito pra ser recomendado (29/12)
O Instagram mede, nesta ordem de peso pra quem não segue: tempo assistido, envios por DM e curtidas por alcance.
- Segundo 0: o problema já ACONTECENDO, nada de produto parado. O resultado aparece até 2,5 s.
- Algo novo na tela a cada 1,5 a 2 s (corte, impacto, revelação). O momento mais gostoso fica no meio, não no fim.
- Gancho fala da situação da pessoa ("Abriu o armário e a tampa caiu?"), não do produto ("Suporte de tampas").
- Cada vídeo tem uma cara própria: não repita cor de fundo, abertura nem jeito de terminar dos 5 últimos da fila.

## Formato "absurdo" (teste de 30/12, liberado pelo Felipe)
Os vídeos prendem, mas ninguém manda pra ninguém: têm cara de propaganda. Se `proximo` disser `FORMATO: absurdo`, o vídeo é uma piada curta em 3D, e a meta é a pessoa mandar pro amigo.
- O problema do dia a dia é levado ao exagero impossível (avalanche, tsunami, buraco negro) e PIORA a cada corte. Uma ideia só, que se entende sem som.
- O produto entra só depois da metade, resolve num estalo, e o final tem uma última graça (o problema tenta voltar, o objeto desiste).
- Voz: narrador sério contando a tragédia (o Voz 3D já usa a voz calma de `vozes_estilo.json`), 14 a 20 palavras, frases de até 5. O Felipe achou a voz animada e acelerada MUITO irritante: nunca acelere com `atempo` acima de 1,08; se não couber, corte palavra ou alongue a cena. Não descreva o produto. Última frase é a piada, não "manda pra quem".
- Exagere o PROBLEMA, nunca o que o produto faz: o que ele faz na cena tem que ser verdade. O exagero tem que ser claramente impossível.
- Nada de humilhar pessoa, tema pesado, marca, rosto ou personagem conhecido.
- Título do gancho no tom de notícia ou meme próprio ("Tragédia na cozinha"). "Link na bio" só escrito, no fim. Legenda curta e engraçada, com a linha do @, "Animação 3D ilustrativa do produto." e #publi.
- Na lista de qualidade, troque os itens 9 e 10 por: a piada se entende em 2 s? A última cena dá vontade de mandar pra alguém?
Se não disser nada, é o formato normal, abaixo e acima.

## Visual
- Fundo liso infinito de UMA cor forte que contraste com o produto. O render clareia muito: use cor escura no código. Já usadas: petróleo, menta, violeta, azul, vermelho, verde-floresta, ciano. Varie. Evite laranja e amarelo claros (lavam) e verde vivo (vira chroma key).
- Cor do produto igual à da foto. Se ficar neon ou lavada, escureça o valor.
- Câmera sempre em movimento lento (orbita e aproxima com `suave`). Lente 60 a 62. Largura visível = 0,327 x distância; altura = 0,58 x distância. Nada importante encostado na borda.
- Título em y 285 a 460 (px de 1920), legenda em y 1490: o produto fica entre 480 e 1420. No quadro 0 o título não pode tapar o produto.
- Física com peso: queda acelera, impacto amassa e volta (`exp` x `cos`), câmera treme um pouco no impacto.
- Água, vidro e metal rendem muito. Plástico translúcido: use `Alpha`, não vidro dentro de vidro.
- Celular, frasco e embalagem sempre genéricos: sem marca, logo, personagem ou rosto.

## Montagem e som
- Copie `video3d/alho/montagem.py`: troque `LEG` (blocos de até 17 letras, tempos da voz, 1 = amarelo), os títulos e `efeitos`.
- Gancho em duas linhas: caixa preta e caixa amarela, até ~18 letras por linha. "Link na bio" e "animação 3D ilustrativa" na última cena.
- Um som pra cada impacto, no instante exato da cena.
- NUNCA corte a voz no meio de frase. Se passar do tempo, refaça o texto.

## Legenda (`legenda.txt`)
Teste de 30/12: se `proximo` disser `LEGENDA: curta`, escreva só isto, em até 100 letras no total: uma pergunta curta sobre o problema (até 45 letras) e, na linha de baixo, "Link de afiliado em @achadinhos.shein.do.dia #publi". Nada mais. Se disser `normal`:
Problema em uma linha, o que o produto faz em uma ou duas, "Animação 3D ilustrativa do produto.", logo na SEGUNDA linha "Link do produto no perfil, é só tocar: @achadinhos.shein.do.dia (link de afiliado)" (o @ é clicável e leva ao perfil), uma pergunta fácil de responder sobre o problema, "Segue a página: todo dia tem achado novo.", e 5 hashtags com #achadinhos #shein ... #publi. Sem preço.

## Lista de qualidade (tudo "sim" antes de entregar)
1. Dá pra reconhecer o produto da foto em qualquer quadro?
2. O quadro 0 funciona como capa, com título legível e produto à vista?
3. Alguém entende pra que serve SEM som?
4. Nenhuma peça atravessa outra, flutua sem motivo, some ou pisca?
5. Nada cortado na borda sem querer, nem escondido pela legenda?
6. Tem pelo menos um momento muito satisfatório?
7. A fala é verdade pelo que a foto mostra?
8. A conta de quadros deu OK?
9. O problema acontece no segundo 0 e o resultado aparece até 2,5 s?
10. A última fala tem até 1,8 s e dá vontade de mandar pra alguém?

## Proibido
Postar por fora da fila, mexer em `config/postagem.json`, pôr nota, preço, segredos, contornar captcha ou login, mexer no produto de outro agente. A trava de comissão do `postador.py` não pode ser afrouxada.

## Aprendizados
- Vidro e plástico transparente na cena inteira (bolsa) renderizam em ~42 min, contra ~28 do resto: use só onde o produto pede.
- Borrifador (fundo berinjela `(.036, .008, .085)`): `Nevoa` faz spray (gotinhas numa malha só + fumaça em plaquinhas; exige `transparent_max_bounces = 256`, senão a fumaça fica preta), `Frasco.enche` deixa o líquido sempre na horizontal com o frasco inclinado, `Fio` faz o fio e a poça; névoa grande perto da câmera pesa: render de ~70 min.
- Prateleira da pia (fundo ferrugem `(.150, .020, .008)`): reuse `armario` (pia, cuba, torneira), `Cano` (sifão que balança), `frasco`, `esponja` e `rolo` de `prateleira-pia/cena.py`; metal com `Metallic=1` pega a cor do fundo, use .45; título em caixa de 2 linhas precisa de 155 px entre os centros; voz ou render parado mais de 10 min costuma ser o `apt-get` do GitHub travado: na voz, cancele a tua execução e dispare `voz3d.yml` de novo.
- Suporte de tampas (fundo magenta `(.185, .007, .078)`): reuse `Coisa` (peça em pé no vão, com bamboleio), `tampa`, `prato`, `livro`, `tablet` e `armario` de `suporte-tampas/cena.py`; peças voando juntas se atravessam, e `afina_queda.py` acha sozinho os tempos sem batida; gota com `Transmission` em cima de peça parece sujeira, use `Alpha` .30; `vazio` nasce em QUATERNION, então `rotation_euler` nele não faz nada; produto entre y 440 e 1430, senão a legenda tapa a base; o clone pode vir sem branch: rode `git checkout -B main origin/main` antes.
- Papel toalha (fundo azul-royal `(.004, .030, .150)`): reuse `Rolo` (rolo cuja fita sai de verdade e a estampa corre junto), `Folha` (folha solta que voa, pousa e fica manchada), `poca`, `Suporte` e `saboneteira` de `papel-toalha/cena.py`; o GitHub não tem pillow, então pinte textura só com numpy; peças que voam: confira batida por número (distância dos vértices ao cilindro por quadro) antes de renderizar; se a ação passa pelo topo, tire o título nesses quadros e volte depois; poça ou objeto baixo na cena pede legenda em y 1580.
- Caixa de cabos (fundo turquesa-petróleo `(.0, .098, .100)`): reuse `Fio` (cabo que desliza pelo próprio caminho: `reamostra` move uma janela ao longo da linha, então desembola, entra no vão e sai sem esticar nem atravessar), `rolinho` (cabo enrolado), `malhas_plugue`, `Caixa` e `ninho.py` (nó de 8 cabos afastados até zero cruzamento, salvo em .npz e lido pelas máquinas) de `caixa-cabos/cena.py`; plugue rígido em curva fechada fura a parede, esconda quando entra; render de ~25 min.
- Organizador de pia (fundo vinho `(.085, .004, .016)`): reuse `escorre` (água em metaballs que cai, corre numa rampa, despenca e respinga; ~400 gotas/s pra parecer fio contínuo), `Cuba` (água suja com ondas e espuma), `bancada` (pia com torneira), `mat_esponja` (poros, escurece molhada), `curva` (arame dobrado), `Pano` (cai e pendura) e `bate.py` (acha batida sozinho) de `organizador-pia/cena.py`; móvel embaixo da cuba tem que ser oco; último quadro = objeto voando pro lugar do quadro 0 emenda o vídeo; render de ~25 min.
- Prateleira de bancada (fundo verde-musgo `(.030, .050, .010)`): reuse `ilha` (bancada solta com portas), `terra`, `creme`, `cobre`, `lata`, `tigelas`, `caneca`, `pote` (vidro com grãos), `Pizza` (massa que faz ploft e cobertura chovendo), `afina_voo.py` (acha em 1 min voos de 18 peças quase sem batida) e `bate.py` (BVH, confere qualquer par) de `prateleira-bancada/cena.py`; fazer a cena inteira como função `acao(t)` deixa rebobinar até o quadro 0 no fim, e o vídeo emenda perfeito; coisa que cai precisa nascer acima da borda (h ~4,9), senão aparece do nada; render de ~22 min.

- Toucas elásticas (fundo roxo-uva `(.060, .010, .165)`): reuse `filme` (plástico fininho: transparente + brilho nas rugas, sem vidro), `Touca` (filme com elástico franzido que vai de solta a esticada em qualquer contorno: círculo, oval, quadrado), `melancia`, `morango`, `espiga`, `amontoa` (monte de bolas em cone na vasilha), `Prato.fecha` (calcula a altura do domo pela comida), `caminho` (coisa que bate, escorrega e cai por pontos) e `bate.py` de `tampas-elasticas/cena.py`; objeto baixo na frente pede legenda em y 1590; reserve ~45 min de render (uma das 16 máquinas atrasou 10).
- Luva de silicone (fundo caramelo-queimado `(.175, .060, .004)`): reuse `Luva` de `luva-silicone/luva.py` (contorno da foto inflado por `molde.py`, com dedão que fecha, relevo que brota em onda, punho xadrez e manga), `frigideira` + `panqueca` (vira no ar), `fogao` com chama azul, `Pano` (pano de prato dobrado, queima e voa), `forno` + `bandeja` + `pao`, varão com `gancho`, `Fumaca` leve e `trilho` (chaves com ou sem parada) de `luva-silicone/cena.py`; metal em brasa com emissão acima de 2,5 vira rosa; no `bate.py`, vale o número de sobreposições, a profundidade engana em casca aberta; render de ~25 min.
- Puxa-saco de tela (fundo azul-céu `(.040, .150, .300)`): reuse `dobra.py` (sacola de alça simulada como pano de verdade com numba, só na tua máquina; vira `sacolas.npz`: `bola`, `solta`, `puxa` = sai apertada do furo e abre inteira, `mae` = cheia que murcha e vira bolinha; em ~30 s, e serve pra qualquer pano, toalha ou tecido), `sacola_mat` (plástico fino sem transparência, leve de render), `Tubo` (tela, rede hexagonal e elástico que estufam por quadro) e `gancho` de `dispensador-sacolas/cena.py`; peça que vai aparecer no meio da cena precisa já estar no lugar enquanto escondida, senão o borrão sai riscado; cena alta pede as luzes subindo junto (`s.luz`); render de ~28 min.

- Organizador de gaveta (fundo carmim `(.170, .012, .030)`): reuse `monte.py` (28 meias como pano de verdade numa gaveta que abre num puxão, 10 s com numba, vira `monte.npz`), `Meia` + `rolando` (meia aberta em L que se enrola sozinha até virar rolinho, com estampa por `desenho`), `Peca` + `curva` (calcinha ou cueca que dobra em três e ao meio; serve pra camiseta e pano), `Caixa` (tela com trama e viés, `dobra` deita tudo igual paralelogramo) e `Comoda` (gaveta que abre e bate) de `organizador-gaveta/cena.py`; objeto escondido que aparece no quadro seguinte precisa ter a posição E a escala certas antes, senão risca; um quadro ruim se conserta renderizando só ele aqui e trocando com `overlay=enable='eq(n,N)'`, sem refazer tudo; render de ~28 min.
- Tábua de metal (fundo esmeralda-petróleo `(.0, .080, .058)`): reuse `Fatiado` (qualquer comida em rodelas: a faca corta e cada fatia deita na pilha sem atravessar; troque só `perfil` e `pinta`; já tem pepino, laranja e beterraba), `faca` + `golpe` (batida no tempo dos cortes), `escovado` (inox escovado sem estourar: base .40, Metallic .92, e luz `contra`/`topo` baixas com a peça deitada), `madeira_velha` (manchada e riscada), `agua` (jato que bate e escorre em chapa inclinada) e `bate.py` de `tabua-metal/cena.py`; gire o objeto metaball junto com a chapa, senão a água sai em degraus; voz longa: `atempo=1.10` no .m4a e tempos do .json divididos por 1,1; `import bmesh` só depois de `import bpy`; render de ~25 min.
- Carrinho de 4 andares (fundo rosa-choque escuro `(.215, .026, .080)`): reuse `arco` (voo balístico com a mesma gravidade pra todos: quem cai mais tarde voa mais alto, então 24 peças e as bandejas caem na ordem certa quase sem batida), `Carro` (bandejas soltas, rodízio que vira e roda que gira), `cadeira` com pano no encosto, `livro` (em pé ou deitado), `lapis`, `canto` (máquina de lavar e geladeira com vão) e `bate.py 0,40,88` de `carrinho-giratorio/cena.py`; na troca de objetos no fim, deixe o próximo produto já entrando antes de o outro sair, senão sobram quadros vazios; fundo rosa acima de .30 no vermelho fica neon; render de ~25 min.
- Descascador (fundo índigo `(.042, .034, .200)`): reuse `fios.py` + `golpes.py` (tirinhas e casca que saem da lâmina, caem e se empilham de verdade, corda com colisão em numba só na tua máquina, vira `fios.npz` em ~40 s; `monte` = chuva de tirinhas no prato, serve pra macarrão e espaguete de legume), `Legume` (cenoura ou pepino em pé que vai perdendo a casca e ganhando sulcos onde a lâmina passou), `rama`, `ralador`, `prato`, `Raspa` (migalhas caindo) e `Descascador` de `descascador/cena.py`; legume liso em pé com ponta redonda fica com forma feia (parece outra coisa): ponha rama em cima ou corte reto; render de ~38 min.

- Escova de couro cabeludo (fundo ameixa-lilás `(.125, .040, .150)`): reuse `penteia` + `fios`/`poe_fios` (cabelo de verdade em Curves, 17 mil fios mexidos por quadro com numpy; cabeça de costas, sem rosto; serve pra turbante, presilha, tiara, pente), `espuma` (bolotas em metaball que crescem, abrem espaço pra peça e a água leva), `shampoo` (fio que cai e escorre pelos fios), `Mole` (metaball com lista de pontos e raios), balão que quica e amassa em `tomadaC`, bolha de sabão só com borda e `Escova` (cerdas que entortam) de `escova-couro/cena.py`; peça grande andando de lado em close: faça a câmera seguir 60% do movimento e teste os extremos, senão corta na borda (custou um render inteiro); render de ~40 min.
- Toalha turbante (fundo azul-piscina `(.006, .115, .215)`): reuse `turbante.py` (`vestido` = capuz + rabo que torce, vira e prende, tudo por parâmetro; `aberta`, `rolo`, e `Felpa` = pelinhos em qualquer grade, deixa pano, pelúcia ou tapete muito real), `Malha` (grade + felpa por quadro), `Cabo` (elástico que estica), `molha` + `prepara_sobe` (cabelo molhado que sobe num rabo e cai), `busto` (cabeça lisa de vitrine, sem rosto), `poca` (água que some por onde o rolo passa) e `botao` de `toalha-turbante/cena.py`; o fundo só existe de um lado, então pra dar a volta gire o objeto, não a câmera; nunca rode `pip download` dentro do repo (`git add -A` leva tudo); render de ~40 min.
- Mini fouet, 1º no formato absurdo (fundo verde-oliva `(.060, .078, .030)`): reuse `Leite` (líquido em copo com riscos que viram um tom só, espuma, funil e ondas, sem metaball e leve), `grumo` (bola de pó com crateras, vira planeta com `sub=7`), `Fouet`, `colher`, anel de pó + `s.orb` (coisas em órbita que caem pra fora), `bate.py` e o som `boing` de `fouet/cena.py` e `montagem.py`; o produto parado no canto desde o quadro 0, reagindo como bicho, resolve a capa sem estragar a piada; etiqueta de tamanho no título ("3 cm, 30 cm, 2 METROS") conta a piada sem som; função que mexe na cena pra `t` negativo deixa o fim voltar pro quadro 0; voz com `atempo=1.12`; render de ~25 min.
- Kit de cachos sem calor (fundo cacau-vinho `(.050, .017, .017)`): reuse `Longo` (cabelo dos dois lados com os mesmos índices em `liso`, `enrolado(w)` numa faixa e `cacheado(osc)`; trocar de penteado é só misturar pontos; serve pra tiara, garra, presilha e pente), `Franja` (`lisa`, `rolada` no rolinho e `curva`), `Rolo` (velcro com ganchinhos e miolo dourado), `Faixa` (cetim que segue e escorrega por qualquer linha), `malha_xuxinha`, `Chapinha`, `Fumaca` + `mat_fumo` e `luz(noite, manha)` de `kit-franja/cena.py`; `transparent_max_bounces` tem que ser posto dentro de `pose`, senão a fumaça fica preta; pra filmar de perfil, gire o objeto `fundo` junto (38 graus); cabelo em quase todo quadro deixa o render em ~90 min, então comece cedo.
- Garra com strass (fundo verde-joia `(.002, .070, .040)`): reuse `garra.py` (piranha parametrizada: contorno da foto vira malha de beirada redonda em casca curva, dentes que se encaixam, `abre(graus)`, `perola` = madrepérola, `strass` facetado e `brilha` = faíscas nas pedras, também em varredura; troque só o contorno pra outra garra), `Cima` (metade de cima do cabelo em rabo, solta ou presa na garra), `debaixo` (cabelo rente da linha do meio pra baixo), `mecha` (mecha deitada que aperta no meio), `Fita` (elástico que arrebenta) e `faz_regua` de `garra-strass/cena.py`; o cabelo tem que se juntar ANTES de a garra fechar, senão os fios passam por cima dela; toda troca de câmera precisa estar em `CORTES`, senão o borrão mistura as duas cenas; `mira` gira fundo e luzes junto com a câmera; render de ~55 min.
- Chapéu de palha, 2º no formato absurdo (fundo azul-noite `(.034, .046, .185)` que esquenta até vermelho `(.200, .020, .003)` conforme `calor(t)`): reuse `chapeu.py` (`Fios` = milhares de fios trançados numa malha só, `Sup` = qualquer superfície vira trama com `corda`, zigue-zague vazado e trança diagonal; serve pra bolsa, cesto, jogo americano, tapete e qualquer palha ou crochê; `Jugular` = cordão com conta e franja que balança), `Picole` (derrete por parâmetro, com pingos, poça e sementes), `Sol` (raios que espetam e murcham, óculos, mala), `Ilha` (areia + mar que ferve e seca), `Guarda` (guarda-sol que murcha igual flor), `Castelo` (escorre feito cera) e `BolaPraia` (estufa e estoura) de `chapeu-palha/cena.py`; coisa que brilha fica pêssego se a cor base for clara, use base x .13 e emissão .80; pra encurtar a voz corte só o silêncio e confira o volume em dB antes, porque o tempo do .json acaba antes do "s" final; render de ~35 min.
