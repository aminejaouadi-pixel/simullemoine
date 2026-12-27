import os, json, re, datetime
import anthropic

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

# 1. Lire la liste des articles existants pour éviter les doublons
with open("blog.html", "r", encoding="utf-8") as f:
    blog_html = f.read()

existing_titles = re.findall(r'<h[23][^>]*>(.*?)</h[23]>', blog_html, re.DOTALL)
existing_str = "\n".join(f"- {re.sub(r'<[^>]+>', '', t).strip()}" for t in existing_titles[:30])

# 2. Générer le nouvel article avec Claude
today = datetime.date.today()
mois_fr = ["janvier","février","mars","avril","mai","juin",
           "juillet","août","septembre","octobre","novembre","décembre"]
date_fr = f"{today.day} {mois_fr[today.month-1]} {today.year}"

prompt = f"""Tu es un expert en patrimoine, immobilier et fiscalité française.
Tu rédiges des articles SEO de haute qualité pour le blog de simullemoine.fr (un simulateur gratuit d'investissement immobilier : LMNP, SCI IS/IR, Pinel, Denormandie, déficit foncier, assurance-vie, PER, ETF).

Articles déjà publiés (ne pas répéter ces sujets) :
{existing_str}

Choisis un sujet d'actualité ou très recherché sur Google en France en {today.year} lié à l'investissement immobilier ou au patrimoine personnel, et génère un article complet prêt à publier.

Réponds UNIQUEMENT en JSON valide avec cette structure exacte :
{{
  "slug": "titre-en-minuscules-sans-accents-avec-tirets-{today.year}",
  "title": "Titre accrocheur et optimisé SEO (max 65 caractères)",
  "meta_description": "Meta description engageante 150-155 caractères avec mot-clé principal",
  "category": "Fiscalité | Immobilier | Épargne | Stratégie",
  "read_time": "6 min",
  "excerpt": "Résumé 2 phrases pour la carte blog (max 180 caractères)",
  "html_body": "Contenu complet de l'article en HTML sémantique (balises <h2>, <h3>, <p>, <ul>, <li>, <table>, <strong>) d'environ 900-1200 mots, avec exemples chiffrés concrets, tableaux comparatifs, et 1-2 liens naturels vers https://simullemoine.fr"
}}"""

msg = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=4000,
    messages=[{"role": "user", "content": prompt}]
)

raw = msg.content[0].text.strip()
raw = re.sub(r'^```json\s*', '', raw)
raw = re.sub(r'\s*```$', '', raw)
article = json.loads(raw)

# 3. Créer le fichier HTML de l'article
slug = article["slug"]
os.makedirs("blog", exist_ok=True)
article_path = f"blog/{slug}.html"

article_html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{article["title"]} | SimulLemoine</title>
  <meta name="description" content="{article["meta_description"]}">
  <link rel="canonical" href="https://simullemoine.fr{slug}.html">
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; line-height: 1.75; color: #1e293b; max-width: 800px; margin: 0 auto; padding: 20px; background: #f8fafc; }}
    header {{ padding: 15px 0; border-bottom: 1px solid #e2e8f0; margin-bottom: 30px; }}
    header a {{ text-decoration: none; color: #0f766e; font-weight: 700; }}
    .article-container {{ background: white; padding: 36px; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }}
    .badge {{ background: #ccfbf1; color: #0f766e; padding: 4px 10px; border-radius: 999px; font-size: 0.85rem; font-weight: 600; margin-right: 8px; }}
    .article-meta {{ color: #64748b; font-size: 0.9rem; margin-bottom: 16px; }}
    h1 {{ color: #0f172a; line-height: 1.25; margin-bottom: 24px; font-size: 2rem; }}
    h2 {{ color: #0f172a; margin-top: 32px; font-size: 1.4rem; }}
    h3 {{ color: #1e293b; margin-top: 24px; }}
    table {{ width: 100%; border-collapse: collapse; margin: 24px 0; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 12px; text-align: left; }}
    th {{ background: #f1f5f9; font-weight: 600; }}
    .cta-box {{ background: #f0fdfa; border: 1px solid #99f6e4; border-radius: 12px; padding: 28px; margin-top: 40px; text-align: center; }}
    .btn-primary {{ display: inline-block; background: #0f766e; color: white; padding: 12px 24px; border-radius: 8px; text-decoration: none; font-weight: 600; margin-top: 12px; }}
    footer {{ text-align: center; margin-top: 40px; color: #64748b; font-size: 0.9rem; }}
  </style>
</head>
<body>
  <header>
    <nav><a href="/">SimulLemoine.fr</a> — <a href="/blog.html">Tous les guides</a></nav>
  </header>
  <main class="article-container">
    <div class="article-meta">
      <span class="badge">{article["category"]}</span>
      <time datetime="{today.isoformat()}">{date_fr}</time>
      <span>· {article["read_time"]} de lecture</span>
    </div>
    <h1>{article["title"]}</h1>
    <div class="article-content">
      {article["html_body"]}
    </div>
    <div class="cta-box">
      <h3>Simulez votre projet gratuitement</h3>
      <p>Testez votre rendement net, votre fiscalité et votre cash-flow en 2 minutes.</p>
      <a href="https://simullemoine.fr" class="btn-primary">Lancer le simulateur →</a>
    </div>
  </main>
  <footer>
    <p>© {today.year} SimulLemoine — <a href="/">Accueil</a></p>
  </footer>
</body>
</html>"""

with open(article_path, "w", encoding="utf-8") as f:
    f.write(article_html)

# 4. Mettre à jour blog.html (insérer la nouvelle carte en tête de liste)
new_card = f"""<!-- ARTICLE:{slug} -->
<article class="blog-card">
  <span class="badge">{article["category"]}</span>
  <time datetime="{today.isoformat()}">{date_fr}</time>
  <h2><a href="/blog/{slug}.html">{article["title"]}</a></h2>
  <p>{article["excerpt"]}</p>
  <a href="/blog/{slug}.html" class="read-more">Lire l'article ({article["read_time"]}) →</a>
</article>
"""

if "<!-- ARTICLES_LIST -->" in blog_html:
    blog_html = blog_html.replace("<!-- ARTICLES_LIST -->", f"<!-- ARTICLES_LIST -->\n{new_card}", 1)
    with open("blog.html", "w", encoding="utf-8") as f:
        f.write(blog_html)

# 5. Mettre à jour sitemap.xml
if os.path.exists("sitemap.xml"):
    with open("sitemap.xml", "r", encoding="utf-8") as f:
        sitemap = f.read()
    new_url = f"""  <url>
    <loc>https://simullemoine.fr{slug}.html</loc>
    <lastmod>{today.isoformat()}</lastmod>
    <priority>0.7</priority>
  </url>\n"""
    sitemap = sitemap.replace("</urlset>", f"{new_url}</urlset>")
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap)

print(f"Article généré : {article_path}")
