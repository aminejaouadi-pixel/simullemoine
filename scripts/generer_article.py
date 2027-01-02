import os, json, re, datetime, glob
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
# --- RÉCUPÉRATION DES VRAIES RECHERCHES GOOGLE FR (GOOGLE AUTOCOMPLETE) ---
import urllib.parse, urllib.request, random

pistes_google = [
    "assurance pret immobilier ",
    "assurance emprunteur ",
    "loi lemoine ",
    "assurance pret auto entrepreneur ",
    "assurance pret profession liberale ",
    "changer assurance pret ",
    "delegation assurance pret ",
    "quotite assurance pret ",
    "questionnaire sante assurance pret ",
    "refus assurance pret ",
    "taux assurance pret immobilier ",
    "resiliation assurance emprunteur ",
    "equivalence garantie assurance pret ",
    "assurance pret fumeur ",
    "assurance pret senior ",
    "assurance pret sci ",
    "assurance emprunteur comment ",
    "assurance pret immobilier pourquoi ",
    "assurance pret immobilier combien ",
    "assurance pret immobilier quand "
]

base_suggest = "https://" + "suggestqueries" + ".google.com" + "/complete/search?client=firefox&hl=fr&gl=fr&q="

suggestions_google = []

for amorce in random.sample(pistes_google, 3):
    try:
        q = urllib.parse.quote(amorce)
        req = urllib.request.Request(base_suggest + q, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if len(data) > 1:
                suggestions_google.extend(data[1][:5])
    except Exception:
        pass

suggestions_uniques = list(dict.fromkeys(suggestions_google))[:12]
suggestions_str = "\n".join(f"- {s}" for s in suggestions_uniques) if suggestions_uniques else "- Aucune suggestion récupérée"
print(f"Suggestions Google récupérées : {len(suggestions_uniques)}")

# Liste des anciens articles avec leurs URLs exactes pour le maillage sortant
liens_existants = []
for p in sorted(glob.glob("blog/*.html")):
    if os.path.basename(p) != "index.html":
        with open(p, "r", encoding="utf-8") as f:
            t_m = re.search(r'<h1[^>]*>(.*?)</h1>', f.read(), re.DOTALL)
        t_clean = re.sub(r'<[^>]+>', '', t_m.group(1)).strip() if t_m else os.path.basename(p)
        liens_existants.append(f"- {t_clean} -> /blog/{os.path.basename(p)}")
liens_existants_str = "\n".join(liens_existants) if liens_existants else "- Aucun article existant"


prompt = f"""Tu es un rédacteur spécialiste de l'assurance emprunteur en France.
Tu écris pour simullemoine.fr, un simulateur gratuit d'économies sur l'assurance de prêt immobilier (loi Lemoine).
Lecteurs : primo-accédants, salariés et surtout indépendants. Nous sommes le {date_fr}.

Articles déjà publiés (ne pas répéter ces sujets) :
{existing_str}
Recherches réelles les plus tapées sur Google en France en ce moment (inspire-toi en priorité d'une de ces recherches si elle n'a pas encore été traitée) :
{suggestions_str}

Maillage interne obligatoire dans le texte :
Insère naturellement 2 liens internes (<a href="/blog/...">ancre descriptive</a>) au milieu des paragraphes de ton article en choisissant uniquement parmi les URLs existantes ci-dessous (n'invente jamais d'URL) :
{liens_existants_str}


Choisis UN sujet précis portant UNIQUEMENT sur l'assurance de prêt immobilier. Réponds à la question dès
l'introduction, utilise des intertitres proches des questions des lecteurs et un style clair et concret.

Fiabilité :
- N'écris une loi, un seuil, un délai, une amende ou un numéro d'article que si tu en es certain ; sinon, ne l'écris pas.
- Précise les conditions exactes (inférieur ou égal, par personne, encours cumulé, personne physique ou morale).
- N'invente aucun chiffre de marché, témoignage, partenaire ou jurisprudence.
- Présente les exemples chiffrés comme des hypothèses et vérifie les calculs, les âges et les dates.
- Ne promets aucune économie et ne donne pas de conseil personnalisé.
- Place une réponse directe en 2 phrases courtes juste sous chaque titre <h2> et limite tes tableaux comparatifs à 3 colonnes maximum pour viser la Position Zéro Google.
- Pour vérifier, renvoie le lecteur vers service-public.gouv.fr ou legifrance.gouv.fr, sans inventer d'adresse de page.
- Si une nouveauté réglementaire officielle existe pour {today.year} sur service-public.gouv.fr ou legifrance.gouv.fr, traite-la en priorité ; sinon, choisis un sujet classique sans inventer de nouveauté.

Avant d'enregistrer, relis tout l'article : corrige les erreurs, les contradictions et les fautes,
et supprime toute affirmation douteuse.

Enregistre l'article avec l'outil publier_article, en respectant ces indications :
{{
  "slug": "titre-en-minuscules-sans-accents-avec-tirets-{today.year}",
  "title": "Titre optimisé SEO (max 65 caractères)",
  "meta_description": "Meta description de 150-155 caractères avec le mot-clé principal",
  "category": "Loi Lemoine | Garanties | Démarches | Coût",
  "read_time": "6 min",
  "excerpt": "Résumé en 2 phrases pour la carte blog (max 180 caractères)",
  "html_body": "Article complet en HTML sémantique (<h2>, <h3>, <p>, <ul>, <li>, <table>, <strong>), environ 900-1200 mots, avec exemples chiffrés, tableaux comparatifs et 1-2 liens naturels vers https://simullemoine.fr"
}}"""

# Réponse structurée : l'API renvoie directement un dictionnaire, sans JSON à décoder
champs = ["slug", "title", "meta_description", "category", "read_time", "excerpt", "html_body"]

msg = client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=8000,
    tools=[
        {
            "name": "publier_article",
            "description": "Enregistre l'article à publier.",
            "input_schema": {
                "type": "object",
                "properties": {c: {"type": "string"} for c in champs},
                "required": champs,
            },
        },
        {
            "type": "web_search_20250305",
            "name": "web_search",
            "max_uses": 2,
            "allowed_domains": ["service-public.gouv.fr", "legifrance.gouv.fr"]
        }
    ],
    tool_choice={"type": "auto"},
    messages=[{"role": "user", "content": prompt}]
)

