# ADR-001 · Monolito Python con renderizado en servidor

- **Estado:** aceptada (2026-11-25)

## Contexto
El análisis define una "aplicación web de escritorio con 11 pantallas y un único usuario" (REST-001),
que debe funcionar en un PC de gama media-baja (RQNF-005) junto al CRM NMProgram, sin integrarse con
él (RINT-005).

## Decisión
FastAPI + plantillas Jinja2 + HTMX (vendorizado, sin CDN) + CSS propio con los tokens de Figma.
Herramientas: uv, ruff, mypy (estricto), pytest y Playwright para Python.

## Alternativas descartadas
- React + Vite + API en Node/Python: dos proyectos, dos toolchains y dos `make check`. Para un MVP con
  un único usuario no aporta nada que justifique el coste.
- Tailwind: requiere Node para compilar. Los tokens de Figma caben en un CSS de variables.

## Consecuencias
- Un único `make check` y un único runtime (Python 3.12).
- Los diálogos se implementan como fragmentos HTML servidos por el backend y cargados con HTMX.
- Si en el futuro hace falta un cliente móvil, la capa de dominio es independiente y se podrá exponer
  como API.
