#!/usr/bin/env python3
"""Gera o site Brasil no Topo do Mundo a partir de tools/data/*.json.

Uso:  python tools/build.py            (gera o site na pasta acima de tools/)
      python tools/build.py --check    (só valida os dados)

Os dados ficam em tools/data/*.json (formato em tools/CRITERIOS.md). Arquivos que
começam com "_" são ignorados. CSS e JS ficam em tools/static/ e são copiados
para assets/. Não edite o HTML gerado: edite este arquivo, os dados ou static/.
"""
import datetime
import html
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
DATA = TOOLS / 'data'
STATIC = TOOLS / 'static'

NOME = 'Brasil no Topo do Mundo'
SITE = 'https://brasilnotopodomundo.biblioverse.org'
ATUALIZADO = datetime.date(2026, 12, 24)
VERSAO = '2026-12-24-r25'          # muda o ?v= dos arquivos (cache)
CF_TOKEN = ''                     # Cloudflare Web Analytics; vazio = sem beacon
LINKEDIN = 'https://www.linkedin.com/company/biblioverse.org'
BAR_KEY = 'brasilnotopodomundo'   # chave na superbar (catalog.json do hub)

# links para os outros sites de esportes: gerados por biblioverse/_esportes/aplicar.py
COMUM = json.loads((TOOLS / 'comum.json').read_text(encoding='utf-8'))['pt']

MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho',
         'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

SECOES = [
    ('copas', 'Copas do Mundo',
     'A Copa do Mundo da FIFA, o futsal e as outras copas que o Brasil levantou: futebol de areia, basquete, '
     'futebol de cegos e os mundiais de clubes.'),
    ('olimpiadas', 'Jogos Olímpicos e Paralímpicos',
     'O ouro olímpico e o paralímpico também valem como título mundial: todos os campeões brasileiros dos Jogos, '
     'de verão e de inverno.'),
    ('modalidades', 'Outras modalidades',
     'Os campeonatos mundiais de maior nível em cada esporte, das quadras às ondas, do tatame às pistas.'),
    ('esports', 'Esports',
     'Os títulos mundiais de times e jogadores brasileiros nos campeonatos de maior nível de cada jogo.'),
    ('premios', 'Prêmios e concursos',
     'Fora do esporte, os prêmios e concursos de maior nível do mundo que brasileiros venceram: cinema e TV, animação, ilustração e quadrinhos, '
     'música, publicidade, concursos de beleza, arquitetura, ciência e outras áreas.'),
]
SECAO_NOME = {k: n for k, n, _ in SECOES}
SECOES_COM_GRUPOS = ('olimpiadas', 'modalidades', 'premios')   # seções divididas em famílias, com atalhos no topo
# Nos dados, "copa" e "futsal" continuam separados; no site, entram no começo de "Copas do Mundo".
SECAO_EXIBIDA = {'copa': 'copas', 'futsal': 'copas'}

# Cartões "Campeão mundial em", antes dos filtros: cada competição entra em uma categoria.
CATEGORIAS = [
    ('individual', 'Esportes individuais', 'Surfe, judô, Fórmula 1, ginástica, MMA…', '🏄'),
    ('coletivo', 'Esportes coletivos', 'Futebol, futsal, vôlei, basquete, handebol…', '⚽'),
    ('eletronico', 'Esportes eletrônicos', 'Counter-Strike, Free Fire, Valorant, Magic…', '🎮'),
    ('jogos', 'Jogos e outras disputas', 'Olimpíadas de conhecimento, robótica, bridge…', '🃏'),
    ('premios', 'Prêmios e concursos', 'Oscar, Grammy, Cannes, Emmy, Pritzker, Miss Universo…', '🏆'),
]
CAT_CURTO = {'individual': 'Individuais', 'coletivo': 'Coletivos', 'eletronico': 'Eletrônicos', 'jogos': 'Jogos',
             'premios': 'Prêmios'}
CATEGORIA_VALIDA = {k for k, *_ in CATEGORIAS}
JOGOS = {'bridge'}   # nem esporte físico nem esport: jogos de cartas e de tabuleiro
COLETIVOS_EXTRA = {'volei-de-praia'}   # esporte coletivo, mas os dados guardam as duplas como atletas
GEN_NOME = {'M': 'Masculino', 'F': 'Feminino', 'X': 'Misto'}

# Famílias dentro de "Outras modalidades" (ordem de exibição)
FAMILIAS = [
    ('olimpicos', 'Jogos Olímpicos'),
    ('paralimpicos', 'Jogos Paralímpicos'),
    ('coletivos', 'Esportes coletivos'),
    ('agua', 'Na água'),
    ('pista', 'Atletismo e ginástica'),
    ('lutas', 'Lutas'),
    ('rodas', 'Sobre rodas e motores'),
    ('para', 'Paradesporto'),
    ('conhecimento', 'Conhecimento e robótica'),
    ('outras', 'Outras competições'),
    ('cinema', 'Cinema e TV'),
    ('animacao', 'Animação, ilustração e quadrinhos'),
    ('musica', 'Música'),
    ('publicidade', 'Publicidade'),
    ('beleza', 'Concursos de beleza'),
    ('areas', 'Arquitetura, ciência e outras áreas'),
]
FAM_REGRAS = [  # (família, palavras no esporte/id)
    ('coletivos', ['vôlei', 'volei', 'basquete', 'handebol', 'futevôlei', 'futevolei', 'polo aquático',
                   'rúgbi', 'hóquei', 'beisebol', 'softbol', 'goalball']),
    ('agua', ['natação', 'natacao', 'águas abertas', 'surfe', 'surf', 'bodyboard', 'vela', 'iatismo',
              'canoagem', 'remo', 'windsurf', 'kitesurf', 'saltos ornamentais', 'nado artístico']),
    ('pista', ['atletismo', 'ginástica', 'ginastica', 'pentatlo', 'triatlo', 'marcha', 'maratona']),
    ('lutas', ['judô', 'judo', 'boxe', 'mma', 'artes marciais mistas', 'taekwondo', 'caratê', 'karatê',
               'karate', 'jiu-jitsu', 'jiu jitsu', 'grappling', 'kickboxing', 'muay thai', 'esgrima',
               'luta', 'wrestling', 'sambo']),
    ('rodas', ['automobilismo', 'fórmula', 'formula', 'ciclismo', 'bmx', 'mountain bike', 'skate',
               'motociclismo', 'motovelocidade', 'kart', 'patinação', 'motonáutica', 'rali cross', 'rally-raid']),
]

