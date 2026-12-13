# Esteira de achadinhos

Agentes Voz, Editor e Qualidade rodando de graça no GitHub Actions, todo dia às 10:23 (Brasília).

1. Lê no Notion ("Esteira de Vídeos") as linhas com Etapa = **Gerando voz**.
2. Narra GANCHO + PROVA/BENEFÍCIO + FECHAMENTO com o Gemini TTS.
3. Monta vídeo vertical 1080x1920: foto do produto ("Imagem do produto" ou a foto do link), TEXTO NA TELA trocando, nome embaixo.
4. Checa duração e volume. Publica áudio e vídeo numa Release do repositório.
5. Grava os links no Notion e manda a linha pra **Revisão Felipe** (ou **Reprovado**, com o motivo).

## Configuração (uma vez)
Settings > Secrets and variables > Actions:
- Secret `GEMINI_API_KEY`: chave do Google AI Studio.
- Secret `NOTION_TOKEN`: token da integração do Notion (conectada à Esteira).
- Variável opcional `HOOK_PREFIX`: frase antes do gancho, ex. "Olha o que eu achei!".
- Variável opcional `VOICE`: voz do Gemini (Fenrir, Puck, Orus, Charon...).

Rodar na hora: aba Actions > Esteira > Run workflow.

Teste sem chaves: `python pipeline.py --teste-local --imagem foto.jpg`
