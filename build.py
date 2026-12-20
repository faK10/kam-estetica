#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genera el sitio estático de KAM en dist/.

Uso:
    python3 build.py            # versión de producción (kamestetica.com)
    PREVIEW=1 python3 build.py  # versión de prueba: noindex y robots bloqueado
"""
import html
import json
import os
import shutil
from datetime import date

from site_data import (BIZ, CATEGORIES, FAQ_EXTRA, FAQ_HOME, LEAD_EMAIL,
                       PRODUCT_LINES, REVIEWS, SITE_URL)

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
STATIC = os.path.join(ROOT, "static")
PREVIEW = os.environ.get("PREVIEW") == "1"

# Logo: versión prolija del actual (tools/logos.py, versión 1 elegida).
LOGO = "v1"
LOGO_W, LOGO_H = 522, 144


# Medición (los mismos IDs que usaba el WordPress)
GOOGLE_TAG = "GT-PHRCT9W"      # Google tag: envía a GA4 G-CVCFV9SKK3 y Google Ads
GOOGLE_ADS = "AW-854139684"
META_PIXEL = "591008942757355"  # dataset "Kam 2023", cuenta publicitaria 1236423500062564


def tracking_tags():
    """GA4 + Google Ads + Meta Pixel. No se cargan en la versión de prueba."""
    if PREVIEW:
        return ""
    return f"""<script async src="https://www.googletagmanager.com/gtag/js?id={GOOGLE_TAG}"></script>
<script>
window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}
gtag("js",new Date());gtag("config","{GOOGLE_TAG}");gtag("config","{GOOGLE_ADS}");
!function(f,b,e,v,n,t,s){{if(f.fbq)return;n=f.fbq=function(){{n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)}};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version="2.0";n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}}(window,document,"script","https://connect.facebook.net/en_US/fbevents.js");
fbq("init","{META_PIXEL}");fbq("track","PageView");
</script>"""
TODAY = date.today().isoformat()
def _asset_version():
    import hashlib
    h = hashlib.sha1()
    for f in ("css/site.css", "js/site.js"):
        with open(os.path.join(STATIC, f), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:10]


VERSION = _asset_version()

e = html.escape


def wa_link(text="Hola, quiero consultar por un turno en KAM."):
    from urllib.parse import quote
    return f"https://wa.me/{BIZ['wa']}?text={quote(text)}"


def img(r, name, alt, sizes="100vw", cls="", eager=False, w=1600, h=None):
    """<img> responsive con las dos variantes generadas (800 y 1600)."""
    loading = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    dims = f' width="{w}" height="{h}"' if h else ""
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="{r}img/{name}-1600.webp" '
            f'srcset="{r}img/{name}-800.webp 800w, {r}img/{name}-1600.webp 1600w" '
            f'sizes="{sizes}" alt="{e(alt)}" {loading}{dims}>')


# ---------------------------------------------------------------- JSON-LD

def ld_business(full=True):
    data = {
        "@type": ["BeautySalon", "HealthAndBeautyBusiness"],
        "@id": f"{SITE_URL}/#kam",
        "name": BIZ["name"],
        "alternateName": ["KAM Estética", "Kam Estética Recoleta", "KAM Centro de estética integral"],
        "url": f"{SITE_URL}/",
    }
    if not full:
        return data
    data.update({
        "description": "Centro de estética en Recoleta, CABA. Tratamientos faciales, corporales con aparatología y masajes. Primera consulta sin cargo.",
        "image": f"{SITE_URL}/img/og.jpg",
        "logo": f"{SITE_URL}/img/logo-kam.png",
        "telephone": BIZ["phone_tel"],
        "email": BIZ["email"],
        "address": {
            "@type": "PostalAddress",
            "streetAddress": BIZ["street"],
            "addressLocality": "Recoleta, Ciudad Autónoma de Buenos Aires",
            "addressRegion": "CABA",
            "postalCode": BIZ["postal"],
            "addressCountry": "AR",
        },
        "geo": {"@type": "GeoCoordinates", "latitude": BIZ["lat"], "longitude": BIZ["lng"]},
        "hasMap": BIZ["maps"],
        "openingHoursSpecification": [{
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            "opens": "10:00", "closes": "19:00",
        }],
        "areaServed": [
            {"@type": "Place", "name": n} for n in
            ["Recoleta", "Barrio Norte", "Palermo", "Retiro", "Balvanera", "Ciudad Autónoma de Buenos Aires"]
        ],
        "sameAs": [BIZ["instagram"], BIZ["facebook"], BIZ["maps"]],
        "knowsAbout": [n for c in CATEGORIES for g in c["groups"] for (_, n, _) in g["items"]],
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": "Tratamientos",
            "itemListElement": [{
                "@type": "OfferCatalog",
                "name": c["name"],
                "url": f"{SITE_URL}/{c['slug']}/",
                "itemListElement": [
                    {"@type": "Offer", "itemOffered": {"@type": "Service", "name": n, "description": d}}
                    for g in c["groups"] for (_, n, d) in g["items"]
                ],
            } for c in CATEGORIES],
        },
        "potentialAction": {
            "@type": "ReserveAction",
            "target": f"{SITE_URL}/#turno",
            "name": "Pedir turno",
        },
    })
    return data


def ld_faq(items):
    return {
        "@type": "FAQPage",
        "mainEntity": [{
            "@type": "Question", "name": q,
            "acceptedAnswer": {"@type": "Answer", "text": a},
        } for q, a in items],
    }


def ld_breadcrumb(name, slug):
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{SITE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": name, "item": f"{SITE_URL}/{slug}/"},
        ],
    }


def ld_services(cat):
    return {
        "@type": "ItemList",
        "name": f"{cat['h1']} en KAM Estética Recoleta",
        "itemListElement": [{
            "@type": "ListItem", "position": i + 1,
            "item": {
                "@type": "Service", "name": n, "description": d,
                "serviceType": cat["name"],
                "url": f"{SITE_URL}/{cat['slug']}/#{s}",
                "provider": {"@id": f"{SITE_URL}/#kam"},
                "areaServed": "Recoleta, Ciudad Autónoma de Buenos Aires",
            },
        } for i, (s, n, d) in enumerate(
            [it for g in cat["groups"] for it in g["items"]])],
    }


def ld_script(graph):
    payload = {"@context": "https://schema.org", "@graph": graph}
    return ('<script type="application/ld+json">'
            + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            + "</script>")


# ---------------------------------------------------------------- partes

def head(r, title, desc, path, graph, og_img="og.jpg"):
    canonical = f"{SITE_URL}/{path}"
    robots = ('<meta name="robots" content="noindex, nofollow">' if PREVIEW
              else '<meta name="robots" content="index, follow, max-image-preview:large">')
    return f"""<!DOCTYPE html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}