EMOJI_REGRAS = [  # (emoji, palavras); a primeira que casar vence
    ('🏖️', ['futebol de areia', 'beach soccer']),
    ('🦯', ['futebol de cegos', 'cegos']),
    ('⚽', ['futebol', 'futsal', 'futevôlei', 'futevolei', 'society']),
    ('🏐', ['vôlei', 'volei']),
    ('🏀', ['basquete']),
    ('🤾', ['handebol']),
    ('🔔', ['goalball']),
    ('🏊', ['natação', 'natacao', 'águas abertas']),
    ('🏄', ['surfe', 'surf', 'bodyboard']),
    ('⛵', ['vela', 'iatismo']),
    ('🪁', ['kitesurf']),
    ('🏄', ['windsurf']),
    ('🛶', ['canoagem', 'paracanoagem']),
    ('🚣', ['remo']),
    ('🤸', ['ginástica', 'ginastica']),
    ('🏃', ['atletismo', 'marcha', 'maratona', 'triatlo']),
    ('🥋', ['judô', 'judo', 'jiu-jitsu', 'jiu jitsu', 'grappling', 'caratê', 'karatê', 'karate', 'taekwondo']),
    ('🥊', ['boxe', 'kickboxing', 'muay thai']),
    ('🤼', ['mma', 'artes marciais mistas', 'luta', 'wrestling', 'sambo']),
    ('🤺', ['esgrima']),
    ('🏎️', ['automobilismo', 'fórmula', 'formula', 'kart']),
    ('🏍️', ['motociclismo', 'motovelocidade', 'motocross']),
    ('🚵', ['mountain bike']),
    ('🚴', ['ciclismo', 'bmx', 'paraciclismo']),
    ('🛹', ['skate']),
    ('⛸️', ['patinação']),
    ('🏓', ['tênis de mesa', 'tenis de mesa']),
    ('🎾', ['tênis', 'beach tennis', 'padel']),
    ('🎯', ['tiro', 'arco']),
    ('🏋️', ['levantamento', 'halterofilismo', 'powerlifting']),
    ('💪', ['fisiculturismo']),
    ('♟️', ['xadrez', 'damas']),
    ('🃏', ['bridge', 'magic']),
    ('🏐', ['punhobol']),
    ('⚽', ['teqball']),
    ('🎯', ['bocha']),
    ('🚙', ['rali cross', 'rally-raid', 'rali-raid']),
    ('🎧', ['dj', 'discotecagem']),
    ('🧗', ['escalada']),
    ('🎮', ['counter', 'valorant', 'free fire', 'crossfire', 'rainbow', 'fifa', 'ea sports fc', 'league',
           'brawl', 'pokémon', 'pokemon', 'point blank', 'clash', 'king of fighters', 'esports', 'jogo']),
]

# Ordem fixa dentro das seções de copas (as demais vão por número de títulos)
ORDEM = ['futebol', 'futsal', 'futsal-feminino', 'futsal-fifusa', 'futsal-clubes',
         'futebol-de-areia', 'futebol-de-areia-bsww', 'basquete', 'mundial-de-clubes', 'copa-intercontinental',
         'futebol-de-cegos', 'futebol-de-amputados',
         'counter-strike', 'valorant', 'valorant-game-changers',
         'free-fire', 'crossfire', 'kof-xv']

SECAO_VALIDA = {k for k, _, _ in SECOES} | set(SECAO_EXIBIDA)
TIPO_VALIDO = {'selecao', 'atleta', 'clube', 'time'}
GENERO_VALIDO = {'M', 'F', 'X', 'A'}   # A: sem gênero definido (categoria aberta sem confirmação do time; nos prêmios, obra ou empresa)
CHECAGEM_VALIDA = {'conferido', 'a conferir'}
FONTES_PROIBIDAS = ['assuperlistas']

esc = html.escape


def norm(s):
    s = unicodedata.normalize('NFD', str(s).lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')


def data_extenso(d):
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def plural(n, um, varios):
    return f'{n} {um if n == 1 else varios}'


# ---------------------------------------------------------------- dados

def carregar(pasta=DATA):
    mods, fora, erros = [], [], []
    for arq in sorted(pasta.glob('*.json')):
        if arq.name.startswith('_'):
            continue
        try:
            d = json.loads(arq.read_text(encoding='utf-8'))
        except json.JSONDecodeError as e:
            erros.append(f'{arq.name}: JSON inválido ({e})')
            continue
        for m in d.get('modalidades', []):
            m['_arquivo'] = arq.name
            mods.append(m)
        for f in d.get('fora', []):
            f['_arquivo'] = arq.name
            fora.append(f)
    return mods, fora, erros


def validar(mods):
    erros, avisos = [], []
    ids = Counter(m.get('id') for m in mods)
    for i, n in ids.items():
        if n > 1:
            erros.append(f'id repetido: {i}')
    for m in mods:
        onde = f"{m.get('_arquivo')}:{m.get('id')}"
        for campo in ('id', 'secao', 'esporte', 'competicao', 'tipo', 'porque', 'titulos'):
            if not m.get(campo):
                erros.append(f'{onde}: falta "{campo}"')
        if m.get('secao') not in SECAO_VALIDA:
            erros.append(f"{onde}: secao inválida {m.get('secao')!r}")
        if 'familia' in m and m['familia'] not in {k for k, _ in FAMILIAS}:
            erros.append(f"{onde}: familia inválida {m['familia']!r}")
        if 'categoria' in m and m['categoria'] not in CATEGORIA_VALIDA:
            erros.append(f"{onde}: categoria inválida {m['categoria']!r}")
        if m.get('tipo') not in TIPO_VALIDO:
            erros.append(f"{onde}: tipo inválido {m.get('tipo')!r}")
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', str(m.get('id', ''))):
            erros.append(f'{onde}: id fora do padrão kebab-case')
        fontes = list(m.get('fontes', []))
        for t in m.get('titulos', []):
            fontes += t.get('fontes', [])
            if not isinstance(t.get('ano'), int):
                erros.append(f"{onde}: título sem ano numérico ({t.get('campeao')})")
            if 'aberta' in t and (not isinstance(t['aberta'], bool) or t.get('genero') == 'X'):
                erros.append(f"{onde} {t.get('ano')}: 'aberta' precisa ser true/false e só vale para M ou F")
            if t.get('genero') not in GENERO_VALIDO:
                erros.append(f"{onde} {t.get('ano')}: genero inválido {t.get('genero')!r}")
            if not t.get('campeao'):
                erros.append(f"{onde} {t.get('ano')}: falta campeao")
            if t.get('checagem') not in CHECAGEM_VALIDA:
                erros.append(f"{onde} {t.get('ano')}: checagem inválida {t.get('checagem')!r}")
        if not fontes:
            erros.append(f'{onde}: sem nenhuma fonte')
        for f in fontes:
            url = f.get('url', '')
            if not url.startswith('https://') and not url.startswith('http://'):
                erros.append(f'{onde}: fonte sem URL válida ({f})')
            if any(p in url.lower() for p in FONTES_PROIBIDAS):
                erros.append(f'{onde}: fonte proibida ({url})')
            if not f.get('titulo'):
                avisos.append(f'{onde}: fonte sem título ({url})')
        sem_fonte = [t for t in m.get('titulos', []) if not t.get('fontes')]
        if sem_fonte and not m.get('fontes'):
            erros.append(f'{onde}: {len(sem_fonte)} títulos sem fonte')
    return erros, avisos


def preparar(mods):
    for m in mods:
        texto = norm(m['esporte'] + ' ' + m['id'] + ' ' + m['competicao'])
        m['secao'] = SECAO_EXIBIDA.get(m['secao'], m['secao'])
        m['paralimpico'] = bool(m.get('paralimpico'))
        m['adaptado'] = bool(m.get('adaptado'))
        m['para'] = m['paralimpico'] or m['adaptado']
        if m.get('categoria') in CATEGORIA_VALIDA:
            pass
        elif m['id'] in JOGOS:
            m['categoria'] = 'jogos'
        elif m['secao'] == 'premios':
            m['categoria'] = 'premios'
        elif m['secao'] == 'esports':
            m['categoria'] = 'eletronico'
        elif m['tipo'] in ('selecao', 'clube', 'time') or m['id'] in COLETIVOS_EXTRA:
            m['categoria'] = 'coletivo'
        else:
            m['categoria'] = 'individual'
        if m['secao'] == 'esports' and not m.get('emoji'):
            m['emoji'] = '🎮'
        m['emoji'] = m.get('emoji') or next(
            (e for e, ps in EMOJI_REGRAS if any(norm(p) in texto for p in ps)), '🏅')
        if m['para']:
            fam = 'para'
        else:
            fam = next((f for f, ps in FAM_REGRAS if any(norm(p) in texto for p in ps)), 'outras')
        m['familia'] = m.get('familia') or fam
        m['titulos'].sort(key=lambda t: (t['ano'], norm(t.get('prova', '')), norm(t['campeao'])))
        m['n'] = len(m['titulos'])
        m['status'] = m.get('status') or 'completo'
    ordem_sec = {k: i for i, (k, _, _) in enumerate(SECOES)}
    ordem_fam = {k: i for i, (k, _) in enumerate(FAMILIAS)}
    mods.sort(key=lambda m: (ordem_sec[m['secao']], ordem_fam.get(m['familia'], 99) if m['secao'] in SECOES_COM_GRUPOS else 0,
                             ORDEM.index(m['id']) if m['id'] in ORDEM else 999,
                             -m['n'], norm(m['esporte']), norm(m['competicao'])))
    return mods


# ---------------------------------------------------------------- pedaços de HTML

def estrela(cx, cy, R, r):
    import math
    pts = []
    for k in range(10):
        ang = math.radians(-90 + k * 36)
        rad = R if k % 2 == 0 else r
        pts.append(f'{cx + rad * math.cos(ang):.2f},{cy + rad * math.sin(ang):.2f}')
    return 'M' + ' L'.join(pts) + ' Z'


def logo_svg(tam=None, fundo=None, pad=0):
    """Globo verde com uma estrela amarela no topo (viewBox 48x48)."""
    w = 48 * (1 + 2 * pad)
    x0 = -48 * pad
    rect = f'<rect x="{x0:.2f}" y="{x0:.2f}" width="{w:.2f}" height="{w:.2f}" fill="{fundo}"/>' if fundo else ''
    dim = f' width="{tam}" height="{tam}"' if tam else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg"{dim} viewBox="{x0:.2f} {x0:.2f} {w:.2f} {w:.2f}">{rect}'
            '<circle cx="24" cy="29" r="16.5" fill="#009C3B"/>'
            '<g fill="none" stroke="#7BE0A3" stroke-width="1.6">'
            '<ellipse cx="24" cy="29" rx="7" ry="16"/><path d="M8 24h32M8 34h32"/></g>'
            '<circle cx="24" cy="29" r="16.5" fill="none" stroke="#10213F" stroke-width="2.6"/>'
            f'<path d="{estrela(24, 12.5, 10.5, 4.5)}" fill="#FFD21F" stroke="#10213F" stroke-width="2.4" stroke-linejoin="round"/>'
            '</svg>')


