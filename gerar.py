"""Agente #5 - sites locais de captacao de orcamentos (rank & rent).

python gerar.py            -> gera conteudo que falta (Gemini) e renderiza docs/
python gerar.py --artigo   -> + 1 artigo novo por site (rodado semanalmente pelo GitHub Actions)

Regras: site honesto. Nao inventa empresa, endereco, CNPJ nem avaliacoes.
Se apresenta como servico que conecta o cliente a profissionais da regiao.
"""
import datetime, html, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(RAIZ, "sites.json"), encoding="utf-8"))
KEY = os.environ.get("GEMINI_KEY", "")
DOCS = os.path.join(RAIZ, "docs")
CONT = os.path.join(RAIZ, "conteudo")


def gemini(prompt):
    if not KEY:
        return None
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"responseMimeType": "application/json"}}).encode()
    for tent in range(3):
        for modelo in ("gemini-flash-latest", "gemini-flash-lite-latest"):
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={KEY}"
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(
                    url, body, {"Content-Type": "application/json"}), timeout=90))
                t = r["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(re.search(r"[\{\[].*[\}\]]", t, re.S).group(0))
            except Exception as e:
                print("gemini erro:", modelo, e)
        time.sleep(15 * (tent + 1))
    return None


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:70]


def ler(p, padrao):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return padrao


def gravar(p, dados):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        if isinstance(dados, str):
            f.write(dados)
        else:
            json.dump(dados, f, ensure_ascii=False, indent=1)


def conteudo_base(s):
    p = os.path.join(CONT, s["slug"], "base.json")
    c = ler(p, None)
    if c:
        return c
    c = gemini(f"""Escreva o texto de um site de captacao de orcamentos de {s['nicho']} em {s['cidade']}.
O site NAO e uma empresa: ele conecta o cliente a profissionais de {s['nicho']} da regiao, sem custo para o cliente.
Nao invente nome de empresa, endereco, CNPJ, numeros de clientes atendidos, anos de experiencia nem depoimentos.
Portugues do Brasil, tom direto, otimizado para Google (palavra-chave "{s['titulo'].lower()}").
Servicos: {', '.join(s['servicos'])}.
Retorne JSON: {{"intro": "2 frases", "servicos": {{"<servico exato da lista>": "2 frases sobre o servico"}},
"como_funciona": ["passo 1", "passo 2", "passo 3"], "dicas": ["3 a 5 dicas praticas curtas"],
"faq": [{{"p": "pergunta", "r": "resposta curta"}}] (5 perguntas)}}""")
    if not c:  # sem chave/erro: texto padrao
        c = {"intro": f"Precisa de {s['nicho']} em {s['cidade']}? Descreva o problema e receba contato de profissionais da região para orçamento.",
             "servicos": {x: f"{x} em {s['cidade']} e região. Peça orçamento sem compromisso." for x in s["servicos"]},
             "como_funciona": ["Você descreve o serviço pelo WhatsApp.", "Encaminhamos para um profissional da região.", "O profissional combina o orçamento direto com você."],
             "dicas": [], "faq": [{"p": "O orçamento é pago?", "r": "Não. O pedido de orçamento é gratuito e sem compromisso."}]}
    gravar(p, c)
    return c


def novo_artigo(s):
    pasta = os.path.join(CONT, s["slug"], "artigos")
    feitos = [ler(os.path.join(pasta, f), {}).get("titulo", "") for f in sorted(os.listdir(pasta))] if os.path.isdir(pasta) else []
    a = gemini(f"""Escreva 1 artigo de blog util (600 a 900 palavras) para um site de {s['nicho']} em {s['cidade']}.
Tema: duvida real que pessoas pesquisam no Google sobre {s['nicho']} (custo medio, causas, prevencao, quando chamar profissional...).
Nao repita estes titulos: {json.dumps(feitos, ensure_ascii=False)}.
Nao invente estatisticas, nomes de empresas nem depoimentos. Precos so como faixa aproximada e avisando que variam.
Retorne JSON: {{"titulo": "...", "resumo": "1 frase para meta description", "secoes": [{{"h2": "...", "paragrafos": ["..."]}}]}}""")
    if not a or not a.get("titulo"):
        print("artigo nao gerado para", s["slug"])
        return
    a["data"] = datetime.date.today().isoformat()
    a["slug"] = slugify(a["titulo"])
    gravar(os.path.join(pasta, a["data"] + "-" + a["slug"] + ".json"), a)
    print("artigo:", s["slug"], a["titulo"])


CSS = """*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1d2430;background:#f6f8fb;line-height:1.55}
a{color:var(--c)}header{background:var(--c);color:#fff;padding:28px 16px}header .w,main,footer .w{max-width:880px;margin:0 auto}
h1{margin:0 0 8px;font-size:clamp(1.6rem,5vw,2.3rem)}header p{margin:0 0 18px;opacity:.95}
.btn{display:inline-block;background:#25d366;color:#fff;font-weight:700;padding:14px 22px;border-radius:10px;text-decoration:none}
main{padding:8px 16px 40px}section{background:#fff;border-radius:12px;padding:18px;margin:16px 0;box-shadow:0 1px 3px #0001}
h2{margin-top:0;color:var(--c)}.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}
.card{border:1px solid #e3e8ef;border-radius:10px;padding:12px}.card h3{margin:0 0 6px;font-size:1.05rem}
.bairros{display:flex;flex-wrap:wrap;gap:6px}.bairros span{background:#eef2f7;border-radius:20px;padding:4px 10px;font-size:.9rem}
details{border-bottom:1px solid #e3e8ef;padding:8px 0}summary{cursor:pointer;font-weight:600}
.flut{position:fixed;right:16px;bottom:16px;box-shadow:0 4px 14px #0003}footer{color:#5b6573;font-size:.85rem;padding:20px 16px 90px}"""


