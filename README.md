# MADEJA IR · Control de caducidades

Prototipo funcional (MVP) del sistema de control de caducidades y existencias de la **Clínica del
pie Velázquez**, especificado por el equipo **IR_G2-12** en la asignatura de Ingeniería de Requisitos
(metodología MADEJA).

El podólogo, que es el único usuario, puede:

- Registrar las entradas de material, con su lote y su fecha de caducidad. Un pedido puede llegar en
  uno o varios envíos.
- Ver las existencias por **grupo funcional** y el estado de cada envase: cerrado, abierto o retirado.
- Consultar las **caducidades**. Tienen en cuenta la validez de un producto una vez abierto.
- Recibir **alertas por correo** cuando un envase está a 30, 15 o 3 días de su fecha límite de uso,
  cuando caduca o cuando un grupo baja de su stock mínimo.
- Generar una **compra sugerida** a partir del catálogo de proveedores. El sistema nunca registra
  ni envía un pedido por su cuenta (REGN-008).

---

## Índice

1. [Guía de instalación](#1-guía-de-instalación)
2. [Configuración (`.env`)](#2-configuración-env)
3. [Uso](#3-uso)
4. [Instalación en el equipo de la clínica](#4-instalación-en-el-equipo-de-la-clínica)
5. [Desarrollo](#5-desarrollo)
6. [Estructura del proyecto](#6-estructura-del-proyecto)
7. [Documentación](#7-documentación)
8. [Alcance del MVP](#8-alcance-del-mvp)

---

## 1. Guía de instalación

Esta guía funciona en un equipo sin nada instalado, con **Windows, macOS o Linux**.

### Qué se instala

| Herramienta | ¿Obligatoria? | Para qué |
|---|---|---|
| [uv](https://docs.astral.sh/uv/) | **Sí** | Gestiona Python y las dependencias. **Descarga por sí mismo Python 3.12**, así que no hay que instalar Python aparte. |
| Git | No | Para clonar el repositorio. Sin Git se puede descargar el `.zip` desde GitHub. |

No hace falta Node, Docker ni un servidor de bases de datos. La base de datos es SQLite: un único
fichero, `var/madeja.db`, que se crea solo al arrancar.

### Paso 1 · Instalar uv

**Windows** (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

También se puede instalar con `winget install astral-sh.uv`.

**macOS / Linux**:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Después **cierra y vuelve a abrir la terminal** y comprueba que funciona:

```bash
uv --version
```

### Paso 2 · Obtener el código

Con Git:

```bash
git clone https://github.com/PabloVela06/Prototipo-funcional-IR.git
cd Prototipo-funcional-IR
```

Sin Git: en GitHub, pulsa **Code → Download ZIP**, descomprime el archivo y abre una terminal en esa
carpeta.

### Paso 3 · Instalar Python y las dependencias

```bash
uv sync --frozen --no-dev
```

- El comando descarga Python 3.12 si no está instalado, crea el entorno virtual `.venv/` e instala
  las versiones exactas de `uv.lock`.
- `--frozen` instala justo las versiones probadas, sin volver a resolverlas.
- `--no-dev` deja fuera las herramientas de desarrollo y de pruebas.

Si vas a desarrollar o ejecutar los tests, consulta la [sección 5](#5-desarrollo).

### Paso 4 · Crear la configuración

Copia la plantilla de configuración:

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

Con los valores de la plantilla la app arranca en **modo demostración**: se cargan datos de ejemplo
y los correos se guardan como ficheros en `var/outbox/`, sin enviarse de verdad. Para usarla con
datos reales, consulta la [sección 2](#2-configuración-env).

### Paso 5 · Arrancar la aplicación

```bash
uv run --no-dev uvicorn app.main:crear_app --factory --host 127.0.0.1 --port 8000
```

Abre **http://127.0.0.1:8000** en el navegador. Para detener la app, pulsa `Ctrl+C` en la terminal.

Para comprobar que la app está en marcha, abre http://127.0.0.1:8000/salud. Debe responder
`{"estado": "ok", "hoy": "..."}`.

### Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `uv: command not found` o `uv no se reconoce…` | Cierra y vuelve a abrir la terminal después de instalar uv. |
| `Address already in use` / el puerto 8000 está ocupado | Arranca con otro puerto, por ejemplo `--port 8001`. |
| Los datos registrados desaparecen al reiniciar la app | Es el modo demostración: pon `DATOS_DEMO_AL_ARRANCAR=0` en `.env`. |
| No llegan correos | Con `EMAIL_BACKEND=file` los correos se guardan en `var/outbox/`. Para enviarlos de verdad, configura SMTP ([sección 2](#2-configuración-env)). |

---

## 2. Configuración (`.env`)

Toda la configuración está en el fichero `.env`, en la raíz del proyecto. Se crea copiando
`.env.example`. **Nunca se sube al repositorio**, porque contiene contraseñas.

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `DATABASE_URL` | `sqlite:///var/madeja.db` | Ubicación de la base de datos. Una ruta relativa se toma desde la raíz del proyecto. |
| `DATOS_DEMO_AL_ARRANCAR` | `1` | `1`: **cada vez que arranca la app, borra la base de datos** y la llena con los datos de demostración. `0`: conserva los datos entre arranques. **Con datos reales tiene que ser `0`.** |
| `EMAIL_BACKEND` | `file` | `file`: guarda los correos como `.eml` en `OUTBOX_DIR`. `smtp`: los envía de verdad. |
| `OUTBOX_DIR` | `var/outbox` | Carpeta donde se guardan los correos cuando `EMAIL_BACKEND=file`. |
| `SMTP_HOST`, `SMTP_PORT` | `localhost`, `25` | Servidor de correo saliente, por ejemplo `smtp.gmail.com` y `587`. |
| `SMTP_USER`, `SMTP_PASSWORD` | vacíos | Credenciales SMTP. Si hay usuario, la conexión usa STARTTLS (puerto 587). En Gmail se usa una *contraseña de aplicación*. |
| `ALERTAS_HORA` | `8` | Hora (0-23) de la revisión diaria automática de caducidades y stock. |
| `PLANIFICADOR` | `1` | `0` desactiva la revisión automática. Se puede lanzar a mano (ver [sección 3](#3-uso)). |
| `FECHA_FIJA` | vacía | Fija el "hoy" del sistema (`AAAA-MM-DD`). Sirve solo para demos y pruebas. **Con datos reales debe estar vacía.** |
| `PROTEUS_REPO` | vacía | Solo para desarrollo: ruta al repositorio de PROTEUS del equipo. |

El correo de destino de las alertas no va en `.env`: se registra en la pantalla **Perfil** de la
aplicación.

---

## 3. Uso

| Pantalla | Ruta | Para qué |
|---|---|---|
| Inicio | `/` | Resumen: alertas de caducidad y de stock bajo. |
| Inventario | `/inventario` | Existencias por grupo funcional y producto. |
| Registrar entrada | `/entradas/nueva` | Dar de alta el material recibido (lote y caducidad). |
| Caducidades | `/caducidades` | Envases próximos a su fecha límite de uso o caducados. |
| Compra sugerida | `/compra-sugerida` | Propuesta de compra a partir del catálogo de proveedores. |
| Pedidos | `/pedidos` | Pedidos registrados y su recepción. |
| Proveedores | `/proveedores` | Proveedores del catálogo. |
| Catálogo | `/catalogo` | Grupos funcionales, productos, stock mínimo y producto preferido. |
| Perfil | `/perfil` | Correo electrónico donde llegan las alertas. |

### Revisión diaria y alertas

Cada día, a `ALERTAS_HORA`, la aplicación revisa el inventario y envía **un correo** con las
alertas nuevas.

- **Si el equipo estuvo apagado**, no se pierde ningún aviso. La revisión mira el umbral que ha
  alcanzado cada envase, no los días exactos que le quedan. Las fechas se calculan siempre con la
  fecha de hoy.
- **Limitación conocida:** la revisión solo se ejecuta si la app está en marcha a `ALERTAS_HORA`.
  Si se arranca más tarde, la revisión de ese día no se hace sola. Se puede lanzar a mano:

```bash
uv run --no-dev python -m app.jobs.revision_diaria
```

### Datos de demostración

Para reiniciar la base de datos con los datos de ejemplo:

```bash
uv run --no-dev python -m app.db.seed --reset
```

⚠️ Este comando **borra todos los datos** de la base de datos.

---

## 4. Instalación en el equipo de la clínica

La aplicación está pensada como **aplicación de escritorio para un único usuario**, instalada en el
PC de la clínica (REST-001, RQNF-005). Sigue la [guía de instalación](#1-guía-de-instalación) con
estos cambios.

**1. Configura `.env` para datos reales:**

```ini
DATOS_DEMO_AL_ARRANCAR=0      # imprescindible: si no, se borran los datos en cada arranque
FECHA_FIJA=                   # vacía: usa la fecha real
EMAIL_BACKEND=smtp
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=cuenta@ejemplo.com
SMTP_PASSWORD=contraseña-de-aplicación
ALERTAS_HORA=9                # una hora a la que el PC suela estar encendido
```

**2. Arranca siempre con el comando del paso 5**, sin `--reload` y sin `--workers`:

- `--reload` es solo para desarrollar: reinicia la app cada vez que cambia un fichero.
- Con varios *workers* cada proceso lanzaría su propia revisión diaria y llegarían **correos
  duplicados**.
- `--host 127.0.0.1` deja la app accesible solo desde ese PC. La app no tiene inicio de sesión, así
  que no debe verse desde la red.

**3. Haz que arranque sola al encender el equipo.** En Windows, crea una tarea en el *Programador de
tareas*:

- Desencadenador: **Al iniciar sesión**.
- Acción: el programa `uv`, con los argumentos
  `run --no-dev uvicorn app.main:crear_app --factory --host 127.0.0.1 --port 8000`.
- Iniciar en: la carpeta del proyecto.

**4. Haz copias de seguridad.** Todos los datos están en `var/madeja.db`. Basta con copiar ese
fichero de vez en cuando (a OneDrive o a un USB, por ejemplo), preferiblemente con la app detenida.

**5. Para actualizar a una versión nueva:**

```bash
git pull                     # o sustituye los ficheros por los del nuevo .zip (conserva .env y var/)
uv sync --frozen --no-dev
# y reinicia la aplicación
```

---

## 5. Desarrollo

Además de uv, para desarrollar hace falta **Git**. En Windows también hace falta **Git Bash**, que
viene con [Git for Windows](https://git-scm.com/download/win), porque el script de preparación es de
bash.

Para preparar el entorno completo:

```bash
make setup
```

El script es idempotente y hace lo siguiente:

- instala todas las dependencias, incluidas las de desarrollo;
- descarga Chromium para los tests E2E;
- crea `.env` y la base de datos;
- activa el hook `pre-commit`.

En Windows sin `make`, cada tarea se lanza con `uv run python scripts/tasks.py <tarea>`. Por
ejemplo, `uv run python scripts/tasks.py setup`.

| Tarea | Para qué |
|---|---|
| `make setup` | Deja el entorno listo desde cero. |
| `make doctor` | Comprueba el entorno. |
| `make run` | Arranca la app con recarga automática en http://127.0.0.1:8000. |
| `make test` | Tests unitarios y de integración. |
| `make check` | Todo lo que exige la CI: ruff, formato, mypy (estricto), pytest y los validadores del proyecto. |
| `make e2e` | Tests de navegador con Playwright. |
| `make seed` | Reinicia la base de datos con los datos de demostración. |

**Stack:** Python 3.12 · FastAPI · Jinja2 + HTMX · SQLite + SQLAlchemy 2 · APScheduler 3 · uv ·
ruff · mypy · pytest · Playwright. Los motivos de esta elección están en
[ADR-001](docs/decisiones/ADR-001-stack.md).

Las normas de trabajo del repositorio están en [CLAUDE.md](CLAUDE.md):

- las reglas de negocio van solo en `app/domain/`;
- la fecha se obtiene siempre del `Reloj`;
- los colores y la tipografía salen de los tokens CSS;
- cada test y cada commit citan el código de requisito (CU-0xx, REGN-0xx, RQF-0xx).

---

## 6. Estructura del proyecto

```text
app/
  domain/        Reglas de negocio (caducidades, alertas, compra sugerida…)
  db/            Modelos SQLAlchemy, repositorios y datos de demostración (seed.py)
  web/           Routers de FastAPI y apoyo a las plantillas
  jobs/          Revisión diaria y planificador (actor Tiempo)
  integrations/  Envío de correo y catálogo de proveedores de prueba
  clock.py       Reloj del sistema (única fuente de "hoy")
  config.py      Lectura de .env
  main.py        Punto de entrada (crear_app)
templates/       Plantillas Jinja2 (una por pantalla y componentes)
static/          CSS (tokens.css), iconos y JS (HTMX)
tests/           Unitarios, integración y E2E (tests/e2e/)
scripts/         Preparación del entorno, tareas y validadores
docs/            Especificación, análisis, arquitectura y decisiones (ADR)
var/             Base de datos y correos de salida (no se versiona)
```

---

## 7. Documentación

| Documento | Contenido |
|---|---|
| [docs/requisitos.md](docs/requisitos.md) | Especificación: casos de uso, reglas de negocio, requisitos y glosario (exportada de PROTEUS). [docs/req/INDICE.md](docs/req/INDICE.md) tiene un fichero por código. |
| [docs/analisis.md](docs/analisis.md) | Modelo de clases, diagramas de estado y descripción de cada pantalla. |
| [docs/arquitectura.md](docs/arquitectura.md) | Capas, modelo de datos y algoritmo de la compra sugerida. |
| [docs/ui.md](docs/ui.md) | Correspondencia entre pantalla, diseño en Figma, ruta y casos de uso. |
| [docs/decisiones/](docs/decisiones/) | Decisiones de arquitectura (ADR-001 a ADR-007). |

---

## 8. Alcance del MVP

Fuera del prototipo ([ADR-004](docs/decisiones/ADR-004-alcance.md)):

- la lectura de códigos QR;
- el agente de IA que consulta las webs de los proveedores;
- la exportación a PDF;
- editar y eliminar productos (CU-016 y CU-017).

Los datos de proveedores salen de un catálogo de prueba
([ADR-006](docs/decisiones/ADR-006-catalogo-proveedores.md)).