ICO = {
    'moon': '<svg class="ico moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>',
    'sun': '<svg class="ico sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    'menu': '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    'search': '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    'right': '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>',
    'left': '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg>',
    'ext': '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>',
}


def head(titulo, desc, caminho, pre, extra_ld=None, noindex=False):
    url = SITE + '/' + caminho
    ld = [{
        '@type': 'WebSite', '@id': SITE + '/#website', 'url': SITE + '/', 'name': NOME, 'inLanguage': 'pt-BR',
        'publisher': {'@id': SITE + '/#org'}},
        {'@type': 'Organization', '@id': SITE + '/#org', 'name': 'BiblioVerse', 'url': 'https://biblioverse.org',
         'sameAs': [LINKEDIN]}]
    ld += extra_ld or []
    ldjson = json.dumps({'@context': 'https://schema.org', '@graph': ld}, ensure_ascii=False, separators=(',', ':'))
    robots = 'noindex' if noindex else 'index, follow, max-image-preview:large'
    return f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NOME}">
<meta property="og:locale" content="pt_BR">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{NOME}: todos os títulos mundiais do Brasil">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(titulo)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}/og-image.png">
<meta name="theme-color" content="#F2F5EF" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0A1220" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="{pre}favicon.ico" sizes="32x32">
<link rel="icon" href="{pre}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{pre}apple-touch-icon.png">
<link rel="manifest" href="{pre}site.webmanifest">
<script type="application/ld+json">{ldjson}</script>
<script>try {{ if (localStorage.getItem('bnt-theme') === 'dark') document.documentElement.dataset.theme = 'dark'; }} catch (e) {{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Gabarito:wght@600;700;800;900&family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">
<script src="https://biblioverse.org/superbar_specials.js" defer></script>
<link rel="stylesheet" href="{pre}assets/styles.css?v={VERSAO}">
<link rel="stylesheet" href="{pre}assets/comum.css?v={VERSAO}">
</head>
'''


NAV = [('Copas do Mundo', '#copas'), ('Olimpíadas', '#olimpiadas'), ('Modalidades', '#modalidades'), ('Esports', '#esports'),
       ('Prêmios', '#premios'),
       ('Sobre', 'sobre.html'), ('Fontes', 'fontes.html')]


def topo(pre, atual='', home=False):
    def links():
        out = []
        for nome, href in NAV:
            if href.startswith('#'):
                h = href if home else (pre or './') + href
            else:
                h = pre + href
            cur = ' aria-current="page"' if href == atual else ''
            out.append(f'<a href="{h}"{cur}>{nome}</a>')
        return ''.join(out)
    inicio = pre or './'
    return f'''<body>
<nav id="bvbar" class="bvbar" data-current="{BAR_KEY}" data-offset="none" data-bg="#2A56B5" data-fg="#ffffff" data-accent="#FFD21F" aria-label="BiblioVerse" style="position:relative;height:36px;z-index:9000;background:#2A56B5"><a href="https://biblioverse.org" style="color:#fff;line-height:36px;padding:0 14px;font-weight:700;text-decoration:none;font-family:sans-serif">BiblioVerse</a></nav>
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
<header class="topbar wrap">
  <a class="logo" href="{inicio}" aria-label="{NOME}: início">{logo_svg()}<span>Brasil no <b>Topo</b> do Mundo</span></a>
  <nav class="topnav" aria-label="Seções">{links()}</nav>
  <details class="mnav">
    <summary class="theme-btn" aria-label="Menu">{ICO['menu']}</summary>
    <nav class="mnav-list" aria-label="Seções">{links()}</nav>
  </details>
  <button class="theme-btn" id="theme" type="button" aria-label="Ativar modo escuro" aria-pressed="false">{ICO['moon']}{ICO['sun']}</button>
</header>
'''


def rodape(pre, scripts=''):
    cf = ''
    if CF_TOKEN:
        cf = ("<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
              f"data-cf-beacon='{{\"token\": \"{CF_TOKEN}\"}}'></script><!-- End Cloudflare Web Analytics -->\n")
    return f'''<footer class="wrap footer">
  <a class="foot-logo" href="{pre or './'}" aria-label="{NOME}: início">{logo_svg()}<span>Brasil no <b>Topo</b> do Mundo</span></a>
  <p><strong>Última atualização:</strong> <time datetime="{ATUALIZADO.isoformat()}">{data_extenso(ATUALIZADO)}</time> · <a href="{pre}sobre.html">Sobre e critérios</a> · <a href="{pre}fontes.html">Fontes</a></p>
  <p class="muted">Levantamento em revisão contínua: cada título passa por checagem nas fontes. Encontrou um erro ou um título faltando? <a href="{LINKEDIN}" target="_blank" rel="noopener">Conte para a gente</a>.</p>
  {COMUM["foot"]}
  <p class="credit">{NOME} é um projeto especial da <a href="https://biblioverse.org" target="_blank" rel="noopener">BiblioVerse</a>. © {ATUALIZADO.year} BiblioVerse.</p>
</footer>
<script src="{pre}assets/theme.js?v={VERSAO}"></script>
<script src="{pre}assets/comum.js?v={VERSAO}"></script>
{scripts}{cf}</body>
</html>
'''


def anos_chips(titulos, limite=9):
    cont = Counter(t['ano'] for t in titulos)
    anos = sorted(cont)
    def chip(a):
        x = f'<small>×{cont[a]}</small>' if cont[a] > 1 else ''
        return f'<span>{a}{x}</span>'
    if len(anos) <= limite:
        return ''.join(chip(a) for a in anos)
    return ''.join(chip(a) for a in anos[:3]) + '<span class="gap">…</span>' + ''.join(chip(a) for a in anos[-(limite - 4):])


def destaques(m, titulos):
    if m['tipo'] == 'selecao':
        g = Counter(t['genero'] for t in titulos)
        partes = []
        if g['M']:
            partes.append(f"masculino {g['M']}")
        if g['F']:
            partes.append(f"feminino {g['F']}")
        if g['X']:
            partes.append(f"misto {g['X']}")
        return 'Seleção ' + ' · '.join(partes) if len(partes) > 1 else ''
    c = Counter(t['campeao'] for t in titulos)
    top = [f'{esc(n)}{f" <small>{q}</small>" if q > 1 else ""}' for n, q in c.most_common(3)]
    return ' · '.join(top)


def tags(m):
    out = []
    if m['paralimpico']:
        out.append('<span class="tag para">Paralímpico</span>')
    elif m['adaptado']:
        out.append('<span class="tag para">Paradesporto</span>')
    if m['tipo'] == 'clube':
        out.append('<span class="tag clube">Clubes</span>')
    if m['status'] == 'parcial':
        out.append('<span class="tag parcial">Lista parcial</span>')
    return ''.join(out)


def card(m, pre=''):
    t = m['titulos']
    dest = destaques(m, t)
    if m['secao'] == 'copas':   # aqui o nome da competição é o que distingue um cartão do outro
        nomes = f'<span class="mod-kick">{esc(m["esporte"])}</span><span class="mod-esp">{esc(m["competicao"])}</span>'
    else:
        nomes = f'<span class="mod-esp">{esc(m["esporte"])}</span><span class="mod-comp">{esc(m["competicao"])}</span>'
    return (f'<a class="mod" href="{pre}m/{m["id"]}.html" data-id="{m["id"]}">'
            f'<span class="mod-head"><span class="mod-ico" aria-hidden="true">{m["emoji"]}</span>'
            f'<span class="mod-n"><b>{m["n"]}</b> {"título" if m["n"] == 1 else "títulos"}</span></span>'
            + nomes +
            f'<span class="mod-anos">{anos_chips(t)}</span>'
            + (f'<span class="mod-top">{dest}</span>' if dest else '')
            + (f'<span class="mod-tags">{tags(m)}</span>' if tags(m) else '')
            + '</a>')


def grafico_decadas(mods):
    cont = Counter()
    for m in mods:
        for t in m['titulos']:
            cont[t['ano'] // 10 * 10] += 1
    if not cont:
        return ''
    dec = list(range(min(cont), max(cont) + 10, 10))
    mx = max(cont.values())
    barras = []
    for d in dec:
        n = cont.get(d, 0)
        h = max(4, round(100 * n / mx)) if n else 0   # década sem título: sem barra, só o rótulo
        cls = ' top' if n == mx else (' vazio' if not n else '')
        barras.append(f'<li class="bar{cls}" style="--h:{h}%" title="Anos {d}: {plural(n, "título", "títulos")}"><b>{n or ""}</b><i></i><span>{str(d)[2:]}</span></li>')
    return (f'<figure class="decadas"><figcaption>Títulos por década</figcaption>'
            f'<ol aria-label="Títulos mundiais por década">{"".join(barras)}</ol></figure>')


# ---------------------------------------------------------------- páginas

def cartoes_categorias(mods):
    """Os três cartões "Campeão mundial em", que aplicam os filtros de categoria e gênero."""
    out = []
    for k, nome, exemplos, emoji in CATEGORIAS:
        titulos = [t for m in mods if m['categoria'] == k for t in m['titulos']]
        if not titulos:
            continue
        g = Counter(t['genero'] for t in titulos)
        gens = ''.join(
            f'<button type="button" data-cat="{k}" data-gen="{c}" aria-pressed="false"{" disabled" if not g[c] else ""}>'
            f'<span>{GEN_NOME[c]}</span><b>{g[c]}</b></button>' for c in ('M', 'F', 'X'))
        if g['A']:
            obs = ('dados a obras, como filmes, séries e campanhas, e a agências' if k == 'premios'
                   else 'em categoria aberta, sem confirmação de quem formava o time')
            gens += f'<p class="cat-obs">+ {g["A"]} {obs}</p>'
        out.append(f'''<div class="cat cat-{k}">
    <button type="button" class="cat-main" data-cat="{k}" data-gen="" aria-pressed="false">
      <span class="cat-ico" aria-hidden="true">{emoji}</span>
      <span class="cat-n"><b>{len(titulos)}</b> títulos</span>
      <span class="cat-nome">{esc(nome)}</span>
      <span class="cat-ex">{esc(exemplos)}</span>
    </button>
    <div class="cat-gens" role="group" aria-label="{esc(nome)} por gênero">{gens}</div>
  </div>''')
    return ('<section class="cats wrap" aria-labelledby="h-cats">\n  <h2 id="h-cats" class="cats-h">Campeão mundial em</h2>\n'
            '  <div class="cats-grid">\n  ' + '\n  '.join(out) + '\n  </div>\n</section>\n')


def pagina_inicial(mods, total, n_campeoes):
    por_sec = defaultdict(list)
    for m in mods:
        por_sec[m['secao']].append(m)
    cats_com = {m['categoria'] for m in mods}
    botoes_cat = ''.join(f'<button type="button" data-v="{k}" aria-pressed="false">{CAT_CURTO[k]}</button>'
                         for k, *_ in CATEGORIAS if k in cats_com)
    anos = [t['ano'] for m in mods for t in m['titulos']]
    primeiro = min(anos) if anos else ''
    desc = (f'Todos os títulos mundiais do Brasil: {total} conquistas em {len(mods)} competições, da Copa do Mundo '
            'aos ouros olímpicos e paralímpicos, do vôlei ao surfe e aos esports, cada uma com fonte.')
    itens = [{'@type': 'ListItem', 'position': i + 1,
              'item': {'@type': 'Thing', 'name': f"{m['esporte']}: {m['competicao']}", 'url': f"{SITE}/m/{m['id']}.html",
                       'description': plural(m['n'], 'título', 'títulos')}} for i, m in enumerate(mods)]
    ld = [{'@type': 'CollectionPage', '@id': SITE + '/#webpage', 'url': SITE + '/', 'name': NOME, 'description': desc,
           'inLanguage': 'pt-BR', 'isPartOf': {'@id': SITE + '/#website'}, 'dateModified': ATUALIZADO.isoformat()},
          {'@type': 'ItemList', '@id': SITE + '/#modalidades', 'name': 'Títulos mundiais do Brasil por modalidade',
           'numberOfItems': len(mods), 'itemListElement': itens}]
    h = head(f'{NOME}: todos os títulos mundiais do Brasil', desc, '', '', ld)
    h += topo('', home=True)
    atalhos = []
    for nome, q in [('Rebeca Andrade', 'Rebeca Andrade'), ('Gabriel Medina', 'Gabriel Medina'), ('Ayrton Senna', 'Senna'),
                    ('Vôlei', 'vôlei'), ('Judô', 'judô'), ('Futsal', 'futsal')]:
        atalhos.append(f'<button type="button" data-q="{esc(q)}">{esc(nome)}</button>')
    corpo = f'''<main id="conteudo">
<section class="hero wrap">
  <div class="hero-card">
    <div class="hero-text">
      <p class="eyebrow">{NOME}</p>
      <h1><span class="linha">Tudo que o Brasil já foi</span> <span class="hl">campeão mundial</span></h1>
      <p class="lead">Seleções, atletas, clubes e times campeões mundiais, no campeonato de maior nível de cada modalidade e olimpíadas. Da primeira estrela, em 1958, ao título mais recente, com fonte para cada conquista.</p>
      <div class="hero-busca">
        <label class="search big" for="q">{ICO['search']}<input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Busque um atleta, esporte, time ou ano…" aria-label="Buscar" aria-controls="sug"><kbd>/</kbd></label>
        <div id="sug" class="sug" role="region" aria-label="Resultados da busca" aria-live="polite" hidden></div>
      </div>
      <div class="quick" id="quick"><span>Experimente:</span>{''.join(atalhos)}</div>
    </div>
    <div class="hero-side">
      <p class="big-n"><strong>{total}</strong><span>títulos mundiais</span></p>
      <ul class="mini-stats">
        <li><b>{len(mods)}</b> competições</li>
        <li><b>{n_campeoes}</b> campeões diferentes</li>
      </ul>
      {grafico_decadas(mods)}
    </div>
  </div>
</section>
{cartoes_categorias(mods)}
<div class="toolbar wrap" role="search" aria-label="Filtros">
  <label class="search mini" for="q2">{ICO['search']}<input id="q2" type="search" autocomplete="off" spellcheck="false" placeholder="Buscar…" aria-label="Buscar"></label>
  <div class="seg" id="f-cat" role="group" aria-label="Tipo de esporte">
    <button type="button" data-v="" aria-pressed="true">Todos</button>{botoes_cat}
  </div>
  <div class="seg" id="f-gen" role="group" aria-label="Gênero">
    <button type="button" data-v="" aria-pressed="true">Todos</button><button type="button" data-v="M" aria-pressed="false">Masculino</button><button type="button" data-v="F" aria-pressed="false">Feminino</button><button type="button" data-v="X" aria-pressed="false">Misto</button>
  </div>
</div>
<section class="wrap filtros" aria-label="Resultado da busca">
  <div class="count-row"><p id="count" aria-live="polite"></p><button class="link-btn" id="reset" type="button" hidden>Limpar filtros</button></div>
  <div id="busca" class="busca" hidden></div>
</section>
'''
    for k, nome, intro in SECOES:
        lista = por_sec.get(k, [])
        if not lista:
            continue
        n_sec = sum(m['n'] for m in lista)
        corpo += f'<section class="secao wrap" id="{k}" aria-labelledby="h-{k}">\n'
        corpo += (f'<div class="sec-head"><h2 id="h-{k}">{esc(nome)}</h2>'
                  f'<p class="sec-n">{plural(n_sec, "título", "títulos")}</p></div>\n'
                  f'<p class="sec-intro">{esc(intro)}</p>\n')
        if k in SECOES_COM_GRUPOS:
            por_fam = defaultdict(list)
            for m in lista:
                por_fam[m['familia']].append(m)
            chips = ''.join(f'<a href="#fam-{f}" data-fam="{f}">{esc(n)} <small>{sum(x["n"] for x in por_fam[f])}</small></a>'
                            for f, n in FAMILIAS if por_fam.get(f))
            corpo += f'<nav class="fam-nav" aria-label="Grupos de modalidades">{chips}</nav>\n'
            for f, n in FAMILIAS:
                if not por_fam.get(f):
                    continue
                corpo += (f'<div class="fam" id="fam-{f}"><h3 class="fam-h">{esc(n)}</h3>'
                          f'<div class="grid">{"".join(card(m) for m in por_fam[f])}</div></div>\n')
        else:
            corpo += f'<div class="grid">{"".join(card(m) for m in lista)}</div>\n'
        corpo += '</section>\n'
    corpo += '</main>\n'
    scripts = (f'<script src="data/titulos.js?v={VERSAO}"></script>\n'
               f'<script src="assets/app.js?v={VERSAO}"></script>\n')
    return h + corpo + rodape('', scripts)


def fontes_de(m):
    vistas, out = set(), []
    for f in m.get('fontes', []) + [f for t in m['titulos'] for f in t.get('fontes', [])]:
        if f['url'] in vistas:
            continue
        vistas.add(f['url'])
        out.append(f)
    return out


def dominio(url):
    return re.sub(r'^https?://(www\.)?', '', url).split('/')[0]


def pagina_modalidade(m, ant, prox):
    t = m['titulos']
    anos = [x['ano'] for x in t]
    if m['secao'] == 'olimpiadas':
        titulo_pag = f'{m["esporte"]} nos {m["competicao"]}: os ouros do Brasil · {NOME}'
    elif m['secao'] == 'premios':
        titulo_pag = f'{m["esporte"]}: as vitórias do Brasil · {NOME}'
    elif m.get('titulo_repete'):   # duas competições do mesmo esporte: o nome da competição diferencia
        titulo_pag = f'{m["competicao"]}: os títulos do Brasil · {NOME}'
    else:
        titulo_pag = f'{m["esporte"]}: os títulos mundiais do Brasil · {NOME}'
    if m['secao'] == 'olimpiadas':
        periodo = f'de {min(anos)} a {max(anos)}' if min(anos) != max(anos) else f'em {anos[0]}'
        desc = (f'{m["esporte"]} nos {m["competicao"]}: os {m["n"]} ouros do Brasil, {periodo}, com campeões, detalhes e fontes.'
                if m['n'] > 1 else
                f'{m["esporte"]} nos {m["competicao"]}: o ouro do Brasil em {anos[0]}, com campeões, detalhes e fontes.')
    elif m['secao'] == 'premios':
        desc = (f'As {m["n"]} vitórias do Brasil no {m["esporte"]}, de {min(anos)} a {max(anos)}, com detalhes e fontes.'
                if m['n'] > 1 else f'A vitória do Brasil no {m["esporte"]} ({anos[0]}), com detalhes e fontes.')
    else:
        desc = (f'Os {m["n"]} títulos do Brasil em {m["competicao"]}, de {min(anos)} a {max(anos)}, com campeões, '
                'detalhes e fontes.' if m['n'] > 1 else
                f'O título do Brasil em {m["competicao"]} ({anos[0]}), com detalhes e fontes.')
    ld = [{'@type': 'WebPage', '@id': f'{SITE}/m/{m["id"]}.html', 'url': f'{SITE}/m/{m["id"]}.html', 'name': titulo_pag,
           'description': desc, 'inLanguage': 'pt-BR', 'isPartOf': {'@id': SITE + '/#website'},
           'dateModified': ATUALIZADO.isoformat()},
          {'@type': 'BreadcrumbList', 'itemListElement': [
              {'@type': 'ListItem', 'position': 1, 'name': NOME, 'item': SITE + '/'},
              {'@type': 'ListItem', 'position': 2, 'name': SECAO_NOME[m['secao']], 'item': f'{SITE}/#{m["secao"]}'},
              {'@type': 'ListItem', 'position': 3, 'name': m['esporte'], 'item': f'{SITE}/m/{m["id"]}.html'}]}]
    pre = '../'
    h = head(titulo_pag, desc, f'm/{m["id"]}.html', pre, ld)
    h += topo(pre)
    g = Counter(x['genero'] for x in t)
    stats = [f'<li><b>{m["n"]}</b> {"título" if m["n"] == 1 else "títulos"}</li>']
    if len(set(anos)) > 1:
        stats.append(f'<li><b>{min(anos)}</b> primeiro</li><li><b>{max(anos)}</b> mais recente</li>')
    else:
        stats.append(f'<li><b>{anos[0]}</b> ano</li>')
    if g['M'] and g['F']:
        stats.append(f'<li><b>{g["M"]}</b> masc. · <b>{g["F"]}</b> fem.</li>')
    if m['tipo'] != 'selecao':
        c = Counter(x['campeao'] for x in t)
        stats.append(f'<li><b>{len(c)}</b> {"campeão" if len(c) == 1 else "campeões"}</li>')
    tem_prova = any(x.get('prova') for x in t)
    tem_local = any(x.get('local') for x in t)
    gen_nome = {'M': 'Masc.', 'F': 'Fem.', 'X': 'Misto', 'A': 'Aberta'}
    mostra_gen = len(g) > 1

    def selo(x):   # nos prêmios, "A" é prêmio dado a uma obra ou empresa: sem selo de gênero
        if x['genero'] == 'A' and m['secao'] == 'premios':
            return ''
        return f'<span class="g g-{x["genero"]}">{gen_nome[x["genero"]]}</span>'
    if any(x.get('aberta') for x in t):
        nota_aberta = ('<p class="nota-aberta muted">Alguns títulos desta lista são de categorias abertas, em que homens e '
                       'mulheres disputam juntos. Neles, masculino ou feminino indica quem venceu.</p>\n')
    else:
        nota_aberta = ''
    linhas = []
    for i, x in enumerate(t, 1):
        cel = [f'<td class="c-ano">{x["ano"]}</td>']
        if tem_prova:
            p = esc(x.get('prova', ''))
            if mostra_gen:
                p = f'{p} {selo(x)}' if p else selo(x)
            cel.append(f'<td class="c-prova">{p}</td>')
        camp = esc(x['campeao'])
        if not tem_prova and mostra_gen:
            camp += f' {selo(x)}'
        if x['checagem'] == 'a conferir':
            camp += ' <span class="chk" title="Título ainda em checagem nas fontes">a conferir</span>'
        cel.append(f'<td class="c-camp"><strong>{camp}</strong></td>')
        if tem_local:
            cel.append(f'<td class="c-local">{esc(x.get("local", ""))}</td>')
        det = esc(x.get('detalhe', ''))
        if x.get('nota'):
            det += f'<span class="nota">{esc(x["nota"])}</span>'
        fl = ''.join(f'<a href="{esc(f["url"])}" target="_blank" rel="noopener" title="{esc(f.get("titulo", ""))}">{esc(dominio(f["url"]))}</a>'
                     for f in x.get('fontes', []))
        if fl:
            det += f'<span class="src">Fonte: {fl}</span>'
        cel.append(f'<td class="c-det">{det}</td>')
        linhas.append(f'<tr id="t-{i}">{"".join(cel)}</tr>')
    cab = ['<th scope="col">Ano</th>']
    if tem_prova:
        cab.append('<th scope="col">Prova</th>')
    cab.append('<th scope="col">Campeão</th>')
    if tem_local:
        cab.append('<th scope="col">Local</th>')
    cab.append('<th scope="col">Detalhes</th>')
    fontes = ''.join(f'<li><a href="{esc(f["url"])}" target="_blank" rel="noopener">{esc(f.get("titulo") or dominio(f["url"]))}</a> <span class="muted">{esc(dominio(f["url"]))}</span></li>'
                     for f in fontes_de(m))
    aviso = ''
    if m['status'] == 'parcial':
        aviso = f'<p class="callout"><strong>Lista parcial.</strong> {esc(m.get("nota", ""))}</p>'
    elif m.get('nota'):
        aviso = f'<p class="callout soft">{esc(m["nota"])}</p>'
    nav = '<nav class="pager" aria-label="Outras modalidades">'
    if ant:
        nav += f'<a href="{ant["id"]}.html" rel="prev">{ICO["left"]}<span><small>Anterior</small>{esc(ant["esporte"])}</span></a>'
    else:
        nav += '<span></span>'
    if prox:
        nav += f'<a href="{prox["id"]}.html" rel="next" class="next"><span><small>Próxima</small>{esc(prox["esporte"])}</span>{ICO["right"]}</a>'
    nav += '</nav>'
    corpo = f'''<main id="conteudo" class="wrap page">
<p class="crumbs"><a href="../">Início</a> <span aria-hidden="true">›</span> <a href="../#{m["secao"]}">{esc(SECAO_NOME[m["secao"]])}</a></p>
<header class="m-head">
  <span class="m-ico" aria-hidden="true">{m["emoji"]}</span>
  <div>
    <p class="eyebrow">{esc(m["esporte"])}{' · Paralímpico' if m['paralimpico'] else (' · Paradesporto' if m['adaptado'] else '')}</p>
    <h1>{esc(m["esporte"] + " nos " + m["competicao"] if m["secao"] == "olimpiadas" else m["esporte"] if m["secao"] == "premios" else m["competicao"])}</h1>
    <p class="lead">{esc(m["porque"])}</p>
  </div>
</header>
<ul class="m-stats">{''.join(stats)}</ul>
{aviso}
<div class="table-wrap"><table class="tit">
<caption class="sr">Títulos mundiais do Brasil: {esc(m["competicao"])}</caption>
<thead><tr>{''.join(cab)}</tr></thead>
<tbody>{''.join(linhas)}</tbody>
</table></div>
{nota_aberta}<section class="m-fontes" aria-labelledby="h-fontes"><h2 id="h-fontes">Fontes</h2><ul>{fontes}</ul></section>
{nav}
</main>
'''
    return h + corpo + rodape(pre)


def pagina_sobre(mods, fora, total):
    desc = 'Como o Brasil no Topo do Mundo escolhe e confere os títulos mundiais: o que conta, o que fica de fora e por quê.'
    h = head(f'Sobre e critérios · {NOME}', desc, 'sobre.html', '')
    h += topo('', 'sobre.html')
    fora_ord = sorted(fora, key=lambda f: norm(f['nome']))
    vistos, itens = set(), []
    for f in fora_ord:
        k = norm(f['nome'])
        if k in vistos:
            continue
        vistos.add(k)
        itens.append(f'<li><strong>{esc(f["nome"])}</strong> {esc(f["motivo"])}</li>')
    parciais = [m for m in mods if m['status'] == 'parcial']
    a_conferir = sum(1 for m in mods for t in m['titulos'] if t['checagem'] == 'a conferir')
    priv = ('O site não usa cookies e não coleta dados pessoais. Para saber quantas pessoas visitam cada página, usamos o '
            'Cloudflare Web Analytics, que conta visitas sem cookies e sem identificar ninguém.' if CF_TOKEN else
            'O site não usa cookies, não coleta dados pessoais e não usa ferramentas de análise de visitas.')
    parc = ''
    if parciais:
        parc = ('<p>Algumas listas ainda estão incompletas e aparecem marcadas como <em>lista parcial</em>: '
                + ', '.join(f'<a href="m/{m["id"]}.html">{esc(m["esporte"])}</a>' for m in parciais) + '.</p>')
    corpo = f'''<main id="conteudo" class="wrap page prose">
<p class="eyebrow">Sobre</p>
<h1>Como contamos os títulos</h1>
<p class="lead">O {NOME} reúne todos os títulos mundiais do Brasil no campeonato de maior nível de cada modalidade e nos Jogos Olímpicos e Paralímpicos: hoje são {total} conquistas em {len(mods)} competições.</p>

<h2>O que conta</h2>
<ul>
<li><strong>Uma competição por modalidade, a de maior nível no mundo.</strong> No futebol, a Copa do Mundo da FIFA; no vôlei, o Campeonato Mundial da FIVB; no surfe, o circuito mundial da WSL; no MMA, o UFC; no automobilismo, a Fórmula 1.</li>
<li><strong>Jogos Olímpicos e Paralímpicos.</strong> A medalha de ouro nos Jogos, de verão ou de inverno, também conta como título mundial, ao lado do mundial de cada esporte. Cada esporte dos Jogos tem a sua página, na seção própria.</li>
<li><strong>Quando o topo mudou de dono, valem as duas eras.</strong> O futsal teve mundiais da FIFUSA antes de a FIFA assumir, em 1989; o futebol de areia teve mundiais antes da Copa da FIFA, criada em 2005. Cada caso está explicado na página da modalidade.</li>
<li><strong>Torneios sem federação.</strong> Torneio organizado por empresa ou liga só conta quando é o de maior nível da modalidade, como os mundiais dos esports, do Magic e da Kings League. No breaking, o Red Bull BC One vale até 2018; desde 2019, o topo é o Mundial da WDSF e os Jogos Olímpicos.</li>
<li><strong>Quem representa o Brasil:</strong> seleções e atletas que competiam pelo Brasil na época do título. Brasileiros campeões por outros países não entram.</li>
<li><strong>Clubes brasileiros</strong> entram nos mundiais de clubes de maior nível, como a Copa do Mundo de Clubes da FIFA e a Copa Intercontinental, reconhecida pela FIFA como título mundial desde 2017.</li>
<li><strong>Esports:</strong> contam os times de maioria brasileira, mesmo quando a organização é estrangeira, e os times de organizações brasileiras com brasileiros entre os titulares.</li>
<li><strong>Olimpíadas de conhecimento e robótica.</strong> Nas olimpíadas internacionais para estudantes, como a de matemática, conta só o primeiro lugar geral, individual ou por equipes; medalha de ouro não basta. Na robótica, contam a RoboCup, a principal competição entre universidades, e o prêmio principal do Festival Mundial da FIRST LEGO League, a maior competição para estudantes.</li>
<li><strong>Prêmios e concursos.</strong> Fora do esporte, contam os prêmios e concursos de maior nível do mundo em cada área: no cinema, o Oscar, o Globo de Ouro, o BAFTA e as competições oficiais de Cannes, Berlim e Veneza; na TV, o Emmy Internacional; na animação, nos quadrinhos e nos livros infantis, Annecy, Annie, Eisner, Angoulême, Hans Christian Andersen e Astrid Lindgren; na música, o Grammy, o campo geral do Grammy Latino, os grandes concursos de música clássica e o Mundial de DJs; na publicidade, os Grand Prix do Cannes Lions; na arquitetura, o Pritzker; na matemática, a Medalha Fields; no jornalismo, o Pulitzer; e os grandes concursos de beleza. Conta o prêmio principal de cada categoria; indicações, prêmios honorários e prêmios de segundo escalão ficam de fora. Os prêmios ficam numa seção própria, separada dos esportes.</li>
<li><strong>Paradesporto:</strong> esportes paralímpicos e outros esportes adaptados para pessoas com deficiência contam como modalidades próprias.</li>
<li><strong>Masculino, feminino e misto.</strong> Misto é quando homens e mulheres vencem juntos, como nas duplas mistas e nos revezamentos mistos. Em categorias abertas a todos, como a maioria dos esports e as batalhas de DJ, vale quem venceu: um time só de homens conta como masculino. Quando não deu para confirmar quem formava o time campeão, o título aparece como “categoria aberta” e fica fora dos filtros de gênero.</li>
<li><strong>Individuais, coletivos e eletrônicos.</strong> Esportes de seleções, clubes e times são coletivos, e o vôlei de praia também. Os outros são individuais, mesmo quando têm provas em dupla ou revezamento. Os esports formam o terceiro grupo, com o Magic, que também se joga na versão digital. O bridge fica num quarto grupo, junto com as olimpíadas de conhecimento e a robótica. As batalhas de DJ entram nos prêmios e concursos, ao lado da música.</li>
</ul>

<h2>O que fica de fora</h2>
<ul>
<li><strong>Jogos Olímpicos da Juventude</strong> e esportes de demonstração nos Jogos.</li>
<li><strong>Categorias de base</strong> (sub-20, sub-17, juniores), veteranos, jogos militares e universitários.</li>
<li><strong>Competições abaixo do mundial principal</strong>, como a Copa do Mundo de Vôlei, a Liga das Nações, o mundial de piscina curta e o mundial indoor de atletismo.</li>
<li><strong>Esportes com animais</strong>, como hipismo, rodeio e turfe.</li>
</ul>
{(f'<details class="fora-box"><summary>Ver os {len(itens)} casos que ficaram de fora, com o motivo</summary><ul class="fora">' + ''.join(itens) + '</ul></details>') if itens else ''}

<h2>Como conferimos</h2>
<p>Cada título tem pelo menos uma fonte: a página oficial da federação, os resultados da competição ou levantamentos de referência. As fontes estão no pé de cada modalidade e reunidas na página <a href="fontes.html">Fontes</a>.{(" O único título ainda sem confirmação completa aparece marcado como <em>a conferir</em>." if a_conferir == 1 else f" Os {a_conferir} títulos ainda sem confirmação completa aparecem marcados como <em>a conferir</em>.") if a_conferir else ""}</p>
{parc}
<p>Encontrou um erro ou um título faltando? <a href="{LINKEDIN}" target="_blank" rel="noopener">Mande uma mensagem para a BiblioVerse no LinkedIn</a>.</p>

<h2>Projetos recomendados</h2>
{COMUM["grid"]}

<h2>Privacidade</h2>
<p>{priv}</p>
</main>
'''
    return h + corpo + rodape('')


def pagina_fontes(mods):
    desc = 'As fontes usadas para conferir cada título mundial do Brasil, competição por competição.'
    h = head(f'Fontes · {NOME}', desc, 'fontes.html', '')
    h += topo('', 'fontes.html')
    blocos = []
    for k, nome, _ in SECOES:
        lista = [m for m in mods if m['secao'] == k]
        if not lista:
            continue
        b = f'<h2>{esc(nome)}</h2>'
        for m in lista:
            fs = ''.join(f'<li><a href="{esc(f["url"])}" target="_blank" rel="noopener">{esc(f.get("titulo") or dominio(f["url"]))}</a> <span class="muted">{esc(dominio(f["url"]))}</span></li>'
                         for f in fontes_de(m))
            b += f'<h3><a href="m/{m["id"]}.html">{esc(m["esporte"])}</a> <small>{esc(m["competicao"])}</small></h3><ul>{fs}</ul>'
        blocos.append(b)
    corpo = f'''<main id="conteudo" class="wrap page prose fontes">
<p class="eyebrow">Fontes</p>
<h1>De onde vêm os dados</h1>
<p class="lead">Cada modalidade lista as páginas usadas para conferir seus títulos. Preferimos resultados oficiais das federações e levantamentos completos de cada competição.</p>
{''.join(blocos)}
</main>
'''
    return h + corpo + rodape('')


def pagina_404():
    h = head(f'Página não encontrada · {NOME}', 'Esta página não existe.', '404.html', '/', noindex=True)
    h += topo('/')
    corpo = f'''<main id="conteudo" class="wrap page prose nf">
<p class="eyebrow">Erro 404</p>
<h1>Essa não subiu ao pódio</h1>
<p class="lead">A página que você procurou não existe ou mudou de endereço.</p>
<p><a class="pill-link" href="/">Voltar ao início {ICO['right']}</a></p>
</main>
'''
    return h + corpo + rodape('/')


# ---------------------------------------------------------------- dados para o JS e para IA

def dados_js(mods):
    out = []
    for m in mods:
        out.append({'id': m['id'], 's': m['secao'], 'e': m['esporte'], 'c': m['competicao'], 't': m['tipo'],
                    'p': 1 if m['para'] else 0, 'f': m['familia'], 'k': m['categoria'], 'i': m['emoji'],
                    'x': [[t['ano'], t['genero'], t.get('prova', ''), t['campeao'], t.get('local', '')] for t in m['titulos']]})
    return 'window.BNT=' + json.dumps({'m': out}, ensure_ascii=False, separators=(',', ':')) + ';\n'


def llms(mods, total):
    curto = [f'# {NOME}', '',
             f'> Todos os títulos mundiais do Brasil no campeonato de maior nível de cada modalidade: {total} conquistas '
             f'em {len(mods)} competições, de seleções, atletas, clubes e times de esports, com fontes. Em português.', '',
             f'Atualizado em {data_extenso(ATUALIZADO)}. Critérios: {SITE}/sobre.html', '',
             f'- [Lista completa em texto]({SITE}/llms-full.txt)', '', '## Modalidades', '']
    longo = [f'# {NOME}: todos os títulos mundiais do Brasil', '',
             f'Fonte: {SITE}/ · atualizado em {data_extenso(ATUALIZADO)} · critérios em {SITE}/sobre.html', '']
    sec = None
    for m in mods:
        curto.append(f'- [{m["esporte"]}: {m["competicao"]}]({SITE}/m/{m["id"]}.html): {plural(m["n"], "título", "títulos")}')
        if m['secao'] != sec:
            sec = m['secao']
            longo += [f'## {SECAO_NOME[sec]}', '']
        longo += [f'### {m["esporte"]}: {m["competicao"]} ({plural(m["n"], "título", "títulos")})', '', m['porque'], '']
        if m['status'] == 'parcial':
            longo += [f'Lista parcial. {m.get("nota", "")}', '']
        for t in m['titulos']:
            partes = [str(t['ano'])]
            if t.get('prova'):
                partes.append(t['prova'])
            partes.append(t['campeao'])
            if t.get('local'):
                partes.append(t['local'])
            linha = '- ' + ' · '.join(partes)
            if t.get('detalhe'):
                linha += f' ({t["detalhe"]})'
            longo.append(linha)
        longo += ['', f'Página: {SITE}/m/{m["id"]}.html', '']
    return '\n'.join(curto) + '\n', '\n'.join(longo) + '\n'


# ---------------------------------------------------------------- main

def escrever(caminho, texto):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding='utf-8', newline='\n')


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pasta = DATA
    if '--data' in sys.argv:
        pasta = Path(sys.argv[sys.argv.index('--data') + 1])
    mods, fora, erros = carregar(pasta)
    e2, avisos = validar(mods)
    erros += e2
    for a in avisos:
        print('aviso:', a)
    if erros:
        for e in erros:
            print('ERRO:', e)
        sys.exit(1)
    mods = preparar(mods)
    total = sum(m['n'] for m in mods)
    campeoes = {(m['tipo'], t['campeao']) for m in mods for t in m['titulos']}
    print(f'{len(mods)} competições, {total} títulos, {len(campeoes)} campeões, {len(fora)} casos fora')
    if '--check' in sys.argv:
        return
    # limpa páginas de modalidade antigas
    mdir = ROOT / 'm'
    if mdir.exists():
        for p in mdir.glob('*.html'):
            p.unlink()
    repete = Counter(m['esporte'] for m in mods if m['secao'] not in ('olimpiadas', 'premios'))
    for m in mods:
        m['titulo_repete'] = m['secao'] not in ('olimpiadas', 'premios') and repete[m['esporte']] > 1
    escrever(ROOT / 'index.html', pagina_inicial(mods, total, len(campeoes)))
    for i, m in enumerate(mods):
        ant = mods[i - 1] if i > 0 else None
        prox = mods[i + 1] if i + 1 < len(mods) else None
        escrever(mdir / f'{m["id"]}.html', pagina_modalidade(m, ant, prox))
    escrever(ROOT / 'sobre.html', pagina_sobre(mods, fora, total))
    escrever(ROOT / 'fontes.html', pagina_fontes(mods))
    escrever(ROOT / '404.html', pagina_404())
    escrever(ROOT / 'data' / 'titulos.js', dados_js(mods))
    curto, longo = llms(mods, total)
    escrever(ROOT / 'llms.txt', curto)
    escrever(ROOT / 'llms-full.txt', longo)
    urls = ['', 'sobre.html', 'fontes.html'] + [f'm/{m["id"]}.html' for m in mods]
    escrever(ROOT / 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
             + ''.join(f'  <url><loc>{SITE}/{u}</loc><lastmod>{ATUALIZADO.isoformat()}</lastmod></url>\n' for u in urls)
             + '</urlset>\n')
    escrever(ROOT / 'robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n\n'
             f'# Resumo do site para assistentes de IA: {SITE}/llms.txt\n# Todos os títulos em texto: {SITE}/llms-full.txt\n')
    escrever(ROOT / 'site.webmanifest', json.dumps({
        'name': NOME, 'short_name': 'Topo do Mundo', 'description': 'Todos os títulos mundiais do Brasil.',
        'lang': 'pt-BR', 'start_url': '/', 'display': 'standalone', 'background_color': '#F2F5EF', 'theme_color': '#009C3B',
        'icons': [{'src': '/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
                  {'src': '/icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
                  {'src': '/icon-maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}]},
        ensure_ascii=False, indent=2) + '\n')
    escrever(ROOT / 'favicon.svg', logo_svg() + '\n')
    escrever(ROOT / 'CNAME', 'brasilnotopodomundo.biblioverse.org\n')
    (ROOT / 'assets').mkdir(exist_ok=True)
    for f in STATIC.iterdir():
        shutil.copyfile(f, ROOT / 'assets' / f.name)
    print('site gerado em', ROOT)


if __name__ == '__main__':
    main()