if msg.stop_reason == "max_tokens":
    raise SystemExit("Article trop long, rien n'a été publié.")

article = next(bloc.input for bloc in msg.content if bloc.type == "tool_use")

manquants = [c for c in champs if not article.get(c)]
if manquants:
    raise SystemExit(f"Champs manquants, rien n'a été publié : {manquants}")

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
  <link rel="canonical" href="https://simullemoine.fr/blog/{slug}.html">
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
      <h3>Estimez vos économies gratuitement</h3>
      <p>Calculez en 30 secondes ce que vous pourriez économiser sur votre assurance de prêt.</p>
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

# 5. Reconstruire entièrement sitemap.xml à partir des fichiers présents
base = "https://simullemoine.fr"
urls = [f"  <url>\n    <loc>{base}/</loc>\n  </url>",
        f"  <url>\n    <loc>{base}/blog</loc>\n  </url>"]

for path in sorted(glob.glob("blog/*.html")):
    name = os.path.basename(path)
    if name == "index.html":
        continue
    with open(path, "r", encoding="utf-8") as f:
        found = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', f.read())
    lastmod = f"\n    <lastmod>{found.group(1)}</lastmod>" if found else ""
    urls.append(f"  <url>\n    <loc>{base}/blog/{name}</loc>{lastmod}\n  </url>")

