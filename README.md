# Inventário de Baia

[Ver o app](https://inventario-baia-ljjkck46qkkvpqb5hgkftc.streamlit.app/)

Trabalho com classificação de materiais em siderurgia. Um problema que
vejo todo dia: quanto de sucata tem dentro de cada baia?

No dia a dia, o inventário é feito no olho. A medição precisa só vem
uma vez por ano, com empresa contratada. Entre uma medição e outra, quem
acompanha o material fica na estimativa de cabeça. E o monte não ajuda:
a sucata tem muito vazio entre as peças, a densidade muda conforme o
material e o jeito que foi despejado, e o monte raramente fica nivelado.

Fiz esse app para o dia a dia ficar um pouco menos no chute. Não
substitui a medição oficial. A ideia é uma estimativa rápida, registrada
e com margem honesta, para acompanhar o estoque entre uma medição e
outra.

## Como funciona

A tela é um passo a passo simples, pensado para usar no celular, no
pátio, por qualquer idade: qual é o material, quanto do chão está
ocupado e qual a altura do monte, qual é o formato do monte (com
desenho de cada um) e o resultado em letra grande, como faixa: "entre X
e Y toneladas". Medidas da baia, densidade e margem ficam recolhidos
nos Ajustes, para quem quiser mexer.

Ocupação e altura são duas perguntas separadas, porque na operação elas
não andam juntas: a baia pode ter material em só 25% do chão, mas com um
monte de 5 metros de altura. A conta é área do chão vezes ocupação
vezes altura vezes o fator do formato do monte. No exemplo: 10 x 25 x
25% x 5 m x 0,85 (cume) = 265,6 m³. Baia cheia, 100% do chão, 8 m e topo
plano, dá 2.000 m³.

O fator do formato existe porque o monte raramente é um bloco: ele forma
cume ou cone e deixa canto vazio.

- topo plano: 1,00
- cume: 0,85
- cone: 0,70

São valores de partida, não medição. A ideia é calibrar com o tempo,
comparando com a pesagem real.

Depois o volume vira peso pela densidade do material. Como sai material
diferente da mesma baia, cada tipo tem sua densidade num catálogo
editável: shredder, sucata pesada, sucata mista, chapa, cavaco. Os
valores iniciais são genéricos, para calibrar. O resultado sai como
faixa, com margem de ±20% por padrão, porque um número único passaria
uma precisão que a estimativa não tem.

Cada medição pode ser salva, com data, baia, material, ocupação, altura
e peso estimado. A aba de histórico mostra a evolução e a tabela. As
medições de exemplo que vêm no app são simuladas e estão marcadas assim.

## Conferir com a balança

Estimativa boa é estimativa conferida. Quando o material sai pesado no
caminhão, dá para comparar o peso real com o que o app tinha estimado.

Na aba Calibração, você registra a pesagem real junto da estimativa. O
app mostra o erro, guarda o histórico e aponta duas coisas: se a
estimativa erra sempre para o mesmo lado, o problema provavelmente é a
densidade; e qual densidade melhor explica as pesagens reais, com o
erro antes e depois do ajuste. Dá para aplicar com um clique.

A calibração é separada por material, porque shredder e cavaco não
podem dividir a mesma média. Com poucas pesagens, o app avisa que a
sugestão ainda é fraca. E sendo honesto: a densidade calibrada absorve
parte do erro do formato do monte também. Ela calibra o conjunto, não a
densidade pura.

Nos exemplos simulados, o shredder calibrado fica perto de 0,98 t/m³ e o
erro médio cai para menos de 1%. São números fictícios, só para mostrar
o mecanismo funcionando.

## Como rodar

```bash
pip install -r requirements.txt
streamlit run app.py
```

Testes:

```bash
python -m unittest discover -s tests
```

Com Docker:

```bash
docker build -t inventario-baia .
docker run --rm -p 8501:8501 inventario-baia
```

Depois é abrir http://localhost:8501.

## Limitações, sem maquiagem

- Os fatores de formato são estimativas de partida. Monte de verdade é
  irregular, e nenhum fator único acerta sempre.
- A densidade é um chute educado enquanto não for calibrada com pesagem
  real.
- Depende de quem olha para a baia e julga o enchimento. Dois operadores
  podem discordar em 10% sem nenhum dos dois estar errado.
- Serve para acompanhar tendência e ordem de grandeza. Para fechar
  estoque, vale a medição oficial.

## Para onde quero levar

- Estimar o enchimento por foto, com OpenCV, de um ponto fixo no pátio.
- Calibrar os fatores de formato com medição real.
- Comparar com a medição anual e medir o erro da estimativa do dia a
  dia.

## Tecnologias

Python, Streamlit e SQLite. A lógica de cálculo fica separada da tela,
em `app/logica.py`, com testes em `tests/`.
