# kamestetica.com

Sitio estático de KAM Estética Recoleta (Av. Santa Fe 1984, CABA).

- `site_data.py`: todo el contenido (tratamientos, reseñas, preguntas, datos del local).
- `build.py`: genera el sitio en `dist/`.
- `static/`: CSS, JS, imágenes, video, `send.php` (formulario) y `.htaccess`.

## Trabajar en local

```bash
python3 build.py
python3 -m http.server 8765 --directory dist
```

## Publicar

- Cada push a `main` actualiza la versión de prueba en GitHub Pages (con `noindex`).
- Producción (SiteGround): workflow manual `deploy-siteground.yml`.

## Formulario de turnos

En SiteGround, `send.php` manda el pedido por mail con `mail()`. Si falla, o en la
versión de prueba, el sitio usa FormSubmit como respaldo. La casilla de destino está
en `site_data.py` (`LEAD_EMAIL`) y en `static/send.php` (`LEAD_TO`).

Fotos: Unsplash y Pexels (licencias gratuitas, sin atribución obligatoria).
