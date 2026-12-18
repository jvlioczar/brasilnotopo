# Brasil no Topo do Mundo · critérios de pesquisa

O site lista todo título mundial que o Brasil já conquistou **no campeonato de maior nível de cada modalidade**. Este arquivo vale para quem pesquisa e confere os dados em `tools/data/*.json`.

## O que conta

- **Uma competição por modalidade:** a de maior nível no mundo. Exemplos: Copa do Mundo FIFA (futebol), Campeonato Mundial da FIVB (vôlei), Campeonato Mundial de cada federação (judô, natação, atletismo, ginástica), WSL Championship Tour (surfe), UFC (MMA), as quatro entidades principais no boxe profissional (WBA, WBC, IBF, WBO), Fórmula 1 (automobilismo).
- **Torneios sem federação:** torneio de empresa ou liga só conta quando é o de maior nível da modalidade (esports, Magic, Kings League; no breaking, o Red Bull BC One até 2018, antes do Mundial da WDSF). Quando há mundial de federação acima dele, fica em `fora`.
- Quando a competição de maior nível mudou com o tempo, valem as duas, cada uma no seu período (ex.: FIFUSA no futsal antes de a FIFA assumir em 1989; o Mundial da BSWW no futebol de areia antes da Copa da FIFA em 2005). Explicar isso no campo `porque`.
- **Quem representa o Brasil:** seleção brasileira, ou atleta competindo pelo Brasil na época do título. Brasileiro competindo por outro país não conta (pode ir em `fora`).
- **Clubes brasileiros** entram como tipo `clube`, só no mundial de clubes de maior nível da modalidade (ex.: Copa do Mundo de Clubes da FIFA e a Copa Intercontinental que a FIFA reconhece como mundial desde 2017).
- **Esports:** time com elenco brasileiro (ou majoritariamente brasileiro) conta mesmo que a organização seja estrangeira; time de organização brasileira conta quando tem brasileiros entre os titulares (LOUD 2026, dois de cinco). Organização brasileira sem nenhum brasileiro no time não conta. Dizer a composição em `nota`.
- **Gênero:** `M`/`F` seguem a categoria; `X` é misto (homens e mulheres vencendo juntos). Em categoria aberta, o gênero indica quem venceu e o título leva `"aberta": true`.
- **Paralímpico** conta, como modalidade separada (`paralimpico: true`).
- Masculino, feminino e misto contam.

- **Jogos Olímpicos e Paralímpicos (desde 2026-12-18):** o ouro conta como título mundial, ao lado do mundial de cada esporte. Ficam em `data/olimpiadas.json` e `data/paralimpiadas.json`, com `secao: "olimpiadas"`, `familia: "olimpicos"` ou `"paralimpicos"` e uma modalidade por esporte (`jo-…`, `jp-…`).

## O que não conta

- **Jogos Olímpicos da Juventude** e esportes de demonstração.
- Categorias de base (sub-xx, juvenil, júnior), masters/veteranos, militares, universitários, escolares, continentais e torneios convidados.
- Competições abaixo do mundial principal: Copa do Mundo de Vôlei da FIVB, Liga Mundial/Liga das Nações, Grand Prix, Mundial de piscina curta, Mundial indoor de atletismo, ISA no surfe (o topo é a WSL), cinturões interinos/"super"/"prata" no boxe etc. Os casos notáveis vão para a lista `fora`, com o motivo, para a página de critérios.
- **Nenhum esporte com animais** (hipismo, rodeio, vaquejada, polo, turfe, pesca esportiva etc.): não pesquisar nem listar.

## Checagem

- Todo título precisa de pelo menos uma fonte confiável que você **abriu**: página oficial da federação, Wikipédia (EN ou PT) com resultados, olympics.com, ge.globo.com, sites de dados esportivos. Prefira uma fonte que cubra a lista toda (no nível da modalidade) e só acrescente fonte por título quando ela não estiver na lista geral.
- Nunca citar assuperlistas nem listas de sites agregadores. Nunca inventar URL.
- `checagem`: `"conferido"` quando a fonte aberta confirma; `"a conferir"` quando a confirmação é parcial (explicar em `nota`). O que não tiver fonte fica fora do arquivo e vai para o relatório final.
- Cuidados: título interino × unificado, competição que mudou de nome, edição não oficial, atleta que trocou de país, títulos divididos, provas por equipe com atletas de vários países.
- Fontes mostram só o título da página, nunca nome de autor.

## Formato

JSON em UTF-8, sem comentários:

```json
{
  "modalidades": [
    {
      "id": "judo",
      "secao": "modalidades",
      "esporte": "Judô",
      "competicao": "Campeonato Mundial de Judô (IJF)",
      "tipo": "atleta",
      "paralimpico": false,
      "status": "completo",
      "porque": "Uma ou duas frases: por que esta é a competição de maior nível da modalidade, desde quando existe e quem organiza.",
      "nota": "",
      "fontes": [{"titulo": "Título da página", "url": "https://..."}],
      "titulos": [
        {"ano": 2013, "genero": "F", "prova": "Até 57 kg", "campeao": "Rafaela Silva", "local": "Rio de Janeiro, Brasil",
         "detalhe": "", "checagem": "conferido", "fontes": [], "nota": ""}
      ]
    }
  ],
  "fora": [{"nome": "Copa do Mundo de Vôlei (FIVB)", "motivo": "Abaixo do Campeonato Mundial; o Brasil venceu em 2003, 2007 e 2019."}]
}
```

- `secao`: `copa` (Copa do Mundo FIFA masculina), `futsal`, `copas` (outras competições oficialmente chamadas Copa do Mundo: futebol de areia, basquete, Mundial de Clubes da FIFA, futebol de cegos…), `modalidades` (todo o resto) ou `esports`.
- `tipo`: `selecao`, `atleta` (inclui duplas e equipes de atletas numa prova individual), `clube` ou `time` (esports).
- `status`: `completo` ou `parcial` (lista sabidamente incompleta; dizer em `nota` o que falta).
- `genero`: `M`, `F` ou `X` (misto). Em categoria aberta, quem venceu, com `"aberta": true` no título; `A` quando a categoria é aberta e não foi possível confirmar quem formava o time campeão, e nos prêmios dados a uma obra ou empresa (filme, campanha, agência); fica fora dos filtros de gênero.
- `categoria` (opcional, na modalidade): `jogos` para jogos de cartas, tabuleiro e outras disputas que não são esporte físico nem esport.
- `prova`: categoria, peso, distância ou classe; vazio em esporte coletivo de prova única.
- `campeao`: como o nome é conhecido no Brasil (ex.: "Rebeca Andrade", "Ricardo e Emanuel", "Popó (Acelino Freitas)"); para seleção, "Seleção Brasileira".
- `ano`: ano do título; em campeonato de temporada (F1, WSL), o ano da temporada; em temporada que vira o ano, o ano em que terminou, com "temporada 2016–17" em `detalhe`.
- `detalhe`: curto, em português (placar da final, adversário, tempo, técnico e capitão no caso de seleções).
- Todo texto em português do Brasil. Ordenar `titulos` por `ano` e depois `prova`.