with open("sitemap.xml", "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(urls) + "\n</urlset>\n")

print(f"Article généré : {article_path}")

# --- AJOUT : RELECTURE ET MAILLAGE INTERNE SUR 3 ANCIENS ARTICLES ---
import random

anciens_articles = [
    p for p in sorted(glob.glob("blog/*.html"))
    if os.path.basename(p) not in ("index.html", f"{slug}.html")
]

if anciens_articles:
    catalogue_liens = []
    for p in anciens_articles:
        with open(p, "r", encoding="utf-8") as f:
            t_match = re.search(r'<h1[^>]*>(.*?)</h1>', f.read(), re.DOTALL)
        titre_art = re.sub(r'<[^>]+>', '', t_match.group(1)).strip() if t_match else os.path.basename(p)
        catalogue_liens.append(f"- {titre_art} : /blog/{os.path.basename(p)}")

    liste_urls = f"- {article['title']} : /blog/{slug}.html\n" + "\n".join(catalogue_liens)
    mots_nouveau = set(re.findall(r'\w{5,}', article['title'].lower()))
    anciens_tries = sorted(
        anciens_articles,
        key=lambda p: len(mots_nouveau & set(re.findall(r'\w{5,}', os.path.basename(p).lower()))),
        reverse=True
    )
    articles_choisis = anciens_tries[:3]






    for old_path in articles_choisis:
        with open(old_path, "r", encoding="utf-8") as f:
            old_html = f.read()

        match_body = re.search(r'(<div class="article-content">)(.*?)(</div>\s*<div class="cta-box">)', old_html, re.DOTALL)
        if not match_body:
            continue

        corps_actuel = match_body.group(2)

        prompt_relecture = (
            "Tu es un correcteur SEO strict. Voici le contenu HTML d'un ancien article de blog (uniquement l'intérieur de <div class=\"article-content\">).\n\n"
            "RÈGLES ABSOLUES À RESPECTER :\n"
            "1. NE REFORMULE AUCUNE PHRASE et ne change pas le style ni la structure HTML (<h2>, <h3>, <p>, <ul>, <table>).\n"
            "2. Corrige uniquement les éventuelles fautes d'orthographe, de grammaire ou de frappe.\n"
            f"3. Ajoute 1 lien interne (<a href=\"/blog/{slug}.html\">ancre naturelle</a>) vers notre tout nouvel article \"{article['title']}\" en t'appuyant sur des mots déjà présents dans le texte (ou en ajoutant une très courte incise naturelle de quelques mots si nécessaire). Si pertinent et qu'il y a moins de 3 liens internes dans l'article, tu peux ajouter 1 autre lien depuis la liste ci-dessous.\n"
            f"4. N'invente aucune URL. Utilise uniquement celles de cette liste :\n{liste_urls}\n"
            "5. Renvoie UNIQUEMENT le code HTML corrigé (sans balise markdown ni commentaire).\n\n"
            f"Contenu HTML à corriger et mailler :\n{corps_actuel}"
        )

        rep_haiku = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=4500,
            messages=[{"role": "user", "content": prompt_relecture}]
        )

        nouveau_corps = rep_haiku.content[0].text.strip()
        nouveau_corps = re.sub(r'^```html\s*|\s*```$', '', nouveau_corps)

        if len(nouveau_corps) > len(corps_actuel) * 0.85:
            updated_html = old_html[:match_body.start(2)] + "\n" + nouveau_corps + "\n    " + old_html[match_body.end(2):]
            with open(old_path, "w", encoding="utf-8") as f:
                f.write(updated_html)
            print(f"Ancien article relu et maillé : {old_path}")

# --- AJOUT 2 : DONNÉES STRUCTURÉES GOOGLE, SOMMAIRE ET "À LIRE AUSSI" (0 CRÉDIT API) ---
with open(article_path, "r", encoding="utf-8") as f:
    page_html = f.read()

# 1. Données structurées JSON-LD pour Google
schema_json = json.dumps({
    "@context": "https://schema.org",
    "@type": "Article",
    "headline": article["title"],
    "description": article["meta_description"],
    "datePublished": today.isoformat(),
    "dateModified": today.isoformat(),
    "author": {"@type": "Organization", "name": "SimulLemoine", "url": "https://simullemoine.fr"},
    "publisher": {"@type": "Organization", "name": "SimulLemoine", "url": "https://simullemoine.fr"},
    "mainEntityOfPage": f"https://simullemoine.fr{slug}.html"
}, ensure_ascii=False)

schema_tag = f'  <script type="application/ld+json">{schema_json}</script>\n</head>'
page_html = page_html.replace("</head>", schema_tag, 1)

