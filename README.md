# Esteira de achadinhos

## Mapa (atualiza sozinho)
<!-- mapa:inicio -->
```mermaid
flowchart LR
  A[Garimpo] --> B["Fila: 14<br/>esperando roteiro"]
  B --> C["Roteirista Gemini<br/>roteiro pronto: 0"]
  C --> D["Voz + vídeo + Qualidade"]
  D -->|nota 8 ou mais| E["Postador<br/>postados: 113"]
  D -->|abaixo de 8| F["Refaz com gancho novo<br/>abaixo da nota: 16"]
  D -->|sem foto| G["Parado: 117"]
  D -->|erro de voz ou rede| H["2ª chance: 14"]
  F --> D
  H --> D
```
<!-- mapa:fim -->

Agentes Voz, Editor e Qualidade rodando de graça no GitHub Actions.

Modo fila (o que está ligado): o agente Ponte (tarefa agendada do Claude) copia do Notion
as linhas em **Gerando voz** pra `fila/pedidos.json` e dá push. O push dispara o workflow,
que escreve `fila/resultados.json`. Na rodada seguinte, a Ponte leva os links de volta pro Notion.
Assim não precisa de token do Notion no GitHub.

1. Lê os pedidos (fila ou Notion direto, se tiver `NOTION_TOKEN`).
2. Narra GANCHO + PROVA/BENEFÍCIO + FECHAMENTO com o Gemini TTS.
3. Monta vídeo vertical 1080x1920: foto do produto ("Imagem do produto" ou a foto do link), TEXTO NA TELA trocando, nome embaixo.
4. Checa duração e volume. Publica áudio e vídeo numa Release do repositório.
5. Grava os links no Notion e manda a linha pra **Revisão Felipe** (ou **Reprovado**, com o motivo).

## Configuração (uma vez)
Settings > Secrets and variables > Actions:
- Secret `GEMINI_API_KEY`: chave do Google AI Studio.
- Secret `NOTION_TOKEN` (opcional): só pro modo Notion direto (`python pipeline.py` sem `--fila`).
- Variável opcional `HOOK_PREFIX`: frase antes do gancho, ex. "Olha o que eu achei!".
- Variável opcional `VOICE`: voz do Gemini (Fenrir, Puck, Orus, Charon...).

Rodar na hora: aba Actions > Esteira > Run workflow.

Teste sem chaves: `python pipeline.py --teste-local --imagem foto.jpg`

## Postador e vitrine
Veja POSTADOR.md (Instagram, desligado) e `sync_site.py` (copia produtos com link de afiliado pro site, via workflow Site, precisa do segredo `PAGES_TOKEN`).
