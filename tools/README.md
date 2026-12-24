# tools · Brasil no Topo do Mundo

Scripts e dados que geram o site **Brasil no Topo do Mundo** (pasta acima desta). O HTML é gerado: não edite `index.html`, `m/*.html`, `sobre.html` nem `fontes.html` à mão.

Requisitos: Python 3.10+ (sem bibliotecas extras; só `icons.py` precisa de `pymupdf`).

## Gerar o site

```powershell
python tools\build.py            # valida os dados e gera o site
python tools\build.py --check    # só valida os dados
python tools\icons.py            # regera favicons e og-image (só quando o logo mudar)
```

Prévia local: configuração `brasilnotopodomundo` (porta 8880) em `Documents\biblioverse\.claude\launch.json`.

## Onde editar

| O que mudar | Onde |
|---|---|
| Títulos, modalidades, fontes, casos fora | `tools/data/*.json` (formato e critérios em `CRITERIOS.md`) |
| Ordem e textos das seções, grupos de modalidades, emojis | `SECOES`, `FAMILIAS`, `FAM_REGRAS`, `EMOJI_REGRAS` em `build.py` |
| Data da última atualização e cache | `ATUALIZADO` e `VERSAO` em `build.py` |
| Textos de Sobre, Fontes, rodapé | funções `pagina_sobre`, `pagina_fontes`, `rodape` em `build.py` |
| Visual e interação | `tools/static/styles.css`, `app.js`, `theme.js` (copiados para `assets/`) |
| Cloudflare Web Analytics | `CF_TOKEN` em `build.py` (vazio = sem beacon; a página Sobre muda o texto de privacidade sozinha) |

Cada arquivo de `tools/data/` cobre uma área: `animacao_ilustracao.json`, `cinema_tv.json`, `coletivos.json`, `concursos_beleza.json`, `conhecimento.json`, `esports.json`, `fisiculturismo_geo.json`, `futebol.json`, `jogos.json`, `lutas_motor.json`, `musica.json`, `novos_esportes.json`, `olimpiadas.json`, `olimpicos1.json`, `olimpicos2.json`, `outras_areas.json`, `outros_esportes.json`, `para_atletismo.json`, `para_outros.json`, `paralimpiadas.json`, `premios.json`, `robotica.json`. Arquivos que começam com `_` são ignorados.

## Regras editoriais

- Só o campeonato de maior nível de cada modalidade, mais o ouro nos Jogos Olímpicos e Paralímpicos, que também conta (ver `CRITERIOS.md`).
- Nenhum esporte com animais.
- Todo título com fonte; o que não foi confirmado fica marcado como `a conferir`.
- Nunca citar assuperlistas. Fontes mostram só o título da página, sem autor.
- Sem nome de pessoa no rodapé nem menção a IA: o crédito é da BiblioVerse.

## Publicar

No ar em https://brasilnotopodomundo.biblioverse.org desde 18/12/2026. A pasta do projeto é o clone de `jvlioczar/brasilnotopo` (GitHub Pages, branch `main`, raiz): gere o site, faça o commit e o push para `main`, e o Pages publica. O `CNAME` é gerado pelo build. Antes do push, rode `git pull`, porque o GitHub pode ter criado um commit no `CNAME`. Falta o Cloudflare Web Analytics (`CF_TOKEN` está vazio).
