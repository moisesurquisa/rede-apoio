# Conecta IFPI — Rede Anônima de Apoio Emocional

Projeto acadêmico desenvolvido em Python + Flask para o hackathon do IFPI.

## Funcionalidades
- Check-in emocional sem armazenamento da escolha.
- Conversa anônima entre estudante e ouvinte.
- Pareamento automático com ouvintes disponíveis.
- Filtro demonstrativo de linguagem ofensiva.
- Alerta para mensagens com termos de risco, com indicação do CVV (188).
- Armazenamento temporário em SQLite e exclusão ao encerrar a conversa.
- Conteúdos de acolhimento.

## Executar no GitHub Codespaces

No terminal:

```bash
pip install -r requirements.txt
python app.py
```

Abra a porta **5000** na aba Ports do Codespaces e selecione **Open in Browser**.

## Teste do chat
1. Abra o endereço do projeto em uma janela normal.
2. Clique em "Quero conversar".
3. Abra o mesmo endereço em uma janela anônima ou em outro navegador.
4. Clique em "Quero acolher alguém".
5. As duas janelas devem entrar na mesma conversa.

## Observações importantes
- O protótipo não solicita nome, e-mail ou matrícula.
- O histórico é apagado quando uma das pessoas encerra a conversa.
- Conversas abandonadas são removidas após duas horas, na próxima inicialização de uma requisição.
- A lista de termos de moderação é apenas demonstrativa e não identifica todas as situações de risco.
- Este protótipo não substitui atendimento profissional nem deve ser usado como serviço real sem revisão técnica, institucional, jurídica e de segurança.
- Não publique informações pessoais no chat.
