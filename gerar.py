"""Gera os posts do blog-auto: conteudo/blog/<slug>.json -> blog/<slug>.html (URL /blog/<slug>).

Também reescreve o trecho entre os marcadores blog-auto em blog.html (cards) e sitemap.xml.
Os posts antigos, feitos à mão (blog-*.html na raiz), não são tocados. Rodar: python3 gerar.py
"""
import html
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SITE = 'https://acelerago.com.br'
MESES = 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split()
e = lambda s: html.escape(str(s), quote=True)


def data_br(iso: str, curto=False) -> str:
    a, m, d = iso[:10].split('-')
    mes = MESES[int(m) - 1]
    return f'{mes[:3].capitalize()} {a}' if curto else f'{int(d)} de {mes} de {a}'


def jsonld(p: dict, url: str) -> str:
    imgs = p.get('imagens_ld') or []
    grafo = [
        {'@type': 'BlogPosting', '@id': f'{url}#artigo', 'headline': p['titulo'], 'description': p['descricao'],
         'datePublished': p['data'], 'dateModified': p.get('atualizado', p['data']), 'inLanguage': 'pt-BR',
         'keywords': p['palavra_chave'], 'mainEntityOfPage': url,
         'author': {'@type': 'Person', 'name': 'Ronaldo Detoni', 'url': f'{SITE}/#ronaldo'},
         'publisher': {'@type': 'Organization', 'name': 'AceleraGO', 'url': f'{SITE}/',
                       'logo': {'@type': 'ImageObject', 'url': f'{SITE}/acelerafundotransp.png'}},
         **({'image': [{'@id': i['@id']} for i in imgs]} if imgs else {})},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Início', 'item': f'{SITE}/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': f'{SITE}/blog'},
            {'@type': 'ListItem', 'position': 3, 'name': p['titulo'], 'item': url}]},
        *imgs,
    ]
    if p.get('faq'):
        grafo.append({'@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in p['faq']]})
    return json.dumps({'@context': 'https://schema.org', '@graph': grafo}, ensure_ascii=False).replace('</', '<\\/')


def pagina(modelo: str, p: dict, todos: list[dict]) -> str:
    url = f'{SITE}/blog/{p["slug"]}'
    capa = p.get('capa')
    outros = [o for o in todos if o['slug'] != p['slug']][:4]
    troca = {
        'TITLE_TAG': e(p['title_tag']), 'DESCRICAO': e(p['descricao']), 'URL': url, 'TITULO': e(p['titulo']),
        'OG_IMAGEM': SITE + capa['url'] if capa else f'{SITE}/og-image.jpg.jpg', 'DATA': p['data'],
        'JSONLD': jsonld(p, url), 'CATEGORIA': e(p['categoria']), 'ICONE': e(p.get('icone', 'ph-article')),
        'DATA_BR': data_br(p['data']), 'MINUTOS': str(p.get('minutos', 5)), 'RESUMO': e(p['resumo']),
        'CAPA': (f'          <figure class="blog-article-img"><img src="{e(capa["url"])}" alt="{e(capa["alt"])}" '
                 f'width="{capa["width"]}" height="{capa["height"]}" fetchpriority="high" /></figure>') if capa else '',
        'CORPO': p['corpo_html'],  # HTML já limitado pelo blog-auto (p, h2, h3, listas, links, figuras)
        'FAQ': ('<h2>Perguntas frequentes</h2>\n' + '\n'.join(f'<h3>{e(f["q"])}</h3>\n<p>{e(f["a"])}</p>' for f in p['faq'])) if p.get('faq') else '',
        'FONTES': ('<h3>Fontes</h3>\n<ul>' + ''.join(f'<li><a href="{e(f["url"])}" target="_blank" rel="noopener">{e(f["titulo"])}</a></li>'
                                                for f in p['fontes'] if str(f.get('url', '')).startswith('https://')) + '</ul>') if p.get('fontes') else '',
        'RELACIONADOS': '\n'.join(f'              <li><a href="/blog/{e(o["slug"])}">{e(o["titulo"])}</a></li>' for o in outros)
                        or '              <li><a href="/blog">Todos os artigos</a></li>',
    }
    return re.sub(r'\{\{([A-Z_]+)\}\}', lambda m: troca[m.group(1)], modelo)


def card(p: dict) -> str:
    return f'''        <a href="/blog/{e(p["slug"])}" class="blog-card fade-in">
          <div class="blog-card-img blog-img-strategy"><i class="ph {e(p.get("icone", "ph-article"))}"></i></div>
          <div class="blog-card-body">
            <span class="blog-card-badge"><i class="ph {e(p.get("icone", "ph-article"))}"></i> {e(p["categoria"])}</span>
            <h2>{e(p["titulo"])}</h2>
            <p>{e(p["descricao"])}</p>
            <div class="blog-card-meta">
              <span><i class="ph ph-clock"></i> {p.get("minutos", 5)} min de leitura</span>
              <span><i class="ph ph-calendar-blank"></i> {data_br(p["data"], curto=True)}</span>
            </div>
            <span class="blog-card-read">Ler artigo <i class="ph ph-arrow-right"></i></span>
          </div>
        </a>
'''


def entre_marcadores(arq: Path, miolo: str):
    s = arq.read_text()
    novo, n = re.subn(r'(<!-- blog-auto:inicio -->\n).*?(\s*<!-- blog-auto:fim -->)', lambda m: m.group(1) + miolo + m.group(2), s, flags=re.S)
    if n != 1:
        raise SystemExit(f'{arq.name}: marcadores blog-auto não encontrados')
    arq.write_text(novo)


def main():
    posts = [json.loads(f.read_text()) for f in sorted((RAIZ / 'conteudo/blog').glob('*.json'))]
    posts.sort(key=lambda p: p['data'], reverse=True)
    modelo = (RAIZ / '_modelos/post.html').read_text()
    saida = RAIZ / 'blog'
    saida.mkdir(exist_ok=True)
    for velho in saida.glob('*.html'):
        if velho.stem not in {p['slug'] for p in posts}:
            velho.unlink()
    for p in posts:
        if not re.fullmatch(r'[a-z0-9-]+', p['slug']):
            raise SystemExit(f'slug inválido: {p["slug"]!r}')
        (saida / f'{p["slug"]}.html').write_text(pagina(modelo, p, posts))
    entre_marcadores(RAIZ / 'blog.html', ''.join(card(p) for p in posts))
    entre_marcadores(RAIZ / 'sitemap.xml', ''.join(
        f'  <url>\n    <loc>{SITE}/blog/{p["slug"]}</loc>\n    <lastmod>{p.get("atualizado", p["data"])[:10]}</lastmod>\n'
        f'    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>\n' for p in posts))
    print(f'{len(posts)} post(s) do blog-auto gerado(s)')


if __name__ == '__main__':
    main()
