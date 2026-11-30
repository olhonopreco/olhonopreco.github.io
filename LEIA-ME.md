# Robô de Ofertas — renda extra com links de afiliado

## Como funciona
1. Você tem um **canal no Telegram** de promoções.
2. O robô busca sozinho produtos bem avaliados e com boa comissão na **Shopee** (API oficial de afiliados) e publica no canal a cada 2 horas, das 8h às 22h.
3. Quem compra pelo link → você ganha comissão (Shopee: em geral 3% a 10%+ do valor).
4. Links de **Mercado Livre / Amazon / AliExpress** você cola em `links_manuais.txt` e ele publica também.

## O que SÓ VOCÊ pode fazer (uma vez, ~40 min no total)
Eu não posso criar contas nem digitar CPF/dados bancários por você.

**1. Shopee Afiliados (o principal)** — affiliate.shopee.com.br
- Cadastre-se com seu CPF e conta para receber.
- Depois de aprovado, vá em **Open API** e peça acesso. Você recebe um **AppID** e uma **Secret**.

**2. Telegram (onde as ofertas aparecem)**
- Crie um **canal público** (ex.: "Achadinhos do Dia").
- No Telegram, fale com **@BotFather** → `/newbot` → copie o **token**.
- Adicione o bot como **administrador** do canal.

**3. Opcionais (mais lojas)**
- Mercado Livre Afiliados: mercadolivre.com.br/afiliados — gere os links no site e cole no `links_manuais.txt`.
- Amazon Associados: associados.amazon.com.br — você recebe uma *tag* (ex.: `seunome-20`); coloque em `amazon_tag`.

**4. Ligar o robô**
- Copie `config.exemplo.json` para `config.json` e preencha token, canal, AppID e Secret.
- Teste: `python robo_ofertas.py --simular`
- Ligue o automático: `powershell -ExecutionPolicy Bypass -File instalar_agendamento.ps1`

## A parte que decide se dá dinheiro: GENTE no canal
O robô posta, mas **sem pessoas no canal ninguém compra**. Nas primeiras semanas:
- Mande o link do canal nos seus grupos de WhatsApp (família, trabalho, bairro, igreja) e no status.
- Poste no seu Instagram/Facebook. Dezembro (presentes de Natal) é a melhor época do ano para isso.
- Não faça spam em grupos de desconhecidos — dá banimento e não converte.

## Expectativa honesta
- Uma venda média rende uns **R$ 2 a R$ 8** de comissão. Para ~R$ 100 no mês são ~20–40 vendas.
- Com 50–200 pessoas no canal isso é possível, mas não garantido no 1º mês.
- A comissão só é liberada depois que o cliente recebe o produto; vendas de dezembro podem cair na conta só em janeiro.

## Arquivos
- `robo_ofertas.py` — o robô · `config.json` — suas chaves (**não compartilhe**)
- `links_manuais.txt` — suas ofertas manuais · `robo.log` — o que foi postado/erros · `enviados.json` — evita repetir
