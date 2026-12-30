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

A baia é um retângulo de 10 x 25 x 8 metros (as medidas são editáveis):
o volume da caixa é largura x comprimento x altura do material. Você
informa quanto ela está cheia, de dois jeitos:

- percentual de enchimento, comparando o monte com a parede — a altura do
  material é o percentual vezes os 8 metros da parede;
- ou a altura do monte direto, em metros.

Só que o monte dentro da baia raramente é um bloco: ele forma cume ou cone
e deixa canto vazio. Por isso o volume da caixa recebe um fator de correção
conforme o formato do monte:

- topo plano (nivelado): fator 1,00 — ocupa a caixa toda;
- cume (crista no meio): fator 0,85;
- cone (pico no meio): fator 0,70.

Esses fatores são estimativas de partida, não medição. A ideia é calibrar
com o tempo, comparando a estimativa com pesagem real e com a medição anual
contratada.

Exemplo: baia 60% cheia são 4,8 metros de altura e a caixa tem
10 x 25 x 4,8 = 1.200 m³. Com o monte em cume, o volume corrigido é
1.200 x 0,85 = 1.020 m³. Com densidade de 0,8 t/m³, o peso central é 816 t
e a faixa, com margem de ±20%, vai de 652,8 a 979,2 t.

Com o volume estimado, o app converte para peso usando a densidade aparente
do material, em toneladas por metro cúbico. O padrão é 0,8, um meio-termo
para sucata solta, e dá para ajustar. O resultado sai como faixa, com margem
configurável (padrão de ±20%), porque um número único passaria uma precisão
que a estimativa não tem.

Cada medição pode ser salva num banco SQLite local, com data, baia,
enchimento, formato do monte, densidade usada e peso estimado. A aba de histórico mostra a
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

Nos exemplos simulados que vêm no app, a estimativa com densidade 0,80
fica sistematicamente abaixo da balança; a calibração aponta densidade
perto de 0,87 e o erro médio cai de cerca de 7,6% para menos de 1%.
São números fictícios, só para mostrar o mecanismo funcionando.

## Como rodar

```bash
pip install -r requirements.txt
streamlit run app.py
```

Testes da lógica de cálculo:

```bash
python -m unittest discover -s tests
```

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

- Densidade por tipo de sucata, cadastrada e ajustável por material, em vez
  de um valor único para tudo — com a calibração separada por material.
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
