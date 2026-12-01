# Mente em Foco

MVP em Python/Flask para o Hackathon do IFPI: autoconhecimento, diário emocional e acolhimento anônimo entre estudantes.

## Requisitos
- Python 3.10 ou superior
- pip

## Como executar

No terminal, dentro da pasta do projeto:

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

Linux/macOS:
```bash
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Execute:

```bash
python app.py
```

Abra `http://127.0.0.1:5000`.

## Como testar o chat
1. Abra o endereço em uma janela normal e entre como "Preciso conversar".
2. Abra o mesmo endereço em uma janela anônima ou outro navegador.
3. Entre como "Quero ouvir alguém".
4. As duas sessões devem ser pareadas e poderão trocar mensagens.

Para testar em dois computadores na mesma rede, altere o `host` no final de `app.py` para `0.0.0.0` e use o endereço local do computador servidor. Faça isso apenas em uma rede de teste confiável.

## Requisitos do desafio contemplados
- UUID temporário sem formulário de identificação pessoal.
- Papéis de estudante e ouvinte, com pareamento automático.
- Chat com envio e recebimento de mensagens.
- Filtro simples de termos ofensivos.
- Detecção demonstrativa de frases de risco e orientação com CVV 188 / cvv.org.br.
- SQLite para mensagens e registros do diário.
- Exclusão do histórico da sala, dos participantes e dos registros associados ao encerrar.

## Limitações importantes
- Este é um protótipo acadêmico, não um serviço de saúde mental nem um sistema de emergência.
- A moderação por palavras-chave é limitada: pode deixar passar mensagens preocupantes ou gerar alertas indevidos. Não substitui avaliação humana.
- O MVP usa polling HTTP, adequado para demonstração, não para alta escala.
- O banco SQLite é local. Para demonstração, não exponha o servidor publicamente.
- Em produção, seriam necessários HTTPS, proteção contra abuso, revisão de privacidade, controles operacionais e orientação de profissionais qualificados.
- O protótipo não coleta nome, e-mail ou matrícula. Evite adicionar logs de conteúdo, IPs ou outros dados identificáveis.
- Os registros do diário são apagados quando a sessão é encerrada. Se o usuário fechar o navegador sem encerrar, os dados podem permanecer até a limpeza de sessões expiradas na próxima inicialização do servidor (limite de quatro horas). Para a demonstração, encerre a sessão pelo botão.

## Estrutura
```text
mente_em_foco/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```
