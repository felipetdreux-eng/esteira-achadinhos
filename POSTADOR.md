# Postador do Instagram (desligado)

Como funciona: o Felipe aprova o vídeo (ou, depois de treinada, a Qualidade aprova sozinha) -> a Ponte coloca o id em `fila/aprovados.json` ->
o workflow **Postador (Instagram)** roda 4x por dia (9h, 12h, 15h, 18h) e posta 1 Reel por vez, se passar em todas as travas.

## Travas (todas valem)
- `config/postagem.json` com `"postar": true` (hoje false). Só o Felipe liga, pedindo no chat.
- Máximo 3 posts por dia, 3 h entre um e outro, só entre 9h e 21h (Brasília).
- Nota da Qualidade >= 8 e a revisão por IA precisa ter rodado de verdade (nota presente, sem "indisponível").
- Vídeo vem só de uma Release do próprio repositório. Nunca de link escrito no Notion.
- Sem preço, sem "barato" no roteiro nem na legenda.
- Aprovação automática (`auto_aprovar`) exige antes: >= 20 vídeos julgados pelo Felipe e >= 90% de concordância (`fila/decisoes.json`).
- Falhou 2 vezes no mesmo vídeo: para e mostra em `fila/postagem_erros.json`.

## O que o Felipe precisa fazer (uma vez)
1. App da Meta (developers.facebook.com): produto "Instagram", login do Instagram, conta @achadinhos.diariosshein como testadora. Gerar o token da conta.
2. Segredos do GitHub no repo esteira-achadinhos: `IG_TOKEN` (token), `IG_USER_ID` (id numérico da conta), `PAGES_TOKEN` (token do GitHub com permissão de escrever nos repos `achadinhosdiarios.github.io` e `midia`).
3. Criar o repo público `achadinhosdiarios/midia` e ligar o GitHub Pages (main, raiz). É a pasta temporária de vídeo: o Instagram só aceita vídeo por link público, e ela é apagada depois de cada post.
4. O token do Instagram vale 60 dias. Renovar antes.
Os tokens são colados por ele nos segredos. Nunca no chat.

## Testar sem postar
Actions > Postador (Instagram) > Run workflow, com "seco" = true: mostra qual vídeo e qual legenda postaria. Localmente: `python postador.py --seco`, `python postador.py --status`, `python -m unittest tests.test_postador`.