def wa(s, extra=""):
    msg = f"Olá! Vim pelo site {s['titulo']} e quero um orçamento{extra}."
    return f"https://wa.me/{CFG['whatsapp']}?text=" + urllib.parse.quote(msg)


def pagina(s, titulo, descricao, url, corpo, ld=None):
    e = html.escape
    ld_tag = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ""
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(descricao)}">
<style>:root{{--c:{s['cor']}}}{CSS}</style>{ld_tag}</head><body>{corpo}
<a class="btn flut" href="{wa(s)}" rel="nofollow">Orçamento no WhatsApp</a>
<footer><div class="w">Este site conecta clientes a profissionais independentes de {e(s['nicho'])} em {e(s['cidade'])} e região.
O pedido de orçamento é gratuito. Preço, prazo e execução são combinados diretamente com o profissional.</div></footer></body></html>"""


def render(s):
    e = html.escape
    c = conteudo_base(s)
    base = f"{CFG['base_url']}/{s['slug']}/"
    pasta = os.path.join(CONT, s["slug"], "artigos")
    arts = [ler(os.path.join(pasta, f), None) for f in sorted(os.listdir(pasta), reverse=True)] if os.path.isdir(pasta) else []
    arts = [a for a in arts if a]
    serv = "".join(f'<div class="card"><h3>{e(k)}</h3><p>{e(c["servicos"].get(k, ""))}</p><a href="{wa(s, " de " + k.lower())}" rel="nofollow">Pedir orçamento</a></div>' for k in s["servicos"])
    passos = "".join(f"<li>{e(x)}</li>" for x in c.get("como_funciona", []))
    dicas = "".join(f"<li>{e(x)}</li>" for x in c.get("dicas", []))
    faq = "".join(f"<details><summary>{e(f['p'])}</summary><p>{e(f['r'])}</p></details>" for f in c.get("faq", []))
    bairros = "".join(f"<span>{e(b)}</span>" for b in s["bairros"])
    lista_arts = "".join(f'<li><a href="artigos/{a["slug"]}.html">{e(a["titulo"])}</a></li>' for a in arts[:12])
    corpo = f"""<header><div class="w"><h1>{e(s['titulo'])}</h1><p>{e(c['intro'])}</p>
<a class="btn" href="{wa(s)}" rel="nofollow">Pedir orçamento grátis</a></div></header><main>
<section><h2>Serviços</h2><div class="grid">{serv}</div></section>
<section><h2>Como funciona</h2><ol>{passos}</ol></section>
<section><h2>Bairros atendidos</h2><div class="bairros">{bairros}</div><p>Também atendemos pedidos da região metropolitana de {e(s['cidade'])}.</p></section>
{f'<section><h2>Dicas</h2><ul>{dicas}</ul></section>' if dicas else ''}
<section><h2>Perguntas frequentes</h2>{faq}</section>
{f'<section><h2>Artigos</h2><ul>{lista_arts}</ul></section>' if lista_arts else ''}</main>"""
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["p"], "acceptedAnswer": {"@type": "Answer", "text": f["r"]}} for f in c.get("faq", [])]}
    gravar(os.path.join(DOCS, s["slug"], "index.html"), pagina(s, f"{s['titulo']} | Orçamento grátis", c["intro"][:155], base, corpo, ld))
    urls = [base]
    for a in arts:
        secs = "".join(f"<h2>{e(x.get('h2', ''))}</h2>" + "".join(f"<p>{e(p)}</p>" for p in x.get("paragrafos", [])) for x in a.get("secoes", []))
        corpo = f"""<header><div class="w"><p><a href="../" style="color:#fff">← {e(s['titulo'])}</a></p><h1>{e(a['titulo'])}</h1></div></header>
<main><section>{secs}<p><a class="btn" href="{wa(s)}" rel="nofollow">Pedir orçamento grátis</a></p></section></main>"""
        u = f"{base}artigos/{a['slug']}.html"
        gravar(os.path.join(DOCS, s["slug"], "artigos", a["slug"] + ".html"), pagina(s, a["titulo"], a.get("resumo", "")[:155], u, corpo))
        urls.append(u)
    return urls


def main():
    os.makedirs(DOCS, exist_ok=True)
    urls = []
    for s in CFG["sites"]:
        if "--artigo" in sys.argv:
            novo_artigo(s)
        urls += render(s)
    hoje = datetime.date.today().isoformat()
    gravar(os.path.join(DOCS, "sitemap.xml"), '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           + "".join(f"<url><loc>{u}</loc><lastmod>{hoje}</lastmod></url>" for u in urls) + "</urlset>\n")
    gravar(os.path.join(DOCS, "robots.txt"), f"User-agent: *\nAllow: /\nSitemap: {CFG['base_url']}/sitemap.xml\n")
    gravar(os.path.join(DOCS, "index.html"), "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Orçamentos em Curitiba</title><ul>"
           + "".join(f'<li><a href="{s["slug"]}/">{html.escape(s["titulo"])}</a></li>' for s in CFG["sites"]) + "</ul>")
    gravar(os.path.join(DOCS, ".nojekyll"), "")
    print(len(urls), "paginas")


if __name__ == "__main__":
    main()
