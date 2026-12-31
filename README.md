# Inventário de Baia

**[Ver o app funcionando](https://inventario-baia-ljjkck46qkkvpqb5hgkftc.streamlit.app/)**

Trabalho com classificação de materiais em siderurgia e convivo com um
problema simples de explicar e difícil de resolver: quanto de sucata tem
dentro de cada baia?

No dia a dia, o inventário é feito no olho. Uma vez por ano, a empresa
contrata uma medição profissional para fechar o estoque direito. Entre uma
medição e outra, quem precisa acompanhar o material fica na estimativa de
cabeça — e o monte não ajuda: a sucata tem muito vazio entre as peças, a
densidade muda conforme o tipo de material e o jeito que ele foi despejado,
e o monte raramente fica nivelado.

Este projeto é a minha tentativa de deixar o dia a dia um pouco menos no
chute. Não substitui a medição oficial. A ideia é ter uma estimativa rápida,
registrada e com margem honesta, para acompanhar a evolução do estoque entre
uma medição e outra.

## Como funciona

A tela principal é um passo a passo simples, pensado para usar no
celular, no pátio, com qualquer idade: 1) qual é o material, 2) quanto do chão está
ocupado e qual a altura do monte, 3) qual é o formato do monte — com desenho de cada
formato — e 4) o resultado, com o peso estimado em fonte grande, como
faixa ("entre X e Y toneladas"). Letra maior, botões grandes e poucos
campos por vez: medidas da baia, densidade e margem ficam recolhidos
nos Ajustes, para quem quiser mexer.

A baia é um retângulo de 10 x 25 x 8 metros (as medidas são editáveis).
Ocupação e altura são duas perguntas separadas, porque na operação elas
não andam juntas: a baia pode ter material em só 25% do chão, mas com um
monte de 5 metros de altura. Então você informa:

- quanto do chão da baia está ocupado, em percentual da área;
- qual a altura do monte, em metros.

O volume da caixa é a área do chão (10 x 25) vezes a ocupação vezes a
altura do monte. Exemplo: 25% do chão com monte de 5 m em cume dá
10 x 25 x 0,25 x 5 x 0,85 = 265,6 m³. E a baia cheia — 100% do chão,
8 m de altura, topo plano — continua dando os mesmos 2.000 m³ de antes.

Só que o monte dentro da baia raramente é um bloco: ele forma cume ou cone
e deixa canto vazio. Por isso o volume da caixa recebe um fator de correção
conforme o formato do monte:

- topo plano (nivelado): fator 1,00 — ocupa a caixa toda;
- cume (crista no meio): fator 0,85;
- cone (pico no meio): fator 0,70.

Esses fatores são estimativas de partida, não medição. A ideia é calibrar
com o tempo, comparando a estimativa com pesagem real e com a medição anual
contratada.

Outro exemplo: chão todo ocupado com monte de 4,8 m em cume tem caixa de
10 x 25 x 4,8 = 1.200 m³ e volume corrigido de 1.200 x 0,85 = 1.020 m³.
Com densidade de 0,8 t/m³, o peso central é 816 t e a faixa, com margem
de ±20%, vai de 652,8 a 979,2 t.

Com o volume estimado, o app converte para peso usando a densidade aparente
do material, em toneladas por metro cúbico. Como sai material diferente da
mesma baia, cada tipo tem a sua densidade cadastrada num catálogo editável:
shredder (sucata triturada), sucata pesada, sucata mista/leve, chapa e
estamparia, cavaco — e dá para adicionar, editar e excluir tipos. Ao
selecionar o material, a densidade dele preenche o campo e continua
ajustável na mão. Os valores iniciais são genéricos, para calibrar: o
shredder, por exemplo, costuma ficar entre 0,9 e 1,2 t/m³ na literatura de
sucata, então o padrão dele é 1,00; cavaco e chapa ficam bem abaixo disso.
O resultado sai como faixa, com margem configurável (padrão de ±20%),
porque um número único passaria uma precisão que a estimativa não tem.

