/* KAM Estética Recoleta: comportamiento del sitio. Sin dependencias. */
(function () {
  "use strict";
  var CFG = window.KAM || { root: "", wa: "5491140724128", lead: "" };

  /* ---------- selector de logo (versión de prueba) ---------- */
  (function logoSwitch() {
    var box = document.querySelector(".logo-switch");
    if (!box) return;
    var files = { v1: ["logo-v1.svg", "logo-v1-light.svg"], v2: ["logo-v2.svg", "logo-v2-light.svg"],
      v3: ["logo-v3.svg", "logo-v3-light.svg"], kam: ["logo-kam.svg", "logo-kam-light.svg"] };
    function apply(v) {
      if (!files[v]) return;
      document.querySelectorAll("img[data-logo]").forEach(function (img) {
        img.src = CFG.root + "img/" + files[v][img.getAttribute("data-logo") === "light" ? 1 : 0];
      });
      box.querySelectorAll("button").forEach(function (b) {
        b.setAttribute("aria-pressed", String(b.getAttribute("data-logo-v") === v));
      });
      try { localStorage.setItem("kamLogo", v); } catch (e) {}
    }
    var fromUrl = (location.search.match(/[?&]logo=(v[123]|kam)/) || [])[1];
    var saved = null;
    try { saved = localStorage.getItem("kamLogo"); } catch (e) {}
    if (fromUrl || saved) apply(fromUrl || saved);
    box.addEventListener("click", function (ev) {
      var b = ev.target.closest("[data-logo-v]");
      if (b) apply(b.getAttribute("data-logo-v"));
    });
  })();

  /* ---------- medición: GA4 (gtag) + Meta Pixel (fbq) ---------- */
  var DEBUG = /[?&]debug_track/.test(location.search) || !window.fbq;
  function track(ga, gaParams, meta, metaParams, custom) {
    gaParams = gaParams || {};
    if (typeof window.gtag === "function") window.gtag("event", ga, gaParams);
    if (meta && typeof window.fbq === "function") window.fbq(custom ? "trackCustom" : "track", meta, metaParams || {});
    if (DEBUG && window.console) console.info("[track]", ga, gaParams, meta || "", metaParams || "");
  }
  function where(el) {
    var sec = el.closest("section[id], section.hero, header, footer, .wa-float, .turno-float, .site-nav");
    if (!sec) return "pagina";
    if (sec.classList.contains("wa-float") || sec.classList.contains("turno-float")) return "boton_flotante";
    return sec.id || (sec.classList.contains("hero") ? "hero" : sec.tagName.toLowerCase());
  }
  function treatmentName(slug) {
    var sel = document.getElementById("f-trat");
    if (!sel || !slug) return slug || "";
    for (var i = 0; i < sel.options.length; i++) if (sel.options[i].value === slug) return sel.options[i].text;
    return slug;
  }
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest("a, button");
    if (!a) return;
    var href = a.getAttribute("href") || "";
    var loc = where(a);
    if (/wa\.me\//.test(href)) {
      track("contact", { method: "whatsapp", link_location: loc }, "Contact", { content_name: "WhatsApp", content_category: loc });
    } else if (href.indexOf("tel:") === 0) {
      track("contact", { method: "telefono", link_location: loc }, "Contact", { content_name: "Teléfono", content_category: loc });
    } else if (href.indexOf("mailto:") === 0) {
      track("contact", { method: "email", link_location: loc }, "Contact", { content_name: "Email", content_category: loc });
    } else if (/google\.[a-z.]+\/maps|maps\.app\.goo|maps\.google/.test(href) || a.hasAttribute("data-map-load")) {
      track("find_location", { link_location: loc }, "FindLocation", { content_category: loc });
    } else if (/#turno$/.test(href) || a.hasAttribute("data-t")) {
      var t = a.getAttribute("data-t") || "";
      track("cta_pedir_turno", { treatment: treatmentName(t), link_location: loc }, "PedirTurnoClick", { content_name: treatmentName(t), content_category: loc }, true);
    } else if (/instagram\.com|facebook\.com/.test(href)) {
      track("click_red_social", { link_url: href, link_location: loc });
    }
  }, true);
  (function viewContent() {
    var cat = document.querySelector(".cat-hero h1, main h1");
    if (!document.querySelector(".cat-body") || !cat) return;
    var name = cat.textContent.replace(/\s+/g, " ").trim().replace(/\.$/, "");
    track("view_category", { category: name }, "ViewContent", { content_name: name, content_type: "service_category" });
  })();
  var doc = document.documentElement;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  doc.classList.add("js");

  /* ---------- header */
  var header = document.querySelector("[data-header]");
  var isHome = document.body.classList.contains("page-home");
  var waFloat = document.querySelector(".wa-float");
  var turnoFloat = document.querySelector("[data-turno-float]");
  function onScroll() {
    if (!header) return;
    header.classList.toggle("is-solid", !isHome || window.scrollY > 40);
    if (waFloat && isHome) waFloat.classList.toggle("is-hidden", window.scrollY < window.innerHeight * 0.6);
    if (turnoFloat) {
      var sec = document.getElementById("turno");
      var r = sec ? sec.getBoundingClientRect() : null;
      var formVisible = r && r.top < window.innerHeight * 0.8 && r.bottom > 0;
      var onHero = isHome && window.scrollY < window.innerHeight * 0.6;
      turnoFloat.classList.toggle("is-hidden", Boolean(formVisible || onHero));
    }
  }
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* ---------- menú mobile */
  var menuBtn = document.querySelector("[data-menu-btn]");
  var menu = document.querySelector("[data-menu]");
  function setMenu(open) {
    if (!menuBtn || !menu) return;
    menuBtn.setAttribute("aria-expanded", String(open));
    menu.hidden = !open;
    document.body.classList.toggle("menu-open", open);
  }
  if (menuBtn) {
    menuBtn.addEventListener("click", function () {
      setMenu(menuBtn.getAttribute("aria-expanded") !== "true");
    });
    menu.addEventListener("click", function (ev) {
      if (ev.target.closest("a")) setMenu(false);
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") setMenu(false);
    });
  }

  /* ---------- video del hero */
  var video = document.querySelector("[data-hero-video]");
  if (video) {
    var saveData = navigator.connection && navigator.connection.saveData;
    if (reduceMotion || saveData) {
      video.removeAttribute("autoplay");
      video.pause();
    }
  }

  /* ---------- links "pedir turno para X" */
  var select = document.getElementById("f-trat");
  document.addEventListener("click", function (ev) {
    var link = ev.target.closest("[data-t]");
    if (!link || !select) return;
    var value = link.getAttribute("data-t");
    if (select.querySelector('option[value="' + value + '"]')) select.value = value;
  });
  var params = new URLSearchParams(location.search);
  if (select && params.get("t") && select.querySelector('option[value="' + params.get("t") + '"]')) {
    select.value = params.get("t");
  }

  /* ---------- mapa: se carga recién cuando la persona lo pide */
  var mapBtn = document.querySelector("[data-map-load]");
  if (mapBtn) {
    mapBtn.addEventListener("click", function () {
      var iframe = document.createElement("iframe");
      iframe.src = mapBtn.getAttribute("data-src");
      iframe.title = "Mapa: KAM Estética, Av. Santa Fe 1984, Recoleta";
      iframe.loading = "lazy";
      iframe.referrerPolicy = "no-referrer-when-downgrade";
      iframe.allowFullscreen = true;
      mapBtn.replaceWith(iframe);
    });
  }

  /* ---------- aparición suave al hacer scroll */
  if (!reduceMotion && "IntersectionObserver" in window) {
    var targets = document.querySelectorAll(
      ".intro-media, .area, .review, .steps li, .tecno-img, .others-grid, .datos"
    );
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add("is-in"); io.unobserve(en.target); }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    targets.forEach(function (el, i) {
      el.setAttribute("data-reveal", "");
      el.style.transitionDelay = (el.matches(".review, .area, .steps li") ? (i % 3) * 80 : 0) + "ms";
      io.observe(el);
    });
  }

  /* ---------- formulario de turno */
  var form = document.querySelector("[data-turno-form]");
  if (!form) return;
  var startedAt = Math.floor(Date.now() / 1000);
  var statusEl = form.querySelector("[data-status]");
  var submitBtn = form.querySelector("[data-submit]");
  var done = document.querySelector("[data-done]");
  var onPreview = /github\.io$|localhost$|127\.0\.0\.1$/.test(location.hostname);

  function fieldError(input, msg) {
    var wrap = input.closest(".field");
    wrap.classList.add("has-error");
    var p = wrap.querySelector(".field-error");
    if (!p) { p = document.createElement("p"); p.className = "field-error"; wrap.appendChild(p); }
    p.textContent = msg;
  }
  function clearErrors() {
    form.querySelectorAll(".has-error").forEach(function (w) { w.classList.remove("has-error"); });
    form.querySelectorAll(".field-error").forEach(function (p) { p.remove(); });
    statusEl.textContent = "";
  }

  function collect() {
    var fd = new FormData(form);
    var trat = select.options[select.selectedIndex];
    return {
      nombre: (fd.get("nombre") || "").trim(),
      telefono: (fd.get("telefono") || "").trim(),
      email: (fd.get("email") || "").trim(),
      tratamiento: trat && trat.value ? trat.text : "",
      categoria: trat && trat.parentNode.tagName === "OPTGROUP" ? trat.parentNode.label : "",
      dias: fd.getAll("dias").join(", ") || "Cualquiera",
      franja: fd.get("franja") || "",
      primera_vez: fd.get("primera_vez") || "",
      mensaje: (fd.get("mensaje") || "").trim(),
      pagina: location.pathname,
      empresa: fd.get("empresa") || "",
      _t: String(startedAt)
    };
  }

  function validate(d) {
    var ok = true;
    if (d.nombre.length < 2) { fieldError(form.nombre, "Contanos tu nombre."); ok = false; }
    if (d.telefono.replace(/\D/g, "").length < 8) { fieldError(form.telefono, "Necesitamos un celular para confirmarte el turno."); ok = false; }
    if (d.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(d.email)) { fieldError(form.email, "Revisá el email, o dejalo vacío."); ok = false; }
    if (!d.tratamiento) { fieldError(select, "Elegí un tratamiento, o la consulta sin cargo."); ok = false; }
    return ok;
  }

  function waText(d) {
    var t = "Hola KAM, soy " + d.nombre + ". Quiero pedir un turno para: " + d.tratamiento + ".";
    t += "\nDías: " + d.dias + ". Horario: " + d.franja + ".";
    t += "\nPrimera vez en KAM: " + d.primera_vez + ".";
    if (d.mensaje) t += "\n" + d.mensaje;
    return t;
  }

  function sendPHP(d) {
    var body = new URLSearchParams();
    Object.keys(d).forEach(function (k) { body.append(k, d[k]); });
    return fetch(CFG.root + "send.php", {
      method: "POST", body: body, headers: { Accept: "application/json" }
    }).then(function (r) {
      if (!r.ok) throw new Error("http " + r.status);
      return r.json();
    }).then(function (j) { if (!j.ok) throw new Error(j.error || "php"); return j; });
  }

  function sendFormSubmit(d) {
    if (!CFG.lead) return Promise.reject(new Error("sin destino"));
    var payload = {
      _subject: "Pedido de turno: " + d.tratamiento + " · " + d.nombre,
      _template: "table",
      _captcha: "false",
      Nombre: d.nombre,
      Celular: d.telefono,
      Email: d.email || "-",
      Tratamiento: d.tratamiento + (d.categoria ? " (" + d.categoria + ")" : ""),
      Dias: d.dias,
      Horario: d.franja,
      "Primera vez": d.primera_vez,
      Mensaje: d.mensaje || "-",
      Pagina: d.pagina
    };
    if (d.email) payload._replyto = d.email;
    return fetch("https://formsubmit.co/ajax/" + CFG.lead, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(payload)
    }).then(function (r) { return r.json(); }).then(function (j) {
      if (String(j.success) !== "true") throw new Error(j.message || "formsubmit");
      return j;
    });
  }

  function showDone(d) {
    form.hidden = true;
    done.hidden = false;
    var first = d.nombre.split(" ")[0];
    done.querySelector("[data-done-title]").innerHTML = "Gracias, " + first.replace(/[<>&"]/g, "") + ".<em> Ya tenemos tu pedido.</em>";
    done.querySelector("[data-done-wa]").href = "https://wa.me/" + CFG.wa + "?text=" + encodeURIComponent(waText(d));
    done.focus();
  }

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    clearErrors();
    var d = collect();
    if (d.empresa) { showDone(d); return; }
    if (!validate(d)) {
      var firstErr = form.querySelector(".has-error input, .has-error select");
      if (firstErr) firstErr.focus();
      return;
    }
    submitBtn.disabled = true;
    submitBtn.textContent = "Enviando…";
    var attempt = onPreview ? sendFormSubmit(d) : sendPHP(d).catch(function () { return sendFormSubmit(d); });
    attempt.then(function () {
      var name = d.tratamiento || "Sin definir";
      track("generate_lead", { method: "formulario_turno", treatment: name, treatment_category: d.categoria, preferred_days: d.dias, preferred_time: d.franja },
        "Lead", { content_name: name, content_category: d.categoria || "pedido_de_turno" });
      showDone(d);
    }).catch(function () {
      statusEl.innerHTML = 'No pudimos enviar el pedido. Probá de nuevo o <a href="https://wa.me/' + CFG.wa +
        "?text=" + encodeURIComponent(waText(d)) + '" target="_blank" rel="noopener">mandalo por WhatsApp</a>.';
    }).then(function () {
      submitBtn.disabled = false;
      submitBtn.textContent = "Enviar pedido de turno";
    });
  });
})();