# 2. Sommaire cliquable automatique à partir des balises <h2>
h2_matches = list(re.finditer(r'<h2([^>]*)>(.*?)</h2>', page_html, re.DOTALL))
if len(h2_matches) >= 2:
    liens_sommaire = []
    for idx, m in enumerate(h2_matches, 1):
        titre_h2 = re.sub(r'<[^>]+>', '', m.group(2)).strip()
        ancre = f"section-{idx}"
        ancien_h2 = m.group(0)
        nouveau_h2 = f'<h2 id="{ancre}"{m.group(1)}>{m.group(2)}</h2>'
        page_html = page_html.replace(ancien_h2, nouveau_h2, 1)
        liens_sommaire.append(f'      <li><a href="#{ancre}" style="color:#0f766e;text-decoration:none;">{titre_h2}</a></li>')

    bloc_sommaire = (
        '    <nav class="toc-box" style="background:#f1f5f9;border-left:4px solid #0f766e;padding:16px 20px;margin:24px 0;border-radius:8px;">\n'
        '      <strong style="display:block;margin-bottom:8px;color:#0f172a;">Sommaire de l\'article</strong>\n'
        '      <ul style="margin:0;padding-left:20px;line-height:1.8;">\n'
        + "\n".join(liens_sommaire) +
        '\n      </ul>\n    </nav>\n'
    )
    page_html = page_html.replace('<div class="article-content">', f'{bloc_sommaire}    <div class="article-content">', 1)

# 3. Encadré "À lire aussi" en bas de l'article
autres_guides = [
    p for p in sorted(glob.glob("blog/*.html"))
    if os.path.basename(p) not in ("index.html", f"{slug}.html")
]

if autres_guides:
    selection_guides = random.sample(autres_guides, min(3, len(autres_guides)))
    items_guides = []
    for g_path in selection_guides:
        with open(g_path, "r", encoding="utf-8") as f:
            t_m = re.search(r'<h1[^>]*>(.*?)</h1>', f.read(), re.DOTALL)
        g_titre = re.sub(r'<[^>]+>', '', t_m.group(1)).strip() if t_m else os.path.basename(g_path)
        items_guides.append(f'        <li style="margin-bottom:8px;"><a href="/blog/{os.path.basename(g_path)}" style="color:#0f766e;font-weight:500;">{g_titre}</a></li>')

    bloc_lire_aussi = (
        '    <section class="related-articles" style="margin-top:32px;padding-top:24px;border-top:1px solid #e2e8f0;">\n'
        '      <h3 style="margin-top:0;color:#0f172a;">À lire aussi sur SimulLemoine</h3>\n'
        '      <ul style="padding-left:20px;">\n'
        + "\n".join(items_guides) +
        '\n      </ul>\n    </section>\n'
    )
    page_html = page_html.replace('  </main>', f'{bloc_lire_aussi}  </main>', 1)

with open(article_path, "w", encoding="utf-8") as f:
    f.write(page_html)

print("Optimisations SEO (JSON-LD, Sommaire, À lire aussi) ajoutées !")
# --- AJOUT 3 : SCHEMA BREADCRUMB GOOGLE (INVISIBLE, 0 CHANGEMENT DESIGN) ---
with open(article_path, "r", encoding="utf-8") as f:
    html_fil = f.read()

breadcrumb_schema = json.dumps({
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": "https://simullemoine.fr"},
        {"@type": "ListItem", "position": 2, "name": "Guides", "item": "https://simullemoine.fr"},
        {"@type": "ListItem", "position": 3, "name": article["title"], "item": f"https://simullemoine.fr/blog/{slug}.html"}
    ]
}, ensure_ascii=False)

breadcrumb_tag = f'  <script type="application/ld+json">{breadcrumb_schema}</script>\n</head>'
html_fil = html_fil.replace("</head>", breadcrumb_tag, 1)

with open(article_path, "w", encoding="utf-8") as f:
    f.write(html_fil)

print("Schema Breadcrumb Google ajouté (design inchangé) !")
# --- AJOUT 4 : DATE LASTMOD DYNAMIQUE, SITEMAP À JOUR, RSS.XML ET INDEXNOW (0 CRÉDIT API) ---
import urllib.request

