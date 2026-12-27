"""Redactor: arma el informe con plantillas. Todo texto ajeno se neutraliza antes de escribirlo."""
import re

import reparador


def legible(texto):
    """Para la terminal: escapa caracteres de control."""
    return "".join(c if c.isprintable() else " " for c in str(texto))


def md(texto):
    texto = re.sub(r"\s+", " ", legible(texto)).strip()
    texto = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    texto = re.sub(r"([\\`*_\[\]|#!~])", r"\\\1", texto)
    return re.sub(r"(?i)(https?|ftp)://", "\1:\u200b//", texto)  # sin enlaces automáticos


def redactar(objetivo, autorizacion, hechos, hipotesis, descartadas, acciones, modelo, guion=None):
    orden = sorted(hechos, key=lambda k: int(k.split("/")[1]))
    s = [f"# Informe de Kuntur: {md(objetivo)}", "",
         f"**Autorización declarada:** {md(autorizacion)}  ", f"**Modelo:** {md(modelo or 'ninguno')}  ",
         f"**Resumen:** {len(hechos)} puertos abiertos, {len(hipotesis)} hipótesis sin confirmar. No se explotó nada.", "",
         "## Hechos", "", "Obtenidos por nmap.", ""]
    if hechos:
        s += ["| Puerto | Servicio | Programa y versión | Más datos |", "|---|---|---|---|"]
        for k in orden:
            h = hechos[k]
            extra = "; ".join(f"{a}: {b[:300]}" for a, b in h["scripts"].items())
            s.append(f"| {md(k)} | {md(h['servicio'])} | {md(' '.join(x for x in (h['producto'], h['version'], h['extra']) if x))} | {md(extra)} |")
    else:
        s.append("No se encontraron puertos abiertos en lo que se revisó.")
    s += ["", "## Hipótesis (sin confirmar)", "", "Las propuso un modelo de IA. Se comprobó que la evidencia existe, no que la debilidad sea real.", ""]
    for h in hipotesis:
        s += [f"### {md(h['titulo'])}", "", f"- **Evidencia:** {md(', '.join(h['evidencia']))}, «{md(h['cita'])}»",
              f"- **Por qué importa:** {md(h['explicacion'])}", f"- **Cómo confirmarlo:** {md(h['comprobacion'])}",
              f"- **Cómo se detecta:** {md(h['deteccion'])}", f"- **Cómo se corrige:** {md(h['correccion'])}"]
        if h["cve"]:
            s.append(f"- **CVE mencionados por la IA, a verificar en nvd.nist.gov:** {', '.join(h['cve'])}")
        s.append("")
    if not hipotesis:
        s += ["Ninguna.", ""]
    if descartadas:
        s += ["### Descartadas por el verificador", "", *[f"- {md(d['titulo'])}: {d['motivo']}." for d in descartadas], ""]
    s += ["## Plan de hardening", "", "Sale de un catálogo revisado, no de la IA.", "", *[f"- {p}" for p in reparador.GENERAL], ""]
    for k, servicio, pasos in reparador.plan(hechos):
        s += [f"### {k} ({servicio})", "", *[f"- {p}" for p in pasos], ""]
    if guion:
        s += [f"**Script para el equipo del laboratorio:** `{guion}`. Sin opciones solo muestra los cambios.", ""]
    s += ["## Acciones", "", *([f"- {md(a)}" for a in acciones] or ["Ninguna."]), "",
          "## Límites", "", "Un puerto que no aparece puede estar filtrado o fuera de lo revisado. La versión que informa nmap puede ser incorrecta o tener parches aplicados.", ""]
    return "\n".join(s)
