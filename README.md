  Projeto de python para liga


__-> interpol_di_rates__

O código busca dados de ajustes de
contratos DI1 no site da B3, filtra os contratos,
calcula os dias úteis até
o vencimento, determina a taxa de juros e gera uma 
curva interpolada de juros 
(spline cúbica). Exporta os resultados para um arqu
ivo Excel e salva um gráfic
o de interpolação. 

NOTE: o códico tem um erro: quando o 
ajuste ainda não foi feito no site
da B3, como o códico usa a função
datetime.today(), ele usa o dia de
hoje e não a ultima atualização 
do site da B3. Esse erro gera distorções grandes
no vertices de vencimento mais próximos.
Concertar isso é relativamente fácil, é só usar o data de última atualização
do site da B3, ao invés da função datetime.today().

__-> correlation_matrix__

O código baixa cotações históricas de moedas, 
ouro e Bitcoin, calcula retornos diários, cria
uma matriz de correlação e salva os dados e resultados
em arquivos Excel.

__-> smarrtfit_word_cloud__

Este código processa as transcrições das 
conferências de resultados da SmartFit em 2024.
Ele extrai o texto dos PDFs, remove palavras 
irrelevantes (stopwords), gera uma nuvem de 
palavras para visualizar os termos mais 
frequentes e salva a imagem.