Cada medição pode ser salva num banco SQLite local, com data, baia,
material, ocupação do chão, altura do monte, formato do monte, densidade usada e peso estimado. A aba de histórico mostra a
evolução do peso ao longo do tempo e a tabela das medições. As medições de
exemplo que já vêm no app são simuladas e estão marcadas como simuladas.

## Calibração com pesagem real

Estimativa boa é estimativa conferida. Quando a baia é esvaziada e o
material sai pesado na balança, dá para confrontar o peso real com o que
o app tinha estimado para aquele material. Esse confronto tem nome no
mundo de inventário: reconciliação.

Na aba Calibração, você registra a pesagem real junto da estimativa —
escolhendo uma medição já salva ou informando os valores. O app calcula
o erro em toneladas e em percentual, guarda o histórico e mostra duas
coisas que importam:

- o viés: se a estimativa erra sempre para o mesmo lado, o problema não
  é o olho de quem mediu, é um parâmetro errado — quase sempre a
  densidade aparente;
- a densidade calibrada: o valor que melhor explica as pesagens reais,
  com o erro médio antes e depois do ajuste. Dá para aplicar na
  estimativa com um clique ou continuar ajustando na mão.

Com poucas calibrações, o app avisa que a sugestão ainda é fraca: uma
pesagem só pode ter sido um monte fora do padrão. E a densidade calibrada
absorve também parte do erro do fator de formato — ela calibra o
conjunto, não a densidade pura do material.

A calibração é separada por material: shredder e cavaco não podem dividir
a mesma média, senão os dois calibram errado. Se um tipo ainda não tem
pesagem registrada, o app mostra a referência geral, avisando que é geral.
Ao aplicar a densidade calibrada, ela vira o novo padrão daquele tipo no
catálogo.

Nos exemplos simulados que vêm no app, o shredder estimado com densidade
0,90 fica sistematicamente abaixo da balança; a calibração dele aponta
perto de 0,98 e o erro médio cai para menos de 1%. A sucata mista dos
exemplos calibra perto de 0,66. São números fictícios, só para mostrar o
mecanismo funcionando.

## Como rodar

```bash
pip install -r requirements.txt
streamlit run app.py
```

Testes da lógica de cálculo:

```bash
python -m unittest discover -s tests
```

Também dá para rodar com Docker, sem instalar nada na máquina:

```bash
docker build -t inventario-baia .
docker run --rm -p 8501:8501 inventario-baia
```

Depois é abrir `http://localhost:8501`. O banco SQLite fica dentro do
container, na pasta `dados/`; para guardar as medições entre uma execução
e outra, monte um volume nessa pasta.

## Limitações, sem maquiagem

- Os fatores de formato (1,00 / 0,85 / 0,70) são estimativas de partida.
  Monte de verdade é irregular — cume torto, vale, canto vazio — e nenhum
  fator único acerta sempre.
- A densidade aparente é um chute educado enquanto não for calibrada com
  pesagem real. Sucata leve e volumosa pode ficar bem abaixo de 0,8 t/m³;
  sucata pesada e compacta, acima.
- A estimativa depende de quem olha para a baia e julga o enchimento. Dois
  operadores podem discordar em 10% sem nenhum dos dois estar errado.
- Serve para acompanhar tendência e ordem de grandeza. Para fechar estoque,
  vale a medição oficial.

## Para onde quero levar

- Estimativa por foto: fotografar a baia de um ponto fixo e estimar o
  enchimento com OpenCV, em vez de julgar só no olho.
- Calibrar os fatores de formato com medição real, em vez de manter os
  valores de partida. Hoje a densidade calibrada absorve parte desse erro.
- Perfil do monte: em vez de uma altura única e um fator, medir a altura
  em alguns pontos da baia (ou estimar por foto, de um ponto fixo, com
  OpenCV) para o volume acompanhar o formato real do monte.
- Comparação com a medição anual contratada, para medir o erro da
  estimativa do dia a dia.

## Tecnologias

Python, Streamlit e SQLite. A lógica de cálculo fica separada da tela, em
`app/logica.py`, com testes em `tests/`.