<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#0d0d0d">
<meta name="geo.region" content="AR-C">
<meta name="geo.placename" content="Recoleta, Buenos Aires">
<meta name="geo.position" content="{BIZ['lat']};{BIZ['lng']}">
<meta name="ICBM" content="{BIZ['lat']}, {BIZ['lng']}">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_AR">
<meta property="og:site_name" content="KAM Estética Recoleta">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE_URL}/img/{og_img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{r}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{r}img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600&family=Jost:wght@400;500&display=swap">
<link rel="stylesheet" href="{r}css/site.css?v={VERSION}">
{ld_script(graph)}
{tracking_tags()}
</head>"""


def header(r, active=""):
    links = "".join(
        f'<li><a href="{r}{c["slug"]}/"{" aria-current=page" if active == c["key"] else ""}>{c["nav"]}</a></li>'
        for c in CATEGORIES)
    home_anchor = "" if active == "home" else r
    return f"""
<a class="skip" href="#main">Saltar al contenido</a>
<header class="site-header" data-header>
  <div class="wrap header-inner">
    <a class="brand" href="{r}" aria-label="KAM Estética Recoleta, inicio">
      <img class="logo-dark" src="{r}img/logo-{LOGO}.svg" alt="KAM Recoleta" width="{LOGO_W}" height="{LOGO_H}">
      <img class="logo-light" src="{r}img/logo-{LOGO}-light.svg" alt="" width="{LOGO_W}" height="{LOGO_H}" aria-hidden="true">
    </a>
    <nav class="nav" aria-label="Principal">
      <ul>
        {links}
        <li><a href="{home_anchor}#opiniones">Opiniones</a></li>
        <li><a href="{r}preguntas-frecuentes/"{" aria-current=page" if active == "faq" else ""}>Preguntas</a></li>
        <li><a href="#contacto">Cómo llegar</a></li>
      </ul>
    </nav>
    <a class="btn btn-sm header-cta" href="#turno">Pedir turno</a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu" data-menu-btn>
      <span class="sr">Menú</span><span class="menu-lines" aria-hidden="true"></span>
    </button>
  </div>
  <div class="mobile-menu" id="menu" hidden data-menu>
    <ul>
      <li><a href="{r}">Inicio</a></li>
      {links}
      <li><a href="{home_anchor}#opiniones">Opiniones</a></li>
      <li><a href="{r}preguntas-frecuentes/">Preguntas frecuentes</a></li>
      <li><a href="#contacto">Cómo llegar</a></li>
    </ul>
    <a class="btn" href="#turno">Pedir turno</a>
    <p class="mobile-menu-meta">{BIZ['street']}, Recoleta<br>{BIZ['hours_text']}</p>
  </div>
</header>"""


def treatment_options():
    out = ['<option value="">Elegí un tratamiento</option>',
           '<option value="consulta">No sé todavía, quiero la consulta sin cargo</option>']
    for c in CATEGORIES:
        opts = "".join(
            f'<option value="{s}">{e(n)}</option>'
            for g in c["groups"] for (s, n, _) in g["items"])
        out.append(f'<optgroup label="{e(c["name"])}">{opts}</optgroup>')
    return "".join(out)


def turno(r):
    days = [("lun", "Lunes"), ("mar", "Martes"), ("mie", "Miércoles"), ("jue", "Jueves"), ("vie", "Viernes")]
    day_chips = "".join(
        f'<label class="chip"><input type="checkbox" name="dias" value="{n}"><span>{n[:3]}</span></label>'
        for _, n in days)
    slots = [("Mañana", "10 a 13 h"), ("Mediodía", "13 a 16 h"), ("Tarde", "16 a 19 h"), ("Cualquiera", "me adapto")]
    slot_chips = "".join(
        f'<label class="chip chip-wide"><input type="radio" name="franja" value="{a} ({b})"{" checked" if a == "Cualquiera" else ""}><span>{a}<small>{b}</small></span></label>'
        for a, b in slots)
    return f"""
<section class="turno" id="turno" aria-labelledby="turno-title">
  <div class="wrap turno-grid">
    <div class="turno-intro">
      <p class="eyebrow">Turnos</p>
      <h2 id="turno-title" class="display">Pedí tu turno<em> en dos minutos.</em></h2>
      <p>Completá el formulario y te escribimos por WhatsApp para confirmar el día y la hora. Si no sabés qué tratamiento elegir, pedí la consulta sin cargo.</p>
      <ul class="turno-facts">
        <li><span>Horario</span>{BIZ['hours_text']}</li>
        <li><span>Teléfono</span><a href="tel:{BIZ['phone_tel']}">{BIZ['phone_display']}</a></li>
        <li><span>Chat</span><a href="{wa_link()}" target="_blank" rel="noopener">Escribinos por WhatsApp</a></li>
      </ul>
    </div>
    <form class="form" data-turno-form novalidate>
      <div class="field">
        <label for="f-nombre">Nombre y apellido</label>
        <input id="f-nombre" name="nombre" type="text" autocomplete="name" required maxlength="80">
      </div>
      <div class="field-row">
        <div class="field">
          <label for="f-tel">Celular / WhatsApp</label>
          <input id="f-tel" name="telefono" type="tel" autocomplete="tel" inputmode="tel" required maxlength="30" placeholder="11 2345 6789">
        </div>
        <div class="field">
          <label for="f-email">Email <small>(opcional)</small></label>
          <input id="f-email" name="email" type="email" autocomplete="email" maxlength="120">
        </div>
      </div>
      <div class="field">
        <label for="f-trat">Tratamiento</label>
        <select id="f-trat" name="tratamiento" required>{treatment_options()}</select>
      </div>
      <fieldset class="field">
        <legend>¿Qué días te quedan mejor?</legend>
        <div class="chips">{day_chips}</div>
      </fieldset>
      <fieldset class="field">
        <legend>¿En qué horario?</legend>
        <div class="chips">{slot_chips}</div>
      </fieldset>
      <fieldset class="field">
        <legend>¿Es tu primera vez en KAM?</legend>
        <div class="chips">
          <label class="chip"><input type="radio" name="primera_vez" value="Sí" checked><span>Sí</span></label>
          <label class="chip"><input type="radio" name="primera_vez" value="No"><span>Ya vine</span></label>
        </div>
      </fieldset>
      <div class="field">
        <label for="f-msg">¿Algo que quieras contarnos? <small>(opcional)</small></label>
        <textarea id="f-msg" name="mensaje" rows="3" maxlength="800"></textarea>
      </div>
      <div class="hp" aria-hidden="true">
        <label for="f-empresa">No completar</label>
        <input id="f-empresa" name="empresa" type="text" tabindex="-1" autocomplete="off">
      </div>
      <button class="btn btn-light btn-block" type="submit" data-submit>Enviar pedido de turno</button>
      <p class="form-note">Usamos tus datos solo para coordinar el turno.</p>
      <p class="form-status" role="status" aria-live="polite" data-status></p>
    </form>
    <div class="form-done" hidden data-done tabindex="-1">
      <p class="eyebrow">Recibido</p>
      <h3 class="display" data-done-title>Gracias.</h3>
      <p>Te escribimos por WhatsApp para confirmar día y horario. Si preferís, podés mandarnos el pedido ahora mismo:</p>
      <a class="btn btn-light" href="#" target="_blank" rel="noopener" data-done-wa>Enviar también por WhatsApp</a>
    </div>
  </div>
</section>"""


def contacto(r):
    return f"""
<section class="contacto" id="contacto" aria-labelledby="contacto-title">
  <div class="wrap contacto-grid">
    <div>
      <p class="eyebrow">Cómo llegar</p>
      <h2 id="contacto-title" class="display">Av. Santa Fe 1984,<em> Recoleta.</em></h2>
      <dl class="datos">
        <div><dt>Dirección</dt><dd>{BIZ['street']}, {BIZ['between']}. {BIZ['city']}.</dd></div>
        <div><dt>Subte</dt><dd>Línea D, estación Callao, a dos cuadras.</dd></div>
        <div><dt>Horario</dt><dd>{BIZ['hours_text']}. Sábados y domingos, cerrado.</dd></div>
        <div><dt>Teléfono</dt><dd><a href="tel:{BIZ['phone_tel']}">{BIZ['phone_display']}</a> · <a href="{wa_link()}" target="_blank" rel="noopener">WhatsApp</a></dd></div>
        <div><dt>Email</dt><dd><a href="mailto:{BIZ['email']}">{BIZ['email']}</a></dd></div>
        <div><dt>Redes</dt><dd><a href="{BIZ['instagram']}" target="_blank" rel="noopener">Instagram {BIZ['instagram_handle']}</a> · <a href="{BIZ['facebook']}" target="_blank" rel="noopener">Facebook</a></dd></div>
      </dl>
      <a class="link-arrow" href="{BIZ['maps_dir']}" target="_blank" rel="noopener">Abrir en Google Maps</a>
    </div>
    <div class="map" data-map>
      <button class="map-load" type="button" data-map-load data-src="https://www.google.com/maps?q=Kam+Est%C3%A9tica+Recoleta,+Av.+Santa+Fe+1984,+CABA&z=16&output=embed">
        <span class="map-pin" aria-hidden="true"></span>
        <span>Ver el mapa</span>
        <small>Av. Santa Fe 1984 · entre Riobamba y Ayacucho</small>
      </button>
    </div>
  </div>
</section>"""


def footer(r):
    cats = "".join(f'<li><a href="{r}{c["slug"]}/">{c["h1"]}</a></li>' for c in CATEGORIES)
    preview_badge = '<div class="preview-badge">Versión de prueba</div>' if PREVIEW else ""
    return f"""
<footer class="site-footer">
  <div class="wrap footer-grid">
    <div class="footer-brand">
      <img src="{r}img/logo-{LOGO}-light.svg" alt="KAM Recoleta" width="{LOGO_W}" height="{LOGO_H}" loading="lazy">
      <p>Centro de estética integral en Recoleta, Buenos Aires.</p>
    </div>
    <nav aria-label="Tratamientos"><p class="footer-title">Tratamientos</p><ul>{cats}<li><a href="{r}preguntas-frecuentes/">Preguntas frecuentes</a></li></ul></nav>
    <div><p class="footer-title">Visitanos</p><p>{BIZ['street']}<br>Recoleta, CABA<br>{BIZ['hours_text']}</p></div>
    <div><p class="footer-title">Contacto</p><p><a href="tel:{BIZ['phone_tel']}">{BIZ['phone_display']}</a><br><a href="mailto:{BIZ['email']}">{BIZ['email']}</a><br><a href="{BIZ['instagram']}" target="_blank" rel="noopener">{BIZ['instagram_handle']}</a></p></div>
  </div>
  <div class="wrap footer-bottom">
    <p>© {date.today().year} KAM Estética Recoleta. Aparatología según normas ANMAT.</p>
    <p>Fotos: Unsplash y Pexels.</p>
  </div>
</footer>
<a class="wa-float" href="{wa_link()}" target="_blank" rel="noopener" aria-label="Escribinos por WhatsApp">
  <svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 3a13 13 0 0 0-11.2 19.6L3 29l6.6-1.7A13 13 0 1 0 16 3Zm0 23.6c-2 0-4-.5-5.6-1.5l-.4-.2-3.9 1 1-3.8-.3-.4A10.6 10.6 0 1 1 16 26.6Zm5.8-7.9c-.3-.2-1.9-.9-2.2-1-.3-.1-.5-.2-.7.2l-1 1.2c-.2.2-.4.2-.7.1a8.7 8.7 0 0 1-4.3-3.8c-.3-.6.3-.5.9-1.7.1-.2 0-.4 0-.6l-1-2.4c-.3-.6-.5-.5-.7-.5h-.6c-.2 0-.6.1-.9.4-.3.4-1.2 1.2-1.2 2.8s1.2 3.2 1.4 3.4c.2.2 2.4 3.6 5.7 5 2.1.9 2.9 1 4 .8.6-.1 1.9-.8 2.2-1.6.3-.8.3-1.4.2-1.6-.1-.1-.3-.2-.6-.3Z"/></svg>
</a>
<a class="turno-float" href="#turno" data-turno-float>
  <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/></svg>
  Pedir turno
</a>
{preview_badge}
<script>window.KAM={{root:"{r}",wa:"{BIZ['wa']}",lead:"{LEAD_EMAIL}"}};</script>
<script src="{r}js/site.js?v={VERSION}" defer></script>
</body>
</html>"""


def longevity(r, link_page):
    """Bloque estrella: Facial Longevity con exosomas V-Tech."""
    more = (f'<a class="btn btn-ghost-light" href="{r}tratamientos-faciales/#exosomas-v-tech">Ver el tratamiento</a>'
            if link_page else
            f'<a class="btn btn-ghost-light" href="{wa_link("Hola, quiero consultar por el Facial Longevity con exosomas V-Tech.")}" target="_blank" rel="noopener">Consultar por WhatsApp</a>')
    return f"""
  <section class="longevity" id="longevity" aria-labelledby="lon-title">
    <div class="wrap longevity-grid">
      <div class="longevity-text">
        <p class="eyebrow eyebrow-light"><span class="badge-premium">Premium</span> Facial Longevity</p>
        <h2 id="lon-title" class="display">La nueva era de la<em> regeneración celular.</em></h2>
        <p class="lon-lead">Desde 2025 trabajamos con exosomas V-Tech, una línea italiana premium de exosomas sintetizados en laboratorio. Fuimos pioneros en traer la longevidad a la estética, y es lo que viene.</p>
        <p>Los exosomas son vesículas diminutas, como pequeñas burbujas, que llevan señales a las células de la dermis para estimular su regeneración. Por eso nunca los aplicamos sobre una piel sin preparar: un activo de este nivel sobre una piel sucia no tiene sentido.</p>
        <ol class="lon-steps">
          <li><span>1</span><div><strong>Limpieza profunda</strong>Siempre primero. La piel tiene que estar limpia, sana y tratada.</div></li>
          <li><span>2</span><div><strong>Exosomas V-Tech con Dermapen</strong>Microneedling para que el activo llegue a la dermis.</div></li>
          <li><span>3</span><div><strong>NAD+, NMN y péptidos</strong>Los activos de longevidad que hoy se buscan en todo el mundo, incorporados a nuestros protocolos.</div></li>
        </ol>
        <div class="hero-actions">
          <a class="btn btn-light" href="#turno" data-t="exosomas-v-tech">Pedir turno Longevity</a>
          {more}
        </div>
      </div>
      <div class="longevity-media">
        {img(r, 'serum', 'Aplicación de un sérum con gotero sobre el rostro', sizes='(min-width: 900px) 40vw, 100vw')}
      </div>
    </div>
  </section>"""


def faq_list(items):
    return "".join(
        f'<details class="faq-item"><summary><span>{e(q)}</span></summary><p>{e(a)}</p></details>'
        for q, a in items)


def stars():
    return '<span class="stars" aria-hidden="true">★★★★★</span>'


# ---------------------------------------------------------------- páginas

def page_home():
    r = ""
    marquee_items = [n for c in CATEGORIES for g in c["groups"] for (_, n, _) in g["items"]][:18]
    marquee = "".join(f"<li>{e(n)}</li>" for n in marquee_items)
    areas = "".join(f"""
      <li class="area">
        <a href="{c['slug']}/" class="area-link">
          <span class="area-num">{c['num']}</span>
          <span class="area-name display">{c['name']}</span>
          <span class="area-text">{c['summary']}</span>
          <span class="area-arrow" aria-hidden="true">→</span>
          <span class="area-img">{img(r, c['img'], c['img_alt'], sizes='(min-width: 900px) 360px, 100vw')}</span>
        </a>
      </li>""" for c in CATEGORIES)
    reviews = "".join(f"""
        <figure class="review">
          {stars()}
          <blockquote><p>{e(t)}</p></blockquote>
          <figcaption>{e(n)} <span>· {e(w)} en Google</span></figcaption>
        </figure>""" for n, w, t in REVIEWS)
    lines_html = "".join(f"""
          <div class="pl-row">
            <dt>{e(t)}</dt>
            <dd><ul class="brands">{"".join(f'<li class="more">{e(b)}</li>' if b.startswith("y ") else f"<li>{e(b)}</li>" for b in bs)}</ul><p>{e(d)}</p></dd>
          </div>""" for t, bs, d in PRODUCT_LINES)
    total = sum(len(g["items"]) for c in CATEGORIES for g in c["groups"])
    novedades = [
        ("tratamientos-faciales", "facial-k-beauty-pdrn", "Facial K-Beauty con PDRN", "PDRN Cristal y Bioserum con NAD/NMN y polipéptidos. Efecto glass skin."),
        ("tratamiento-relax", "ritual-masaje-facial-coreano", "Ritual de masaje facial coreano", "Drenaje, relajación profunda y efecto lifting, con PDRN y exosomas."),
        ("tratamientos-corporales", "cuidado-de-manos", "Cuidado de manos con PDRN", "Varios pasos con radiofrecuencia y los nuevos PDRN."),
    ]
    nov_html = "".join(f"""
          <li><a href="{pg}/#{a}"><span class="nov-name">{n}</span><span class="nov-text">{t}</span><span class="nov-arrow" aria-hidden="true">→</span></a></li>""" for pg, a, n, t in novedades)

    graph = [ld_business(), {
        "@type": "WebSite", "@id": f"{SITE_URL}/#web", "url": f"{SITE_URL}/",
        "name": "KAM Estética Recoleta", "inLanguage": "es-AR",
        "publisher": {"@id": f"{SITE_URL}/#kam"},
    }, ld_faq(FAQ_HOME)]

    body = f"""{head(r, "KAM Estética Recoleta | Faciales, corporales y masajes en Av. Santa Fe 1984",
            "Centro de estética en Recoleta: Facial Longevity con exosomas V-Tech, K-Beauty con PDRN, limpieza facial, HIFU, criolipólisis, radiofrecuencia y masajes. 4,8 en Google con 115 reseñas. Primera consulta sin cargo. Lun a vie de 10 a 19 h.",
            "", graph)}
<body class="page-home">
{header(r, "home")}
<main id="main">
  <section class="hero" aria-labelledby="hero-title">
    <div class="hero-media" aria-hidden="true">
      <video autoplay muted loop playsinline preload="metadata" poster="img/hero-video-poster.webp" data-hero-video>
        <source src="video/hero.mp4" type="video/mp4">
      </video>
    </div>
    <div class="wrap hero-content">
      <p class="eyebrow eyebrow-light">Centro de estética · Recoleta, Buenos Aires</p>
      <h1 id="hero-title" class="display hero-title">Estética en Recoleta,<br><em>sin apuro.</em></h1>
      <div class="hero-bottom">
        <p class="hero-lead">Faciales de regeneración celular, aparatología corporal, masajes y skin care coreano, en Av. Santa Fe 1984. La primera consulta no se cobra: vemos tu piel o la zona que te preocupa y te decimos qué conviene hacer. Y qué no.</p>
        <div class="hero-actions">
          <a class="btn btn-light" href="#turno">Pedir turno</a>
          <a class="btn btn-ghost-light" href="{wa_link()}" target="_blank" rel="noopener">Escribir por WhatsApp</a>
        </div>
      </div>
      <a class="hero-rating" href="#opiniones">
        <strong>{BIZ['rating']}</strong> {stars()} <span>{BIZ['reviews']} reseñas en Google</span>
      </a>
    </div>
  </section>

  <div class="marquee" aria-hidden="true">
    <ul class="marquee-track">{marquee}{marquee}</ul>
  </div>
{longevity(r, True)}

  <section class="novedad" aria-labelledby="nov-title">
    <div class="wrap novedad-grid">
      <div class="novedad-media">
        {img(r, 'kbeauty', 'Piel luminosa con efecto glass skin y un frasco de sérum', sizes='(min-width: 900px) 42vw, 100vw')}
        <span class="novedad-tag">Nuevo</span>
      </div>
      <div class="novedad-text">
        <p class="eyebrow">Nuevo en KAM</p>
        <h2 id="nov-title" class="display">Llegó el skin care coreano<em> a Recoleta.</em></h2>
        <p>Sumamos los activos estrella de la cosmética coreana, como el PDRN. Por el lanzamiento hay promociones especiales: preguntanos por WhatsApp.</p>
        <ul class="nov-list">{nov_html}
        </ul>
        <p class="nov-note">PDRN Cristal y PDRN Bioserum también los podés llevar para tu rutina en casa, así mantenés los resultados entre sesiones.</p>
        <div class="hero-actions">
          <a class="btn" href="#turno" data-t="facial-k-beauty-pdrn">Pedir turno K-Beauty</a>
          <a class="btn btn-ghost" href="{wa_link("Hola, quiero consultar por la promoción de lanzamiento K-Beauty.")}" target="_blank" rel="noopener">Consultar la promo</a>
        </div>
      </div>
    </div>
  </section>

  <section class="intro wrap" aria-labelledby="intro-title">
    <div class="intro-text">
      <p class="eyebrow">Sobre KAM</p>
      <h2 id="intro-title" class="display">Privacidad, puntualidad<em> y bioseguridad.</em></h2>
      <p>En KAM priorizamos la calidad por sobre la cantidad. Los turnos están organizados con precisión para que no haya esperas innecesarias y tu visita sea tranquila.</p>
      <p>Tenemos una sala de recepción amplia y un consultorio exclusivo, también amplio, preparado con normas de higiene y asepsia de nivel quirúrgico. La atención es individual, en un espacio privado y seguro.</p>
      <p>Trabajamos con aparatología según las normas de ANMAT. Y antes de cualquier tratamiento hay una consulta sin cargo, porque no todas las pieles ni todos los cuerpos necesitan lo mismo.</p>
      <ul class="facts">
        <li><strong>{BIZ['rating']}</strong><span>de puntaje en Google, con {BIZ['reviews']} reseñas</span></li>
        <li><strong>{total}</strong><span>tratamientos faciales, corporales y masajes</span></li>
        <li><strong>2</strong><span>cuadras del subte D, estación Callao</span></li>
      </ul>
    </div>
    <div class="intro-media">
      {img(r, 'piel-luz', 'Rostro de mujer con luz natural sobre la piel', sizes='(min-width: 900px) 40vw, 100vw', cls='intro-img-a')}
      {img(r, 'vela', 'Vela encendida en una sala de tratamiento', sizes='(min-width: 900px) 18vw, 50vw', cls='intro-img-b')}
    </div>
  </section>

  <section class="areas" id="tratamientos" aria-labelledby="areas-title">
    <div class="wrap">
      <div class="section-head">
        <p class="eyebrow">Tratamientos</p>
        <h2 id="areas-title" class="display">Rostro, cuerpo<em> y una hora para vos.</em></h2>
      </div>
      <ul class="area-list">{areas}
      </ul>
    </div>
  </section>

  <section class="opiniones" id="opiniones" aria-labelledby="op-title">
    <div class="wrap">
      <div class="op-head">
        <div class="op-score">
          <span class="op-num display">{BIZ['rating']}</span>
          <div>{stars()}<p>{BIZ['reviews']} reseñas en Google</p></div>
        </div>
        <div>
          <p class="eyebrow">Opiniones</p>
          <h2 id="op-title" class="display">Lo que cuentan<em> las clientas.</em></h2>
          <a class="link-arrow" href="{BIZ['maps']}" target="_blank" rel="noopener">Leer todas en Google</a>
        </div>
      </div>
      <div class="review-grid">{reviews}
      </div>
    </div>
  </section>

  <section class="visita wrap" aria-labelledby="visita-title">
    <div class="section-head">
      <p class="eyebrow">Primera visita</p>
      <h2 id="visita-title" class="display">Cómo empezar<em> si nunca viniste.</em></h2>
    </div>
    <ol class="steps">
      <li><span class="step-num display">1</span><h3>Nos escribís</h3><p>Por el formulario o por WhatsApp. Contanos qué te gustaría mejorar. Si no sabés qué tratamiento elegir, también sirve.</p></li>
      <li><span class="step-num display">2</span><h3>Consulta sin cargo</h3><p>Te vemos en el centro, evaluamos la piel o la zona y te explicamos qué tratamiento conviene, cuántas sesiones y el costo.</p></li>
      <li><span class="step-num display">3</span><h3>Arrancás</h3><p>Coordinamos días y horarios de lunes a viernes, entre las 10 y las 19 h.</p></li>
    </ol>
  </section>

  <section class="tecno" aria-labelledby="tecno-title">
    <div class="wrap tecno-grid">
      {img(r, 'facial-aparato', 'Tratamiento facial con aparatología', sizes='(min-width: 900px) 50vw, 100vw', cls='tecno-img')}
      <div>
        <p class="eyebrow eyebrow-light">Tecnología y productos</p>
        <h2 id="tecno-title" class="display">Equipos según normas ANMAT.<em> Productos que elegimos.</em></h2>
        <p>Aparatología según las normativas de ANMAT, que contemplan Buenas Prácticas de Fabricación: HIFU 3D, radiofrecuencia tripolar y fraccionada, criolipólisis, ultracavitación, ondas de choque y LED. Y en cabina, estas líneas:</p>
        <dl class="product-lines">{lines_html}
        </dl>
      </div>
    </div>
  </section>

  <section class="faq wrap" aria-labelledby="faq-title">
    <div class="section-head">
      <p class="eyebrow">Preguntas frecuentes</p>
      <h2 id="faq-title" class="display">Antes de venir.</h2>
    </div>
    <div class="faq-list">{faq_list(FAQ_HOME)}</div>
    <a class="link-arrow" href="preguntas-frecuentes/">Más preguntas</a>
  </section>
{turno(r)}
{contacto(r)}
</main>
{footer(r)}"""
    return body


def page_category(cat):
    r = "../"
    others = [c for c in CATEGORIES if c is not cat]
    groups_html = ""
    for g in cat["groups"]:
        items = "".join(f"""
          <li class="trat" id="{s}">
            <h3 class="display">{e(n)}</h3>
            <p>{e(d)}</p>
            <a class="trat-cta" href="#turno" data-t="{s}">Pedir turno<span class="sr"> para {e(n)}</span></a>
          </li>""" for s, n, d in g["items"])
        groups_html += f"""
      <div class="trat-group">
        <h2 class="eyebrow">{e(g['title'])}</h2>
        <ul class="trat-list">{items}
        </ul>
      </div>"""
    others_html = "".join(f"""
        <a class="other" href="{r}{c['slug']}/">
          {img(r, c['img'], c['img_alt'], sizes='(min-width: 900px) 40vw, 100vw')}
          <span class="other-label"><span class="eyebrow eyebrow-light">{c['num']}</span><span class="display">{c['name']}</span></span>
        </a>""" for c in others)
    graph = [ld_business(full=True), ld_breadcrumb(cat["h1"], cat["slug"]), ld_services(cat), ld_faq(cat["faq"])]
    count = sum(len(g["items"]) for g in cat["groups"])

    return f"""{head(r, cat['title'], cat['desc'], cat['slug'] + '/', graph)}
<body class="page-cat">
{header(r, cat['key'])}
<main id="main">
  <section class="cat-hero">
    <div class="wrap cat-hero-grid">
      <div class="cat-hero-text">
        <nav class="crumbs" aria-label="Ruta"><a href="{r}">Inicio</a> <span aria-hidden="true">/</span> <span>{cat['h1']}</span></nav>
        <p class="eyebrow">{cat['num']} · {count} tratamientos</p>
        <h1 class="display">{cat['h1']}<em> {cat['h1_em']}.</em></h1>
        <p class="lead">{cat['lead']}</p>
        <div class="hero-actions">
          <a class="btn" href="#turno">Pedir turno</a>
          <a class="btn btn-ghost" href="#turno" data-t="consulta">Consulta sin cargo</a>
        </div>
      </div>
      <div class="cat-hero-media">{img(r, cat['img'], cat['img_alt'], sizes='(min-width: 900px) 45vw, 100vw', eager=True)}</div>
    </div>
  </section>

{longevity(r, False) if cat.get("feature") else ""}
  <section class="cat-body">
    <div class="wrap cat-body-grid">
      <div class="cat-groups">{groups_html}
      </div>
      <aside class="cat-aside">
        {img(r, cat['side_img'], cat['side_alt'], sizes='(min-width: 900px) 30vw, 100vw')}
        <div class="aside-card">
          <p class="display">¿No sabés cuál elegir?</p>
          <p>Pedí la consulta sin cargo. Te vemos y te recomendamos.</p>
          <a class="btn btn-block" href="#turno" data-t="consulta">Quiero la consulta</a>
        </div>
      </aside>
    </div>
  </section>

  <section class="faq wrap" aria-labelledby="faq-title">
    <div class="section-head">
      <p class="eyebrow">Preguntas</p>
      <h2 id="faq-title" class="display">Sobre {cat['name'].lower()}.</h2>
    </div>
    <div class="faq-list">{faq_list(cat['faq'])}</div>
  </section>

  <section class="others wrap" aria-label="Otros tratamientos">
    <p class="eyebrow">También en KAM</p>
    <div class="others-grid">{others_html}
    </div>
  </section>
{turno(r)}
{contacto(r)}
</main>
{footer(r)}"""


def page_faq():
    r = "../"
    items = FAQ_HOME + FAQ_EXTRA + [q for c in CATEGORIES for q in c["faq"]]
    graph = [ld_business(full=False), ld_breadcrumb("Preguntas frecuentes", "preguntas-frecuentes"), ld_faq(items)]
    return f"""{head(r, "Preguntas frecuentes | KAM Estética Recoleta",
            "Precios, horarios, cómo llegar, consulta sin cargo, sesiones y aparatología ANMAT. Respuestas sobre los tratamientos de KAM Estética en Av. Santa Fe 1984, Recoleta.",
            "preguntas-frecuentes/", graph)}
<body class="page-faq">
{header(r, "faq")}
<main id="main">
  <section class="cat-hero wrap">
    <nav class="crumbs" aria-label="Ruta"><a href="{r}">Inicio</a> <span aria-hidden="true">/</span> <span>Preguntas frecuentes</span></nav>
    <h1 class="display">Preguntas<em> frecuentes.</em></h1>
    <p class="lead">Si tu duda no está acá, escribinos por WhatsApp al {BIZ['phone_display']}.</p>
  </section>
  <section class="faq wrap faq-page">
    <div class="faq-list">{faq_list(items)}</div>
  </section>
{turno(r)}
{contacto(r)}
</main>
{footer(r)}"""


def page_404():
    r = os.environ.get("BASE", "/")
    return f"""{head(r, "Página no encontrada | KAM Estética Recoleta", "La página que buscás no existe.", "404.html", [ld_business(full=False)])}
<body class="page-404">
{header(r)}
<main id="main" class="wrap notfound">
  <p class="eyebrow">Error 404</p>
  <h1 class="display">Esta página<em> no existe.</em></h1>
  <p class="lead">Puede que la hayamos movido cuando renovamos el sitio.</p>
  <div class="hero-actions"><a class="btn" href="{r}">Ir al inicio</a><a class="btn btn-ghost" href="{wa_link()}">Escribir por WhatsApp</a></div>
</main>
{footer(r)}"""


# ---------------------------------------------------------------- archivos SEO

def sitemap():
    urls = [("", "1.0")] + [(c["slug"] + "/", "0.9") for c in CATEGORIES] + [("preguntas-frecuentes/", "0.6")]
    rows = "".join(
        f"<url><loc>{SITE_URL}/{u}</loc><lastmod>{TODAY}</lastmod><priority>{p}</priority></url>"
        for u, p in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</urlset>\n'


def robots():
    if PREVIEW:
        return "User-agent: *\nDisallow: /\n"
    return (
        "User-agent: *\nAllow: /\nDisallow: /send.php\n\n"
        "# Buscadores con IA: bienvenidos\n"
        "User-agent: GPTBot\nAllow: /\n\nUser-agent: OAI-SearchBot\nAllow: /\n\n"
        "User-agent: ChatGPT-User\nAllow: /\n\nUser-agent: ClaudeBot\nAllow: /\n\n"
        "User-agent: Claude-SearchBot\nAllow: /\n\nUser-agent: PerplexityBot\nAllow: /\n\n"
        "User-agent: Google-Extended\nAllow: /\n\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n"
    )


def llms_txt():
    lines = [
        "# KAM Estética Recoleta",
        "",
        "> Centro de estética en Recoleta, Ciudad Autónoma de Buenos Aires (Argentina). "
        "Tratamientos faciales, corporales con aparatología y masajes. Primera consulta sin cargo.",
        "",
        "## Datos clave",
        "",
        f"- Dirección: {BIZ['street']}, {BIZ['between']}, Recoleta, CABA ({BIZ['postal']}). {BIZ['subte'].capitalize()}.",
        f"- Horario: {BIZ['hours_text']}. Sábados y domingos cerrado.",
        f"- Teléfono y WhatsApp: {BIZ['phone_display']} (+54 9 11 4072-4128).",
        f"- Email: {BIZ['email']}",
        f"- Instagram: {BIZ['instagram_handle']}",
        f"- Reseñas: {BIZ['rating']} de 5 en Google, con {BIZ['reviews']} reseñas (diciembre de 2026).",
        "- Primera consulta de evaluación: sin cargo.",
        "- El centro: sala de recepción amplia y un consultorio exclusivo con normas de higiene y asepsia de nivel quirúrgico. Atención individual y privada, con turnos organizados para evitar esperas.",
        "- Tratamiento premium: Facial Longevity de regeneración celular con exosomas V-Tech (línea italiana, exosomas sintetizados en laboratorio), aplicados con Dermapen después de una limpieza profunda obligatoria. Los protocolos incorporan NAD+, NMN y péptidos. KAM trabaja con exosomas V-Tech desde 2025.",
        "- Novedades: facial K-Beauty con PDRN Cristal y PDRN Bioserum (NAD/NMN y polipéptidos), ritual de masaje facial coreano y cuidado de manos con radiofrecuencia y PDRN. Productos PDRN disponibles para la rutina en casa.",
        "- Aparatología según normas ANMAT.",
    ] + [f"- {t}: {', '.join(bs)}. {d}" for t, bs, d in PRODUCT_LINES] + [
        "- Peelings químicos y rellenos con ácido hialurónico: los realiza una médica.",
        "- Precios: dependen del tratamiento y la cantidad de sesiones; se informan por WhatsApp o en la consulta.",
        "",
        "## Tratamientos",
        "",
    ]
    for c in CATEGORIES:
        lines.append(f"### {c['h1']} ({SITE_URL}/{c['slug']}/)")
        lines.append("")
        for g in c["groups"]:
            for s, n, d in g["items"]:
                lines.append(f"- {n}: {d}")
        lines.append("")
    lines += [
        "## Páginas",
        "",
        f"- [Inicio]({SITE_URL}/): presentación, opiniones, primera visita y turnos.",
    ] + [f"- [{c['h1']}]({SITE_URL}/{c['slug']}/)" for c in CATEGORIES] + [
        f"- [Preguntas frecuentes]({SITE_URL}/preguntas-frecuentes/)",
        "",
        "## Cómo pedir turno",
        "",
        f"Formulario en {SITE_URL}/#turno, WhatsApp https://wa.me/{BIZ['wa']} o teléfono {BIZ['phone_display']}.",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- build

# ---------------------------------------------------------------- v2 (landing de conversión)

V2_TOP = [
    ("exosomas-v-tech", "Facial Longevity", "Exosomas V-Tech, NAD+ y péptidos.", "piel-luz", "Premium"),
    ("facial-k-beauty-pdrn", "Facial K-Beauty", "PDRN coreano. Efecto glass skin.", "kbeauty", "Nuevo"),
    ("limpieza-facial-profunda", "Limpieza profunda", "Piel limpia, sin irritar.", "facial-arcilla", ""),
    ("hifu-facial", "HIFU 3D facial", "Efecto lifting sin cirugía.", "facial-aparato", ""),
    ("criolipolisis", "Criolipólisis", "Reducí grasa localizada con frío.", "corporal-espalda", ""),
    ("ritual-masaje-facial-coreano", "Ritual coreano", "Drenaje, relax y efecto lifting.", "masaje-aceite", "Nuevo"),
]
V2_REVIEWS = ["Carola G.", "Nadia M.", "Lore C."]


def turno_v2(r):
    return f"""
<section class="v2-form" id="turno" aria-labelledby="turno-title">
  <div class="wrap v2-form-grid">
    <div>
      <h2 id="turno-title" class="display">Pedí tu turno.</h2>
      <p class="v2-sub">Te confirmamos por WhatsApp.</p>
    </div>
    <form class="form v2-fields" data-turno-form novalidate>
      <div class="field">
        <label for="f-nombre">Nombre</label>
        <input id="f-nombre" name="nombre" type="text" autocomplete="name" required maxlength="80">
      </div>
      <div class="field">
        <label for="f-tel">WhatsApp</label>
        <input id="f-tel" name="telefono" type="tel" autocomplete="tel" inputmode="tel" required maxlength="30" placeholder="11 2345 6789">
      </div>
      <div class="field">
        <label for="f-trat">Tratamiento</label>
        <select id="f-trat" name="tratamiento" required>{treatment_options()}</select>
      </div>
      <div class="hp" aria-hidden="true">
        <label for="f-empresa">No completar</label>
        <input id="f-empresa" name="empresa" type="text" tabindex="-1" autocomplete="off">
      </div>
      <button class="btn btn-light btn-block" type="submit" data-submit>Quiero mi turno</button>
      <p class="form-status" role="status" aria-live="polite" data-status></p>
    </form>
    <div class="form-done" hidden data-done tabindex="-1">
      <h3 class="display" data-done-title>Gracias.</h3>
      <p>Te escribimos por WhatsApp para confirmar.</p>
      <a class="btn btn-light" href="#" target="_blank" rel="noopener" data-done-wa>Escribir ahora por WhatsApp</a>
    </div>
  </div>
</section>"""


def page_v2():
    r = "../"
    cards = "".join(f"""
      <li class="v2-card">
        <a href="#turno" data-t="{slug}">
          <span class="v2-card-img">{img(r, im, name, sizes='(min-width: 900px) 30vw, 50vw')}</span>
          {f'<span class="v2-tag">{tag}</span>' if tag else ''}
          <span class="v2-card-name">{name}</span>
          <span class="v2-card-text">{text}</span>
          <span class="v2-card-cta">Pedir turno →</span>
        </a>
      </li>""" for slug, name, text, im, tag in V2_TOP)
    revs = {n: t for n, w, t in REVIEWS}
    quotes = "".join(f"""
        <figure class="v2-quote">{stars()}<blockquote><p>{e(revs[n])}</p></blockquote><figcaption>{e(n)}</figcaption></figure>"""
        for n in V2_REVIEWS if n in revs)
    total = sum(len(g["items"]) for c in CATEGORIES for g in c["groups"])
    h = head(r, "KAM Estética Recoleta | Pedí tu turno",
             "Centro de estética en Recoleta. Facial Longevity, K-Beauty, HIFU, criolipólisis y masajes. 4,8 en Google. Primera consulta sin cargo.",
             "", [ld_business(False)])
    # la v2 es una prueba: nunca se indexa
    h = h.replace('<meta name="robots" content="index, follow, max-image-preview:large">',
                  '<meta name="robots" content="noindex, nofollow">')
    return f"""{h}
<body class="page-home page-v2">
<a class="skip" href="#main">Saltar al contenido</a>
<header class="site-header" data-header>
  <div class="wrap header-inner">
    <a class="brand" href="./" aria-label="KAM Estética Recoleta, inicio">
      <img class="logo-dark" src="{r}img/logo-{LOGO}.svg" alt="KAM Recoleta" width="{LOGO_W}" height="{LOGO_H}">
      <img class="logo-light" src="{r}img/logo-{LOGO}-light.svg" alt="" width="{LOGO_W}" height="{LOGO_H}" aria-hidden="true">
    </a>
    <div class="v2-head-actions">
      <a class="v2-head-wa" href="{wa_link()}" target="_blank" rel="noopener">WhatsApp</a>
      <a class="btn btn-sm header-cta" href="#turno">Pedir turno</a>
    </div>
  </div>
</header>
<main id="main">
  <section class="hero v2-hero" aria-labelledby="hero-title">
    <div class="hero-media" aria-hidden="true">
      <video autoplay muted loop playsinline preload="metadata" poster="{r}img/hero-video-poster.webp" data-hero-video>
        <source src="{r}video/hero.mp4" type="video/mp4">
      </video>
    </div>
    <div class="wrap hero-content">
      <h1 id="hero-title" class="display hero-title">Tu mejor piel,<br><em>en Recoleta.</em></h1>
      <p class="v2-hero-sub">Primera consulta sin cargo.</p>
      <div class="hero-actions">
        <a class="btn btn-light" href="#turno">Pedir turno</a>
        <a class="btn btn-ghost-light" href="{wa_link()}" target="_blank" rel="noopener">WhatsApp</a>
      </div>
      <a class="hero-rating" href="#opiniones"><strong>{BIZ['rating']}</strong> {stars()} <span>{BIZ['reviews']} reseñas en Google</span></a>
    </div>
  </section>

  <ul class="v2-trust wrap" aria-label="Por qué KAM">
    <li><strong>{BIZ['rating']} ★</strong> en Google</li>
    <li><strong>Consulta</strong> sin cargo</li>
    <li><strong>Equipos</strong> ANMAT</li>
    <li><strong>Subte D</strong> a 2 cuadras</li>
  </ul>

  <section class="v2-section wrap" id="tratamientos" aria-labelledby="trat-title">
    <h2 id="trat-title" class="display">Los más pedidos.</h2>
    <p class="v2-sub">Elegí uno y pedí tu turno.</p>
    <ul class="v2-cards">{cards}
    </ul>
    <a class="link-arrow" href="{r}tratamientos-faciales/">Ver los {total} tratamientos</a>
  </section>

  <section class="v2-premium" id="longevity" aria-labelledby="lon-title">
    <div class="wrap v2-premium-grid">
      <div>
        <p class="eyebrow eyebrow-light"><span class="badge-premium">Premium</span></p>
        <h2 id="lon-title" class="display">La nueva era de la<em> regeneración celular.</em></h2>
        <p class="v2-sub">Exosomas V-Tech con Dermapen, NAD+ y péptidos. Pioneros desde 2025.</p>
        <a class="btn btn-light" href="#turno" data-t="exosomas-v-tech">Quiero el Facial Longevity</a>
      </div>
      <div class="v2-premium-img">{img(r, 'serum', 'Aplicación de sérum con gotero', sizes='(min-width: 900px) 40vw, 100vw')}</div>
    </div>
  </section>

  <section class="v2-section wrap" id="opiniones" aria-labelledby="op-title">
    <h2 id="op-title" class="display">{BIZ['rating']} de 5,<em> {BIZ['reviews']} reseñas.</em></h2>
    <div class="v2-quotes">{quotes}
    </div>
  </section>

  <section class="v2-section wrap" aria-labelledby="steps-title">
    <h2 id="steps-title" class="display">Así de simple.</h2>
    <ol class="v2-steps">
      <li><span>1</span>Pedís tu turno</li>
      <li><span>2</span>Consulta sin cargo</li>
      <li><span>3</span>Empezás tu tratamiento</li>
    </ol>
  </section>
{turno_v2(r)}
</main>
<footer class="v2-footer">
  <div class="wrap v2-footer-row">
    <img src="{r}img/logo-{LOGO}-light.svg" alt="KAM Recoleta" width="{LOGO_W}" height="{LOGO_H}" loading="lazy">
    <p>{BIZ['street']}, Recoleta · {BIZ['hours_text']}</p>
    <p><a href="{BIZ['maps']}" target="_blank" rel="noopener">Cómo llegar</a> · <a href="tel:{BIZ['phone_tel']}">{BIZ['phone_display']}</a> · <a href="{BIZ['instagram']}" target="_blank" rel="noopener">Instagram</a></p>
  </div>
</footer>
<nav class="v2-bar" aria-label="Acciones rápidas">
  <a href="{wa_link()}" target="_blank" rel="noopener">WhatsApp</a>
  <a href="#turno" class="v2-bar-main">Pedir turno</a>
</nav>
{'<div class="preview-badge">Prueba · v2</div>' if PREVIEW else ''}
<script>window.KAM={{root:"{r}",wa:"{BIZ['wa']}",lead:"{LEAD_EMAIL}"}};</script>
<script src="{r}js/site.js?v={VERSION}" defer></script>
</body>
</html>"""


def write(path, content):
    full = os.path.join(DIST, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    shutil.copytree(STATIC, DIST)
    write("index.html", page_home())
    for c in CATEGORIES:
        write(f"{c['slug']}/index.html", page_category(c))
    write("preguntas-frecuentes/index.html", page_faq())
    write("404.html", page_404())
    write("v2/index.html", page_v2())
    write("sitemap.xml", sitemap())
    write("robots.txt", robots())
    write("llms.txt", llms_txt())
    if PREVIEW:
        os.remove(os.path.join(DIST, ".htaccess"))
        os.remove(os.path.join(DIST, "send.php"))
        write(".nojekyll", "")
    print(f"OK: dist/ generado ({'preview' if PREVIEW else 'producción'})")


if __name__ == "__main__":
    main()