site_root = "https://simullemoine.fr"
blog_root = site_root + "/blog/"

# 1. Mettre à jour la date de modification invisible sur les 3 anciens articles relus
if 'articles_choisis' in locals() and articles_choisis:
    for old_p in articles_choisis:
        with open(old_p, "r", encoding="utf-8") as f:
            c_old = f.read()
        meta_mod = f'<meta name="last-modified" content="{today.isoformat()}">'
        if 'name="last-modified"' in c_old:
            c_old = re.sub(r'<meta name="last-modified" content="[^"]*">', meta_mod, c_old)
        else:
            c_old = c_old.replace("</head>", f"  {meta_mod}\n</head>", 1)
        with open(old_p, "w", encoding="utf-8") as f:
            f.write(c_old)

# 2. Reconstruire sitemap.xml en prenant la date la plus récente (last-modified ou datetime)
urls_finales = [
    f"  <url>\n    <loc>{site_root}/</loc>\n  </url>",
    f"  <url>\n    <loc>{site_root}/blog.html</loc>\n  </url>"
]
items_rss = []

for path in sorted(glob.glob("blog/*.html"), reverse=True):
    name = os.path.basename(path)
    if name == "index.html":
        continue
    with open(path, "r", encoding="utf-8") as f:
        html_p = f.read()

    mod_match = re.search(r'<meta name="last-modified" content="(\d{4}-\d{2}-\d{2})"', html_p)
    pub_match = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', html_p)
    date_maj = mod_match.group(1) if mod_match else (pub_match.group(1) if pub_match else "")
    lastmod_xml = f"\n    <lastmod>{date_maj}</lastmod>" if date_maj else ""
    article_url = blog_root + name
    urls_finales.append(f"  <url>\n    <loc>{article_url}</loc>{lastmod_xml}\n  </url>")

    # Préparer les 15 derniers articles pour le flux RSS
    if len(items_rss) < 15:
        t_rss = re.search(r'<h1[^>]*>(.*?)</h1>', html_p, re.DOTALL)
        d_rss = re.search(r'<meta name="description" content="([^"]*)"', html_p)
        titre_clean = re.sub(r'<[^>]+>', '', t_rss.group(1)).strip() if t_rss else name
        desc_clean = d_rss.group(1) if d_rss else ""
        items_rss.append(
            f"    <item>\n"
            f"      <title><![CDATA[{titre_clean}]]></title>\n"
            f"      <link>{article_url}</link>\n"
            f"      <guid>{article_url}</guid>\n"
            f"      <description><![CDATA[{desc_clean}]]></description>\n"
            f"    </item>"
        )

with open("sitemap.xml", "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(urls_finales) + "\n</urlset>\n")

# 3. Générer le flux rss.xml à la racine du site
with open("rss.xml", "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0">\n  <channel>\n'
            '    <title>SimulLemoine — Guides Loi Lemoine &amp; Assurance Prêt</title>\n'
            f'    <link>{site_root}</link>\n'
            '    <description>Conseils et guides pratiques pour économiser sur votre assurance emprunteur.</description>\n'
            '    <language>fr-fr</language>\n'
            + "\n".join(items_rss) +
            '\n  </channel>\n</rss>\n')

# 4. Notifier instantanément Bing, DuckDuckGo et ChatGPT Search via IndexNow
try:
    indexnow_key = "8f4e2a1c9b7d4e6f8a3c1d5e9b2a7f4c"
    urls_a_indexer = [f"{blog_root}{slug}.html", f"{site_root}/blog.html"]
    if 'articles_choisis' in locals() and articles_choisis:
        urls_a_indexer.extend([f"{blog_root}{os.path.basename(p)}" for p in articles_choisis])

    payload = json.dumps({
        "host": "simullemoine.fr",
        "key": indexnow_key,
        "keyLocation": f"{site_root}/{indexnow_key}.txt",
        "urlList": urls_a_indexer
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://indexnow.org",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"}
    )
    urllib.request.urlopen(req, timeout=10)
    print("IndexNow notifié avec succès (Bing / ChatGPT / DuckDuckGo) !")
except Exception as e:
    print(f"Notification IndexNow ignorée : {e}")





    
