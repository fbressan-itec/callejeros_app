# Bitácora — Franco Nicolás Bressan Nadal

Formato de cada entrada: ver [LEEME.md](LEEME.md). Las entradas nuevas van al final.

## 2026-11-16 — Planificación del proyecto

- **Tarjeta:** — (antes de crear el tablero)
- **Rama:** — (todavía no hay repositorio)
- **Área:** docs
- **Qué hice:**
  - Analicé la consigna de la Práctica Profesionalizante y la nota del profesor.
  - Definí el alcance a partir del maquetado de Callejeros: qué se implementa, qué queda maquetado y qué no va.
  - Elegí el stack: Django + DRF + uv, Next + TypeScript + Tailwind, SQLite, Docker, pytest y Vitest.
  - Definí el flujo de trabajo (GitFlow simplificado, Conventional Commits, PR con revisión cruzada, GitHub Projects y GitHub Actions) y el orden de trabajo por funcionalidad.
  - Armé el contexto compartido para las IAs del grupo y la estructura inicial del repositorio.
- **Decisiones tomadas:** un solo repositorio; soy responsable de la base de datos y revisor de sus cambios; la bitácora se sube al repo.
- **Problemas y cómo los resolví:** —
- **Pendiente:** crear el repositorio, el tablero y las protecciones de ramas; arrancar BK-01 y DB-01.
- **PR:** —
- **IA usada:** Claude Code — para analizar la consigna, proponer alcance y stack, y redactar el contexto.

## 2026-11-16 — Configuración inicial del repositorio

- **Tarjeta:** #1 (parte de BK-01)
- **Rama:** feature/1-configuracion-repo
- **Área:** devops, docs
- **Qué hice:**
  - Creé el repositorio público `callejeros_app` con `main` y `develop`.
  - Configuré GitHub: solo *merge commit*, `develop` por defecto, protección de secretos y un ruleset que protege `main` y `develop` (sin push directo, PR con aprobación del dueño del código).
  - Armé el tablero Kanban con sus columnas, etiquetas de área y módulo, e hitos v0.1 a v1.0.
  - Agregué `CODEOWNERS`, las plantillas de PR y de tarjeta, el control de commits con `commitlint` en GitHub Actions, el README inicial y `.env.example`.
- **Decisiones tomadas:** soy el administrador del repo y mi aprobación es obligatoria en los PR de los demás; las ramas no se borran al mergear.
- **Problemas y cómo los resolví:** sin organización de GitHub no se puede restringir quién mergea; lo resolví exigiendo la aprobación del dueño del código con `CODEOWNERS`.
- **Pendiente:** invitar a Ulises y Leandro; cargar las tarjetas del orden de trabajo; sumar el control de commits como requisito del ruleset.
- **PR:** —
- **IA usada:** Claude Code — para configurar GitHub por consola y redactar los archivos.

## 2026-11-16 — Diseño del modelo de datos (DB-01)

- **Tarjeta:** #3 (DB-01), dividida en #43 (DB-01a), #44 (DB-01b) y #45 (DB-01c)
- **Rama:** feature/43-modelo-datos-cuentas, feature/44-modelo-datos-adopcion, feature/45-modelo-datos-comunidad
- **Área:** db, docs
- **Qué hice:**
  - Dividí la épica en tres sub-tarjetas (cuentas; adopción y colaborar; comunidad, índices y vista general) y las cargué como sub-issues de la #3.
  - Diseñé el modelo completo en el README con diagramas Mermaid `erDiagram`: convenciones comunes (`BaseModel` con `created_at`, `updated_at` e `is_active`), 18 tablas, restricciones de la base, índices de búsqueda y filtros, y una vista general con todas las relaciones.
  - Sumé como criterio en #5 (BK-02) y #21 (FR-03) el mínimo de 6 caracteres de la contraseña con su mensaje de error, y en #19 (FR-01) el Dockerfile del front.
  - Practiqué trabajar con dos PR abiertos a la vez: abrí DB-01c antes del merge de DB-01b y resolví el conflicto del README con `git merge develop`.
- **Decisiones tomadas:**
  - Baja lógica con `is_active` (lo que conozco; además coincide con el campo del usuario de Django).
  - Tablas de catálogo e historial donde suman: `Role`, `UserStatusLog` (baja por el usuario o por un Admin, y quién), `UserRoleLog`, `PetStatusLog` y `ProductStatusLog`. Quién hizo algo se guarda como clave foránea, no como nombre.
  - Salud de la mascota en una tabla aparte (`PetHealth`, uno a uno); comentarios de alertas y noticias en una sola tabla con un `CHECK`.
  - Favoritos en la base y no en el navegador (sincroniza entre dispositivos; lo pide el alcance).
  - El contacto de una solicitud aprobada sale de quien publicó la mascota, y Staff escribe el punto de encuentro (`meeting_point`).
  - Contraseña de mínimo 6 caracteres.
  - Diagramas en Mermaid dentro del README (se actualizan con texto y se ven en el PR).
- **Problemas y cómo los resolví:** el conflicto entre DB-01b y DB-01c mostró cinco bloques entrecruzados porque los diagramas se parecen; lo resolví dejando los dos bloques completos y verificando con el conteo de líneas que no se perdiera nada.
- **Pendiente:** — (los modelos se programan en cada tarjeta de back siguiendo este diseño)
- **PR:** #46, #47, #48
- **IA usada:** Claude Code — para proponer el diseño, explicar cada decisión y resolver el conflicto conmigo.

## 2026-11-17 — Proyecto base del backend (BK-01)

- **Tarjeta:** #4 (BK-01), dividida en #49 (BK-01a), #50 (BK-01b) y #51 (BK-01c)
- **Rama:** feature/49-proyecto-django, feature/50-calidad-ruff-pytest-ci, feature/51-docker-backend
- **Área:** back, test, devops, docs
- **Qué hice:**
  - Creé el proyecto Django 5.2 + DRF en `backend/` con uv y Python 3.13, con la configuración por `.env` (`django-environ`), CORS limitado al front, idioma `es-ar` y hora de Córdoba.
  - Agregué la app `core` con el `BaseModel` del diseño, incluido `deactivate()` para escribir la baja lógica una sola vez.
  - Configuré ruff y pytest, escribí 4 tests de `BaseModel` y un workflow de GitHub Actions que corre linter y tests en cada PR. Lo sumé como control obligatorio en la protección de `main` y `develop`.
  - Agregué `backend/Dockerfile`, `.dockerignore` y `docker-compose.yml`, y documenté en el README cómo levantar todo o cada parte, con y sin Docker.
- **Decisiones tomadas:**
  - Sin `requirements.txt`: `pyproject.toml` + `uv.lock` son la única lista de dependencias (se puede exportar si hace falta).
  - Cada tarjeta instala las librerías que usa (JWT, Swagger, filtros e imágenes llegan con BK-02 en adelante).
  - Un Dockerfile por parte y un `docker-compose.yml` en la raíz, porque el front y el back se hostean por separado.
  - El control del CI corre en todos los PR (no solo en los del back) para poder ser obligatorio.
  - No correr `migrate` hasta BK-02, porque el usuario propio tiene que existir antes de la primera migración.
- **Problemas y cómo los resolví:**
  - uv no pudo crear un acceso directo de Python en Windows; lo borré y uv usa la carpeta real de Python 3.13.
  - El CI falló porque `setup-uv@v10` no existe como etiqueta corta; lo arreglé fijando `v10.3.3` en un commit `fix(ci)`.
  - Docker Desktop estaba instalado pero apagado; lo abrí y probé la imagen, el compose y los tests dentro del contenedor.
- **Pendiente:** BK-02 (usuarios, roles y JWT) queda habilitada. El front de Docker y del README se completa en FR-01.
- **PR:** #52, #53, #54
- **IA usada:** Claude Code — para armar el proyecto paso a paso, explicar cada herramienta y probarlo.

## 2026-11-17 — Proyecto base del frontend (FR-01)

- **Tarjeta:** #19 (FR-01), dividida en #56 (FR-01a), #57 (FR-01b), #58 (FR-01c) y #59 (FR-01d)
- **Rama:** feature/56-proyecto-next, feature/57-calidad-front, feature/58-cliente-api, feature/59-plantilla-pr-comparacion, feature/59-docker-front
- **Área:** front, test, devops, docs
- **Qué hice:**
  - Creé el proyecto Next 16 con React 19, TypeScript estricto y Tailwind 4 en `frontend/`, con el tema del maquetado (colores, sombras, modo oscuro por clase) y las fuentes Inter y Poppins con `next/font`.
  - Configuré ESLint, Prettier (con orden automático de clases de Tailwind), Vitest y Testing Library, y un workflow de GitHub Actions para el front, que sumé como tercer control obligatorio en la protección de `main` y `develop`.
  - Armé el cliente de la API: una sola forma de llamar al back, con errores en un formato único (aviso general y errores por campo) y 11 tests. El front lee el mismo `.env` de la raíz que el back.
  - Agregué el Dockerfile del front y su servicio en el `docker-compose.yml`: back y front se levantan juntos o por separado.
  - Sumé a la plantilla de PR la sección "Comparación con el maquetado".
  - Actualicé el contexto de las IAs: Tailwind 4 con tabla de equivalencias, comparación obligatoria con el maquetado, aviso de Next 16 y la versión 2026-11-17.
- **Decisiones tomadas:**
  - Tailwind 4 y no 3 como el maquetado; decidido ahora porque migrar después obliga a revisar todas las pantallas y genera conflictos en las ramas de todos. El responsive y el mobile first no cambian.
  - La tabla de equivalencias de clases (3 → 4) vive en `contexto-ia/producto/02-diseno.md`, que es lo que leen las IAs; el README no la repite.
  - Cada pantalla se compara con su HTML del maquetado (375px y escritorio, claro y oscuro, estados) y el PR lista las diferencias. Sin capturas: reviso yo a mano.
  - Desactivé el `AGENTS.md` que genera Next 16 para que las IAs lean un solo archivo de reglas.
  - La API del back va a vivir bajo `/api/` (lo sumé como criterio en #5).
  - En Docker, el front usa `--watch` en lugar de un volumen espejo.
- **Problemas y cómo los resolví:**
  - La tabla de equivalencias tenía errores (nombre de `flex-shrink-0`, color por defecto de `ring`) y la receta de foco usaba `outline-none`; los corregí con la revisión del contexto.
  - Las fuentes con `@theme` normal podían quedar en la fuente genérica sin error; las pasé a `@theme inline`.
  - Vitest 5 pedía los tipos de Node 22 y el proyecto traía los de 20; los actualicé.
  - La verificación de tipos fallaba en el CI porque Next genera tipos dentro de `.next`; el script corre `next typegen` antes.
  - En Windows, Next no veía los cambios dentro de Docker; lo resolví con `docker compose --watch` (los cambios se ven en unos 2 segundos).
- **Pendiente:** pasarles `AGENTS.md` y `contexto-ia/` a Ulises y Leandro. Quedan habilitadas BK-02 (usuarios, roles y JWT) y FR-02 (layout).
- **PR:** #60, #61, #62, #63, #64
- **IA usada:** Claude Code — para armar el front paso a paso, explicar cada decisión, revisar el contexto de las IAs y probar todo en el navegador y en Docker.

## 2026-11-17 — Cierre de sesión: Wiki, capturas y plan de la base

- **Tarjeta:** — (planificación). Cambios de criterios en #5, #6, #8, #10, #11, #12, #13, #14, #15, #16 y #37 (DB-02)
- **Rama:** feature/37-bitacora-cierre-sesion (solo esta entrada)
- **Área:** docs, db
- **Qué hice:**
  - Probé la Wiki de GitHub con una versión de ejemplo: portada, "Cómo trabajamos", "Cronología del proyecto" con capturas de FR-01 y BK-01, barra lateral y pie de página.
  - Armé una carpeta personal de capturas del avance (`docs/capturas/`, ignorada solo en mi compu), nombradas por número de tarjeta como si fueran versiones.
  - Redefiní cómo se puebla la base: cada tarjeta de back suma sus datos de prueba a un comando `seed` y DB-02 pasa a revisarlo y completarlo. Actualicé 11 tarjetas y el plan del grupo.
  - Corregí en las tarjetas BK-03 y BK-07 los nombres de los estados (en inglés, como el diseño de la base).
  - Comparé las 37 tarjetas abiertas con `orden-de-trabajo.md`: coinciden en alcance.
  - Probé el acuerdo de revisión: Ulises aprobó y mergeó un PR mío.
- **Decisiones tomadas:**
  - Solo los 4 roles (`Role`) se cargan con una migración de datos: es la única tabla de catálogo. Los datos de prueba van en el comando `seed`, nunca en migraciones (correrían también en producción y en los tests). El primer Admin se crea con `createsuperuser`, sin contraseñas en el código.
  - Las capturas son personales; la Wiki se trabaja directo en su propio repositorio.
  - No hace falta una regla obligatoria para que las IAs lean la tarjeta: alcanza con que el plan y las tarjetas no se contradigan, y con que cada integrante le pase la tarjeta a su IA al empezar.
  - Acuerdo del equipo: Ulises y Leandro me avisan al terminar, yo reviso, apruebo y mergeo; en una emergencia se aprueban entre ellos.
- **Problemas y cómo los resolví:**
  - La tabla de la portada de la Wiki no mostraba los enlaces (el `|` de los enlaces de la Wiki corta la tabla); los cambié por enlaces comunes.
  - Una captura de 375px salió cortada (el navegador sin ventana no achica a menos de unos 500px); la volví a sacar con el navegador integrado.
- **Pendiente:** pasarles `AGENTS.md` y `contexto-ia/` (versión 2026-11-17) a Ulises y Leandro; que Leandro acepte la invitación; arrancar BK-02 y FR-02.
- **PR:** este
- **IA usada:** Claude Code — para armar la Wiki paso a paso, revisar el plan contra las tarjetas y actualizar las tarjetas en GitHub.

## 2026-11-17 — Cambio de convención de nombres de ramas y tarjeta GE-01

- **Tarjeta:** #67 (GE-01, gestión y documentación del proyecto)
- **Rama:** feature/ge01-67-convencion-ramas
- **Área:** docs, devops
- **Qué hice:**
  - Cambié el formato de las ramas de `feature/<n°>-<descripción>` a `feature/<épica>-<n°>-<descripción>`, para que queden agrupadas por épica al ordenarlas.
  - Creé la tarjeta permanente GE-01 (#67) para el trabajo de gestión que no es de ninguna funcionalidad.
  - Renombré en GitHub las ramas existentes (los commits no cambian; los commits de merge y los PR conservan el nombre viejo):

    | Nombre viejo | Nombre nuevo |
    | :--- | :--- |
    | `feature/43-modelo-datos-cuentas` | `feature/db01-43-modelo-datos-cuentas` |
    | `feature/44-modelo-datos-adopcion` | `feature/db01-44-modelo-datos-adopcion` |
    | `feature/45-modelo-datos-comunidad` | `feature/db01-45-modelo-datos-comunidad` |
    | `feature/49-proyecto-django` | `feature/bk01-49-proyecto-django` |
    | `feature/50-calidad-ruff-pytest-ci` | `feature/bk01-50-calidad-ruff-pytest-ci` |
    | `feature/51-docker-backend` | `feature/bk01-51-docker-backend` |
    | `feature/56-proyecto-next` | `feature/fr01-56-proyecto-next` |
    | `feature/57-calidad-front` | `feature/fr01-57-calidad-front` |
    | `feature/58-cliente-api` | `feature/fr01-58-cliente-api` |
    | `feature/59-docker-front` | `feature/fr01-59-docker-front` |
    | `feature/19-bitacora-fr01` | `feature/fr01-19-bitacora` |
    | `feature/37-bitacora-cierre-sesion` | `feature/ge01-67-bitacora-cierre-sesion` |

    `feature/1-configuracion-repo` quedó igual: es anterior al tablero. Las ramas `feature/4-bitacora-db01-bk01` y `feature/59-plantilla-pr-comparacion` ya no existían en GitHub; sus commits están en `develop`.
  - Actualicé la regla en el README, la plantilla de PR, la guía de la bitácora y el contexto de las IAs (`AGENTS.md`, `01-reglas-de-la-consigna.md`, `flujo-de-trabajo.md`, `orden-de-trabajo.md`, `decisiones.md`; versión 2026-11-17c).
  - Agregué un control automático (`nombre de rama`, en `.github/workflows/branch-name.yml`) que falla si la rama del PR no sigue el formato. Lo probé con 16 nombres válidos e inválidos.
- **Decisiones tomadas:**
  - El código de la épica va primero (`db01`, `bk02`, `fr02`, `ge01`) y después el número de la sub-tarjeta, que es la que cierra el PR.
  - Renombrar ahora y no más adelante: hoy eran 12 ramas y nadie más había empezado.
  - Las entradas viejas de esta bitácora no se editan (regla del grupo): la tabla de arriba es la referencia entre nombres viejos y nuevos.
  - El trabajo de gestión va en GE-01 con `Refs #67` (no `Closes`), y no con un código inventado, para mantener la trazabilidad entre el tablero y los PR que pide la consigna.
- **Problemas y cómo los resolví:** la bitácora de cierre anterior usaba el número de DB-02 sin ser de esa tarjeta; ahora esa rama pertenece a GE-01.
- **Pendiente:** pasarles a Ulises y Leandro `AGENTS.md` y `contexto-ia/` (versión 2026-11-17b) y pedirles que corran `git fetch --prune`.
- **PR:** este
- **IA usada:** Claude Code — para proponer la convención, renombrar las ramas y actualizar las reglas.

## 2026-11-19 — Revisión de PR, estado de carga y arreglo de la carga del `.env` en el front

- **Tarjeta:** #77 (BF-01, bugfix y correcciones chicas)
- **Rama:** bugfix/bf01-77-carga-env-raiz-front
- **Área:** front, devops, docs
- **Qué hice:**
  - Revisé las correcciones del PR #88 (BK-03a, Ulises) y los PR #92 (FR-03a, login y rutas protegidas) y #93 (FR-03b, registro) de Leandro, probando cada uno en una copia aparte del repo.
  - Definí el **estado de carga** (no está en el maquetado): un único componente compartido `LoadingScreen` para toda espera de datos, y botones deshabilitados con el texto en gerundio al enviar. Lo agregué al contexto de las IAs y como criterio en las tarjetas del front que cargan datos (#23 a #36) y en #89.
  - Arreglé `frontend/next.config.ts`: con `npm run dev` fuera de Docker, el front no leía el `.env` de la raíz y faltaban `NEXT_PUBLIC_API_URL` y el código `MOCK_VERIFICATION_CODE`. Ahora `loadEnvConfig` fuerza la lectura (`forceReload`).
- **Decisiones tomadas:**
  - `LoadingScreen` de página completa con `min-h-[60vh]`, para que el pie no suba mientras carga. Los *skeletons* quedan anotados como idea para el final del proyecto.
  - El enmascarado del teléfono del registro (`+54 •••• 456`) se queda así aunque muestre menos dígitos que el maquetado, porque da más privacidad.
- **Problemas y cómo los resolví:**
  - Next lee `frontend/` antes de cargar `next.config.ts` y `@next/env` reusa esa lectura, así que la segunda llamada no hacía nada. Lo reproduje con un script y lo comprobé con `npm run dev`: con el arreglo llegan las variables y el registro muestra el código `8596`.
  - A mi `.env` le faltaba `MOCK_VERIFICATION_CODE` (se agregó al `.env.example` el 2026-11-18); lo agregué y avisé a Ulises y Leandro que revisen el suyo.
- **Pendiente:** que Ulises y Leandro actualicen su `.env` y hagan `git pull` cuando se mergee este PR.
- **PR:** este
- **IA usada:** Claude Code — para revisar y probar los PR, definir el estado de carga y encontrar y arreglar el error de la carga del `.env`.

## 2026-11-20 — Cierre de la versión v0.1: README y capturas

- **Tarjeta:** #67 (GE-01, gestión)
- **Rama:** feature/ge01-67-version-v01
- **Área:** docs
- **Qué hice:**
  - Comprobé que el hito v0.1 está completo (42 tarjetas cerradas, ninguna abierta) y preparé el pase de `develop` a `main`, como pide la consigna al cerrar cada hito.
  - Agregué al README las **cuentas de prueba** del `seed` (una por rol, con lo que permite probar cada una) y el código de verificación maquetado (`MOCK_VERIFICATION_CODE`, `8596` por defecto).
  - Agregué la sección **Versiones** (qué trae cada hito y en qué estado está) y la versión actual arriba de todo.
  - Completé los usuarios de GitHub de Ulises y Leandro en la tabla del equipo.
  - Saqué las capturas de FR-03 (login en celular, claro y oscuro, con errores de validación, registro, recuperar y escritorio) para la Wiki.
- **Decisiones tomadas:**
  - La tabla de cuentas no muestra una contraseña real: remite a `SEED_USER_PASSWORD` del `.env` y da el valor de ejemplo del `.env.example`, que ya es público.
  - BK-03a (modelos de mascotas) ya está en `develop` y entra en la v0.1 como adelanto de v0.2: funciona sola, y el flujo es pasar `develop` entera a `main`.
  - La Wiki se arma después de definir entre todos sus secciones.
- **Problemas y cómo los resolví:** en las capturas del front aparecía el botón de desarrollo de Next; las saqué sobre la versión de producción (`next build` + `next start`).
- **Pendiente:** PR `develop` → `main`, etiqueta `v0.1`, Release, cerrar el hito y armar la Wiki.
- **PR:** este
- **IA usada:** Claude Code — para revisar el hito, redactar el README y sacar las capturas.

## 2026-11-22 — Revisión de publicaciones por Staff: aprobar y rechazar (BK-06a)

- **Tarjeta:** #103 (BK-06a, sub-tarjeta de la épica #9, BK-06)
- **Rama:** feature/bk06-103-aprobar-rechazar-publicaciones
- **Área:** back, test, docs
- **Qué hice:**
  - Dividí la épica BK-06 (#9) en tres sub-tarjetas: aprobar y rechazar (#103), validar el caso urgente (#104) y la cola de revisión del panel (#105). Me asigné la épica y la #103 y las pasé a "En curso".
  - Armé el **flujo de revisión reutilizable** (`ReviewWorkflow` en `apps/core/review.py`): controla el rol, el estado, el motivo y el historial en un solo lugar. Las mascotas lo usan con `PetReviewWorkflow`; los productos (BK-12, #15) lo van a usar con una clase hija de pocas líneas, que dejé de ejemplo en el código.
  - Agregué los endpoints `POST /api/pets/{id}/approve/` y `POST /api/pets/{id}/reject/`, solo para Staff y Admin.
  - El Admin publica mascotas sin revisión y, si marca "urgente", queda validado.
  - Una mascota rechazada ya no se puede editar ni cambiar sus fotos (sí darla de baja).
  - Tests de servicios y de endpoints: permisos por rol, cambios de estado válidos e inválidos, historial, catálogo y Swagger. Actualicé Swagger y el README.
- **Decisiones tomadas:**
  - Una clase base con clases hijas para el flujo, en lugar de funciones sueltas o una tabla de historial genérica: no toca la base, deja configurado cada caso en un lugar y tiene ganchos (`on_approved`, `on_rejected`) para enchufar las notificaciones de BK-08 (#11).
  - Endpoints separados `/approve/` y `/reject/`, igual que `/adopt/`. Si la mascota no está en revisión, devuelve `400`.
  - El motivo es opcional; si Staff rechaza sin escribir nada, se guarda uno genérico ("Tu publicación no fue aprobada porque no cumple con las pautas de Callejeros Río Cuarto."), para no darle explicaciones a los trolls.
  - Siguen revisándose **todas** las publicaciones (no solo las urgentes): protege al catálogo de estafas y de venta de animales.
  - **Solo el Admin publica sin revisión** (Staff, Refugio verificado y Miembro pasan por revisión). Staff puede aprobar su propia publicación; queda en el historial y anotado en el código.
  - Una rechazada es final: para volver a intentar se carga de nuevo. El autor va a recibir el motivo por notificación (BK-08).
  - Las decisiones nuevas quedaron en el contexto de las IAs (`decisiones.md` y `03-reglas-de-negocio.md`) y en los criterios de la #103.
- **Problemas y cómo los resolví:** si dos personas de Staff revisan la misma mascota a la vez, la segunda podía pisar a la primera; el flujo bloquea la fila mientras revisa (`select_for_update`) y la segunda recibe el error.
- **Corrección de una entrada anterior:** en la entrada del 2026-11-20 (cierre de la v0.1) escribí "42 tarjetas cerradas", pero eran **27 tarjetas**; las otras 15 eran PR.
- **Pendiente:** abrir el PR de la #103 y dejar los avisos en la #15 (productos) y la #11 (notificaciones). Después, BK-06b (#104) y BK-06c (#105).
- **PR:** pendiente
- **IA usada:** Claude Code — para proponer la división y las opciones de diseño, escribir el código y los tests, y redactar la documentación.

## 2026-11-22 — Revisión de publicaciones por Staff: validar el caso urgente (BK-06b)

- **Tarjeta:** #104 (BK-06b, sub-tarjeta de la épica #9, BK-06)
- **Rama:** feature/bk06-104-validar-caso-urgente
- **Área:** back, test, docs
- **Qué hice:**
  - Mergeé el PR #106 (BK-06a) y arranqué la segunda sub-tarjeta de BK-06.
  - Agregué el servicio `set_pet_urgency` y el endpoint `POST /api/pets/{id}/urgency/` (solo Staff y Admin) para validar o quitar la validación del "caso urgente" que pide quien publica.
  - Tests del endpoint y del servicio: permisos por rol, casos válidos e inválidos, historial, efecto en la insignia y en el filtro `urgent` del catálogo, y Swagger. Actualicé Swagger y el README.
- **Decisiones tomadas:**
  - Un solo endpoint que recibe `validated` (`true` o `false`), en lugar de dos rutas: es un sí/no y permite también quitar la validación cuando el animal deja de estar en riesgo.
  - Se puede usar en mascotas `in_review` (al revisar) o `published` (si la situación cambia después). No en adoptadas ni rechazadas, ni si quien publicó no pidió urgencia.
  - Cada cambio queda en `PetStatusLog` con el mismo estado antes y después y una nota, sin tocar la base, para tener todo el historial de la revisión en un solo lugar.
  - Pedir el valor que ya tiene responde `200` sin cambios ni registro, para que un doble clic no duplique el historial.
  - El servicio reusa `can_review` del flujo de revisión, así "quién revisa" se define en un solo lugar.
- **Problemas y cómo los resolví:** ninguno.
- **Pendiente:** PR de la #104; después, BK-06c (#105), la cola de revisión del panel.
- **PR:** pendiente
- **IA usada:** Claude Code — para proponer las opciones de diseño, escribir el código y los tests, y redactar la documentación.

## 2026-11-22 — Revisión de publicaciones por Staff: cola de revisión del panel (BK-06c)

- **Tarjeta:** #105 (BK-06c, sub-tarjeta de la épica #9, BK-06)
- **Rama:** feature/bk06-105-cola-revision-panel
- **Área:** back, test, docs
- **Qué hice:**
  - Mergeé el PR #107 (BK-06b) y arranqué la última sub-tarjeta de BK-06.
  - Agregué el servicio `get_review_queue_queryset` y el endpoint `GET /api/pets/review-queue/` (solo Staff y Admin): la lista paginada de las mascotas que esperan revisión, que va a usar la pantalla del panel de Staff (FR-10, #28).
  - Tests del endpoint y del servicio: contenido, orden, datos de la ficha de gestión, paginación, cola vacía, que una aprobada sale de la cola, permisos por rol y Swagger. Actualicé Swagger y el README.
- **Decisiones tomadas:**
  - Ruta `/api/pets/review-queue/`, junto a los demás endpoints de mascotas (como `/mine/`), en lugar de una sección `/api/staff/` aparte o de reusar el catálogo público (que podría exponer `contact_phone`).
  - Orden: primero las que pidieron caso urgente y, dentro de cada grupo, la más vieja primero, como una fila de atención.
  - Sin filtros por ahora (con pocas pendientes por día alcanza con el orden); quedó comentado en el código cómo sumarlos si FR-10 los necesita.
  - Cada mascota se devuelve con `PetManageSerializer`, la misma ficha de gestión que devuelven `/approve/`, `/reject/` y `/urgency/`, para no repetir código y que el front reciba siempre la misma forma.
- **Problemas y cómo los resolví:** para probar el orden por antigüedad, `created_at` se completa solo al crear (`auto_now_add`); en los tests lo ajusté después de crear cada mascota.
- **Pendiente:** PR de la #105 y, al mergearlo, cerrar la épica BK-06 (#9).
- **PR:** pendiente
- **IA usada:** Claude Code — para proponer las opciones de diseño, escribir el código y los tests, y redactar la documentación.

## 2026-11-23 — Fotos de las mascotas visibles en desarrollo (BF-01)

- **Tarjeta:** #77 (BF-01, bugfix y correcciones chicas)
- **Rama:** bugfix/bf01-77-servir-media-en-desarrollo
- **Área:** back, test, docs
- **Qué hice:**
  - Revisé los PR #113 y #114 (BK-07b y su corrección), #117 y #120 (BK-05a y BK-05b) y #121 (FR-07a).
  - Al revisar el #121 apareció que, levantando el proyecto, ninguna foto se veía: `/media/...` respondía 404 porque `config/urls.py` no tenía la ruta para servir las fotos subidas.
  - Agregué esa ruta en `backend/config/urls.py`, activa solo con `DEBUG`, y dos tests: en desarrollo la foto responde 200 y, con `DEBUG` apagado, Django no la sirve.
  - Probé con el back levantado: las fotos de Loki y las del catálogo responden 200 y se ven en el navegador.
- **Decisiones tomadas:**
  - Servir las fotos desde Django solo en desarrollo, como recomienda Django: en producción las tiene que servir el servidor web.
  - Mantener las reglas de BK-07: se pueden aprobar varias solicitudes para la misma mascota (aprobar habilita a conocerla, no la entrega) y Staff puede aprobar su propia solicitud (queda registrado quién la aprobó).
- **Problemas y cómo los resolví:** `config/urls.py` lee `DEBUG` una sola vez, al importarse; en los tests recargo el módulo después de cambiar `DEBUG`.
- **Pendiente:** PR de este arreglo con `Refs #77`; aprobar el #120 cuando Ulises suba la corrección del filtro `?favorites=false`.
- **PR:** pendiente
- **IA usada:** Claude Code — para revisar y probar los PR de Ulises y Leandro, y escribir el arreglo, sus tests y esta entrada.

## 2026-11-23 — Inicio: portada con carrusel institucional y secciones fijas (FR-05a)

- **Tarjeta:** #123 (FR-05a, sub-tarjeta de la épica #23, FR-05)
- **Rama:** feature/fr05-123-portada-inicio
- **Área:** front, test
- **Qué hice:**
  - Tomé la épica FR-05 (Inicio), revisé el maquetado, lo que ya había en develop y el endpoint `GET /api/pets/`, y la dividí en dos sub-tarjetas: FR-05a (#123, portada fija) y FR-05b (#124, mascotas y contador desde la API).
  - Reemplacé el inicio provisorio por la portada de `index.html`: carrusel institucional de 3 slides (se desliza con el dedo, puntitos de 44px, flechas desde tablet, autoavance cada 6 s que se pausa con el mouse o el foco y no corre con movimiento reducido), "Sobre Nosotros" y "¿Cómo podés colaborar hoy?".
  - Bajé las 4 fotos de Unsplash del maquetado a `frontend/public/images/inicio/`, con un comentario en el código que dice que son de prueba y qué muestra cada una.
  - Tests con Vitest del carrusel (flechas, puntitos, deslizar, autoavance, pausa y movimiento reducido) y de la portada (textos y enlaces).
  - Comparé con el maquetado en 375px y escritorio, claro y oscuro, midiendo altos y colores en las dos páginas.
- **Decisiones tomadas:**
  - El "carrusel de mascotas" de la tarjeta era un error: el carrusel del inicio es el institucional del maquetado, y las mascotas van en "Adoptá un Callejero" (FR-05b). Se corrige en #23 y en `contexto-ia/` en FR-05b.
  - "+150 Mascotas adoptadas" queda como dato institucional fijo, a modo de publicidad; en FR-05b se suma un recuadro "Mascotas en adopción" con el número real.
  - En escritorio, FR-05b va a mostrar 3 mascotas más la tarjeta "Explorar Catálogo" (4 columnas); en el celular y en tablet, 2.
  - Botones naranjas y verdes un tono más oscuros que el maquetado (`orange-700`, `emerald-700`) por contraste, como pide `02-diseno.md`.
- **Problemas y cómo los resolví:** Tailwind 4 aplica `leading-relaxed` / `leading-tight` aunque haya `sm:text-*` después (en Tailwind 3 ganaba el tamaño del breakpoint): el título del carrusel quedaba 24px más alto en escritorio. Lo igualé con clases de alto de línea explícitas por breakpoint.
- **Pendiente:** FR-05b (#124): mascotas desde la API, contador, estados de carga, error y vacío, funciones reutilizables y corrección del criterio en #23 y `contexto-ia/`.
- **PR:** pendiente
- **IA usada:** Claude Code — para revisar el maquetado y el back, proponer la división, escribir el código y los tests, y comparar con el maquetado en el navegador.

## 2026-11-23 — Inicio: últimas mascotas y contador desde la API (FR-05b)

- **Tarjeta:** #124 (FR-05b, sub-tarjeta de la épica #23, FR-05)
- **Rama:** feature/fr05-124-mascotas-inicio
- **Área:** front, test, docs
- **Qué hice:**
  - Mergeé el PR #125 (FR-05a) y arranqué la segunda sub-tarjeta.
  - Sección "Adoptá un Callejero" con las 3 mascotas publicadas más nuevas de `GET /api/pets/`: 2 en el celular y en tablet, 3 más "Explorar Catálogo" en escritorio. Con `LoadingScreen` mientras carga, el mensaje del cliente de la API si falla y "Todavía no hay mascotas publicadas. ¡Volvé pronto!" si no hay.
  - Recuadro "Mascotas en adopción" en "Sobre Nosotros" con el total real de publicadas, tomado del mismo pedido (`count`); muestra una raya mientras carga o si falla.
  - Piezas reutilizables para el catálogo (FR-06): `fetchPets`, `PaginatedResponse`, las funciones de `lib/pets/format.ts`, `PetSociabilityTag` y `buildPet` para tests. Quedaron anotadas en la tarjeta #24 y en `contexto-ia/producto/02-diseno.md`.
  - Corregí el criterio "carrusel de mascotas" en #23 y en `05-pantallas-y-recorridos.md`: el carrusel del inicio es el institucional.
  - Tests con Vitest del pedido, las funciones de formato, la tarjeta, la sección y la página (carga, contenido, error, vacío y contador). Comparé con el maquetado en 375px y escritorio, con datos reales del `seed` y con el back apagado.
- **Decisiones tomadas:**
  - Un solo pedido para las mascotas y el contador (sin cambios en el back): la API devuelve 12 y el inicio muestra las 3 primeras.
  - Tarjeta propia del inicio (`PetPreviewCard`), distinta de la del catálogo, pero con las funciones y la etiqueta compartidas.
  - Etiqueta "Salvaje" en ámbar con texto oscuro y "Sociable" en `emerald-700`, por contraste (el maquetado usaba rojo y `emerald-600`).
  - "Sin castrar" cuando no está castrada, igual que la insignia del servidor.
- **Problemas y cómo los resolví:** para ver el error en el navegador apagué el back un momento; para el vacío y la carga alcanzó con los tests.
- **Pendiente:** PR de la #124 y, al mergearlo, cerrar la épica #23.
- **PR:** pendiente
- **IA usada:** Claude Code — para escribir el código y los tests, comparar con el maquetado y actualizar las tarjetas y la documentación.

## 2026-11-23 — Test frágil del título de la ficha (BF-01)

- **Tarjeta:** #77 (BF-01, bugfix y correcciones chicas)
- **Rama:** bugfix/bf01-77-test-titulo-ficha
- **Área:** test
- **Qué hice:**
  - En el CI del PR #126 (FR-05b) falló un test de la ficha de mascota (`PetDetailView.test.tsx`, de FR-07a) que no tenía relación con el cambio: esperaba el título de la pestaña "Loki — Adoptá un Callejero — Callejeros Río Cuarto" y encontraba todavía "Ficha de Mascota — Callejeros Río Cuarto".
  - Volví a correr el control (salió en verde) y corregí el test: ahora también espera con `waitFor` a que cambie el título.
- **Decisiones tomadas:** arreglarlo en BF-01 y no en el PR del inicio, porque es de otra tarjeta y de otro integrante. Solo cambia el test, no el componente.
- **Problemas y cómo los resolví:** el título lo cambia un efecto que corre después de dibujar el nombre; en una máquina lenta, el test lo revisaba antes. En local no fallaba nunca.
- **Pendiente:** que Leandro actualice develop para tener el test corregido.
- **PR:** pendiente
- **IA usada:** Claude Code — para encontrar la causa del fallo en el CI, corregir el test y escribir esta entrada.

## 2026-11-24 — Cuestionario de adopción ampliado en el back (FR-09a)

- **Tarjeta:** #141 (FR-09a, sub-tarjeta de la épica #27, FR-09)
- **Rama:** feature/fr09-141-cuestionario-ampliado-back
- **Área:** back, db, test, docs
- **Qué hice:**
  - Definí el cuestionario de adopción con la IA. Primero lo comparé con el maquetado y con lo que ya hacía el back (BK-07). Después investigamos formularios de refugios y protectoras y guías de ASPCA y Best Friends, y armamos uno más completo.
  - Dividí la épica #27 en tres sub-tarjetas: back (#141), página de respuesta (#142) y cuestionario en la ficha (#143). Cambié el criterio de #27 y dejé comentarios en #29, #11 y #26 sobre las notificaciones y el teléfono al publicar.
  - Actualicé en local `contexto-ia/` (01, 03, 04, 05, 05b, 06 y `decisiones.md`) y anoté dos ideas en la ToDo List: "Obtener cuenta refugio" y punto de encuentro fijado por quien publica.
  - Cuestionario de 4 bloques en `AdoptionRequest`, con migración nueva, reglas en la base, validaciones en el servicio (alquiler, castración según la mascota y casillas de compromiso), serializer, Swagger, seed y tests.
  - Saqué el punto de encuentro: aprobar ya no pide datos (migración que borra `meeting_point`).
  - Campo `shelter_public_address` en `User` (migración nueva). El adoptante aprobado lo ve solo si quien publicó es Refugio verificado y lo cargó.
  - README: endpoints de adopción y diagrama entidad-relación.
- **Decisiones tomadas:**
  - El cuestionario del maquetado era una muestra: el nuevo pregunta por la vivienda (propia o alquilada), las protecciones, quiénes viven, la experiencia, las horas solo, dónde vive, quién lo cuida en viajes y qué haría si no puede seguir, más compromisos de castración, seguimiento, avisar antes de darlo y veracidad. Se dejaron afuera las preguntas invasivas (ingresos, estado civil, DNI y similares).
  - Sin punto de encuentro: los voluntarios no tienen tiempo de organizarlo. El adoptante recibe el teléfono de la publicación y coordinan entre ellos, con un aviso de encontrarse en un lugar público.
  - La dirección del refugio es un campo aparte y no la de la cuenta, porque muchos refugios funcionan en una casa particular.
  - Las solicitudes viejas (solo datos de prueba) quedan con textos vacíos y casillas en verdadero al migrar.
- **Problemas y cómo los resolví:**
  - `makemigrations` pedía valores por defecto para los campos nuevos, así que escribí la migración del cuestionario a mano y comprobé con `makemigrations --check` que coincide con el modelo.
  - No hay admin de Django para usuarios: por ahora la dirección del refugio se carga desde el seed.
  - La suite del back tarda unos 12 minutos: la corrí en segundo plano.
- **Pendiente:** PR de la #141; después, FR-09b (#142) y FR-09c (#143).
- **PR:** pendiente
- **IA usada:** Claude Code — para comparar el maquetado con el back, investigar cuestionarios de adopción, proponer las decisiones y la división, escribir el código, las migraciones y los tests, y actualizar la documentación.

## 2026-11-24 — Página de respuesta a la solicitud de adopción (FR-09b)

- **Tarjeta:** #142 (FR-09b, sub-tarjeta de la épica #27, FR-09)
- **Rama:** feature/fr09-142-respuesta-solicitud
- **Área:** front, test
- **Qué hice:**
  - Publiqué en Discussions (categoría "Decisiones/Cambios", #146) el cuestionario nuevo y lo que cambia al aprobar, y lo enlacé desde el PR #144.
  - Ruta `/solicitudes/[id]` con sesión obligatoria (`RequireAuth`), `LoadingScreen` mientras carga y el mensaje de `errors.ts` con "Intentar de nuevo" si falla.
  - Tres estados, iguales al maquetado: en revisión; aprobada (contacto de quien publicó con su insignia, "📞 Llamar para coordinar", la dirección pública si es un refugio verificado con "🗺️ Ver en el mapa", aviso de seguridad y próximos pasos) y desaprobada (motivo del moderador y enlaces). Página de "No encontramos esa solicitud".
  - Hook `usePollWhileVisible`: en revisión vuelve a consultar cada 60 s solo con la pestaña visible y al volver a ella, y corta cuando llega la respuesta.
  - Saqué la validación de IDs de ruta a `lib/api/ids.ts` para usarla en la ficha y en la solicitud.
  - Tests en Vitest de la página, del hook y de las funciones de la API.
- **Decisiones tomadas:**
  - Si una consulta en segundo plano falla, la página se queda con lo último que mostró y vuelve a probar en la próxima, sin mostrar un error.
  - El botón verde de llamar usa `emerald-700` (el maquetado usa `emerald-600`) para que el texto blanco tenga el contraste de WCAG AA, como ya pasa con el naranja.
  - El botón Volver va al inicio si no hay página anterior: la de notificaciones llega con FR-11.
- **Problemas y cómo los resolví:** para probar la página con la cuenta del seed abrí una sesión de prueba local en el navegador, sin escribir la contraseña. En una corrida de toda la suite de Vitest falló un test una vez y no se repitió en tres corridas más.
- **Pendiente:** FR-09c (#143), el cuestionario en la ficha.
- **PR:** pendiente
- **IA usada:** Claude Code — para publicar la discusión, escribir la página, el hook y los tests, y comparar la pantalla con el maquetado en el navegador.

## 2026-11-24 — Cuestionario de adopción en la ficha (FR-09c)

- **Tarjeta:** #143 (FR-09c, sub-tarjeta de la épica #27, FR-09)
- **Rama:** feature/fr09-143-cuestionario-ficha
- **Área:** front, test
- **Qué hice:**
  - "¡Adoptame!" abre el cuestionario de 4 pasos ("Paso X de 4", Anterior / Siguiente), con zod y react-hook-form. Cada paso se valida antes de avanzar y, si algo falla, el foco va al primer campo con error.
  - Nombre y correo vienen de la cuenta y se pueden editar. La pregunta del alquiler aparece solo si la vivienda es alquilada, y la casilla de castración, solo si la mascota no está castrada.
  - Si la mascota es propia, se avisa sin abrir el cuestionario.
  - Al enviar, el botón se deshabilita con "Enviando solicitud…". Los errores del back (solicitud duplicada, mascota no disponible o propia) se muestran arriba del formulario. Si el back marca un campo, el modal vuelve a ese paso. Lo cargado no se pierde.
  - Modal "¡Datos enviados correctamente!" igual al maquetado, con "🔔 Ver mis notificaciones" sin destino hasta FR-11.
  - Tests en Vitest del esquema y del recorrido completo.
- **Decisiones tomadas:**
  - Los mensajes de error del front son los mismos que los del back, para que la persona lea lo mismo en las dos capas.
  - Las preguntas de opción (vivienda, acuerdo, horas solo, alquiler) son botones de opción de 44px, porque el maquetado no las tenía.
  - "🔔 Ver mis notificaciones" es un botón marcado como deshabilitado (`aria-disabled`) hasta que exista la página de notificaciones.
- **Problemas y cómo los resolví:** la regla del alquiler depende de otro campo y zod no la revisaba si había otros errores en el paso. Usé la opción `when` de zod para que el aviso salga junto con los demás.
- **Pendiente:** cerrar la épica #27 cuando se mergee este PR.
- **PR:** pendiente
- **IA usada:** Claude Code — para escribir el esquema, el modal y los tests, y probar el recorrido completo en el navegador contra el back local.

## 2026-11-24 — Panel de Staff: solicitudes de adopción (FR-10a)

- **Tarjeta:** #149 (FR-10a, sub-tarjeta de la épica #28, FR-10)
- **Rama:** feature/fr10-149-panel-staff-solicitudes
- **Área:** front, test, docs
- **Qué hice:**
  - Dividí la épica #28 en FR-10a (#149, solicitudes de adopción) y FR-10b (#150, publicaciones en revisión). Alertas, comentarios y productos de Refugio quedan para cuando existan BK-09, BK-10 y BK-12.
  - Página `/panel-staff`, solo para Staff y Admin (`RequireAuth` con `allowedRoles`; el back también lo controla), y botón "🛡️ Panel de Staff" en el menú hamburguesa, debajo de la insignia de rol.
  - Pestañas accesibles con teclado. Por ahora, "📋 Solicitudes de adopción" con la cola de pendientes (de la más vieja a la más nueva, de a 12), `LoadingScreen`, error con "Reintentar" y estado vacío.
  - Tarjeta por solicitud (mascota, solicitante y fecha) con el desplegable "Ver cuestionario", que muestra las respuestas en los 4 bloques con las mismas preguntas que ve el solicitante.
  - "Aprobar" abre una confirmación ("Va a recibir el teléfono de contacto de la publicación") y "Desaprobar" abre un modal con el motivo obligatorio (zod + react-hook-form, hasta 400 caracteres, mismos mensajes que el back). Después de responder, un aviso confirma la acción y la cola se vuelve a cargar.
  - Tests en Vitest de la API, de la lógica de revisión, del menú, del panel y de los modales.
- **Decisiones tomadas:**
  - **Panel único para Staff y Admin** (reemplaza la de paneles separados del 16/11): un solo botón y una sola página, con pestañas según el rol; el Admin suma las suyas en FR-18. Lo publiqué en Discussions (#151), actualicé la tarjeta FR-18 (#36) y `contexto-ia/`.
  - El foco del modal de aprobar arranca en "Cancelar", para que confirmar sea una decisión explícita; al cerrar, vuelve al botón que lo abrió.
  - Si aprobar o desaprobar falla (por ejemplo, otra persona ya la respondió o la mascota ya no está disponible), el modal muestra el motivo del back y la cola se vuelve a pedir al cerrarlo.
- **Problemas y cómo los resolví:** el foco inicial del campo del motivo no funcionaba con `setFocus` de react-hook-form en los tests; lo resolví enfocando el campo por su id al abrir el modal.
- **Pendiente:** FR-10b (#150), publicaciones en revisión.
- **PR:** pendiente
- **IA usada:** Claude Code — para proponer la división, escribir el panel, los modales y los tests, probar aprobar y desaprobar en el navegador contra el back local con la cuenta de Staff del seed, y redactar la Discussion.

## 2026-11-24 — Panel de Staff: publicaciones en revisión (FR-10b)

- **Tarjeta:** #150 (FR-10b, sub-tarjeta de la épica #28, FR-10)
- **Rama:** feature/fr10-150-panel-staff-publicaciones
- **Área:** front, test
- **Qué hice:**
  - Pestaña "🐾 Publicaciones en revisión" en el panel, con la cola de `GET /api/pets/review-queue/` (primero las urgentes, de a 12), `LoadingScreen`, error con "Reintentar" y estado vacío.
  - Ficha de gestión por mascota: portada, especie, sexo, edad y castración; quién la publicó con su insignia de rol; teléfono de contacto (se puede tocar para llamar) y fecha. "Ver ficha completa" muestra todas las fotos, la descripción, la convivencia, la salud y las notas.
  - Si quien publicó pidió "caso urgente", un recuadro permite validarlo o quitarle la validación (`POST /api/pets/{id}/urgency/`); el cambio se ve en la tarjeta sin volver a cargar la cola.
  - Un solo modal para aprobar o rechazar, con nota opcional (zod + react-hook-form, hasta 255 caracteres). Al rechazar avisa que es final y qué motivo se guarda si no se escribe ninguno.
  - Insignia de rol reutilizable (`RoleBadge`), igual a las de `mi-cuenta.html`.
  - Tests en Vitest de la API, de la insignia y de la pestaña completa (urgencia, aprobar, rechazar, errores y teclado).
- **Decisiones tomadas:**
  - Saqué la cola de FR-10a a piezas compartidas (`useReviewQueue` y `ReviewQueueView`) para no repetirla en cada pestaña; las que faltan (alertas, comentarios, productos y las del Admin) las reusan.
  - Las filas de salud pasaron a `getPetHealthRows` y las usan la ficha pública y la de gestión.
  - El Admin no tiene insignia en el maquetado: usa la violeta de Staff con el texto "🛡️ Admin" (se puede revisar en FR-18).
- **Problemas y cómo los resolví:** en los tests, una misma respuesta simulada de `fetch` se reutilizaba y fallaba la segunda lectura del cuerpo; ahora cada llamada recibe una respuesta nueva.
- **Pendiente:** cerrar la épica #28 cuando existan las pestañas de alertas, comentarios y productos (BK-09, BK-10 y BK-12). Probar la tarjeta en 375px y el rechazo en el navegador con otra mascota en revisión (en el seed había solo una).
- **PR:** pendiente
- **IA usada:** Claude Code — para escribir la pestaña, las piezas compartidas y los tests, y probar validar urgente y aprobar en el navegador contra el back local.

## 2026-11-26 — Edición sin cambios ya no vuelve a revisión (BF-01)

- **Tarjeta:** #77 (BF-01)
- **Rama:** bugfix/bf01-77-edicion-sin-cambios
- **Área:** back, test, docs
- **Qué hice:**
  - `update_pet` ahora cuenta como cambio solo los campos cuyo valor es distinto del guardado. Un pedido con los mismos datos no guarda nada, no toca `updated_at` y no manda la mascota a revisión.
  - Pasé el guardado de la salud a `_update_pet_health`, que guarda solo los datos que cambiaron y no crea un registro de salud vacío.
  - La validación de "urgente" se borra solo cuando se desmarca de verdad.
  - 4 tests nuevos: pedido con todos los campos iguales, texto igual con espacios, cambio solo en la salud (sí vuelve a revisión) y salud vacía.
  - Aclaré la regla en Swagger y en el README.
- **Decisiones tomadas:** arreglarlo en el back y no solo en el front, porque la regla "un pedido sin cambios no la manda a revisión" (03) tiene que cumplirse aunque alguien llame directo a la API.
- **Problemas y cómo los resolví:** salió al revisar el PR #159 (FR-08c): guardar el formulario de edición sin tocar nada mandaba una mascota publicada a revisión, porque el back tomaba como cambio cualquier campo que llegaba y el formulario los manda todos. Comprobé que 3 de los 4 tests nuevos fallaban sin el arreglo.
- **Pendiente:** que Leandro, en el PR #159, mande solo los campos que cambiaron y avise "No hiciste cambios".
- **PR:** pendiente
- **IA usada:** Claude Code — para encontrar la causa al revisar el PR #159, escribir el arreglo y los tests, y actualizar Swagger y el README.

## 2026-11-26 — Fotos reales en el seed de mascotas (DB-02a)

- **Tarjeta:** #162 (DB-02a, sub-tarjeta de la épica #37, DB-02)
- **Rama:** feature/db02-162-fotos-seed-mascotas
- **Área:** db, back, test, docs
- **Qué hice:**
  - Reemplacé los rectángulos de un color del seed por 10 fotos reales de Unsplash (las 7 del maquetado y 3 nuevas para Pancho, Nala y Toby), más 3 de reserva para pruebas, en `backend/apps/pets/seed_images/` (800×600, unos 1,1 MB en total).
  - Función compartida `load_seed_image()` en `apps/core/seed_images.py` para que alertas (BK-09) y noticias (BK-13) carguen sus fotos igual.
  - El seed de mascotas reconoce sus fotos por el nombre del archivo: crea las que faltan y, en una base ya cargada, cambia el archivo de las fotos de color en la misma fila (sin borrar ni crear filas).
  - Arreglé el seed de adopciones: fallaba si desde la app el mismo usuario se había vuelto a postular a una mascota del seed.
  - Tests nuevos del seed (fotos reales, reemplazo de las de color, fotos agregadas o quitadas desde la app, solicitudes creadas desde la app) y README.
- **Decisiones tomadas:**
  - Fotos en el repo y no bajadas al correr el seed, para que ande sin internet (Discussion #136, decisión del grupo).
  - Reemplazar el archivo en la misma `PetPhoto` (opción A): no rompe la baja lógica y es lo más simple.
  - El seed sigue restaurando los datos de demo (textos, estados, favoritos), pero no revive fotos quitadas desde la app.
  - Los créditos a los autores van a la Wiki al final (ToDo List), no en un archivo del repo.
- **Problemas y cómo los resolví:**
  - El seed viejo fallaba (`IntegrityError`) si se quitaba la foto principal desde la app y después se corría de nuevo, porque reactivaba la foto quitada en la misma posición que la nueva portada. Ahora busca las fotos por nombre y respeta las quitadas.
  - En mi base local el seed fallaba entero por una segunda solicitud de Tomás para Bora creada desde la app (`MultipleObjectsReturned`). Ahora toma como del seed la solicitud más vieja.
  - Comprobé que los dos tests nuevos fallaban con el código viejo y probé en el navegador, con mi base, quitar la portada, subir una foto y editar una mascota del seed, y después correr el seed de nuevo.
- **Pendiente:** el resto de DB-02 sigue desde DB-02b (ejemplos del maquetado, alertas, noticias, demo completa). Al final, borrar a mano los archivos viejos de color de `media/` y dar crédito a los autores de las fotos en la Wiki.
- **PR:** pendiente
- **IA usada:** Claude Code — para buscar y bajar las fotos, escribir la función, el seed y los tests, y probar el CRUD en el navegador contra el back local.

## 2026-11-27 — Prueba de punta a punta y back listo para producción (CR-04a)

- **Tarjeta:** #176 (CR-04a, sub-tarjeta de la épica #42, CR-04)
- **Rama:** feature/cr04-176-back-produccion
- **Área:** devops, back, test, docs
- **Qué hice:**
  - Prueba de punta a punta de `develop` como usuario (sin sesión, miembro, refugio, staff y admin) en 375px: todo anduvo. Los únicos errores de consola son 404 de páginas del menú que todavía no existen.
  - Dividí la épica CR-04 (#42) en tres sub-tarjetas: back listo para producción (#176), fotos en Cloudinary (#177) y publicación en Render y Vercel (#178).
  - Back listo para Render: `gunicorn`, `whitenoise` para los estilos del admin y de Swagger, PostgreSQL por `DATABASE_URL`, protecciones de HTTPS con `DJANGO_SECURE_HTTPS` y la dirección de Render sumada sola a los hosts permitidos.
  - Imagen de producción `backend/Dockerfile.prod` y `backend/start.sh` (migraciones, seed opcional y gunicorn).
  - Opción `--allow-production` en el seed para cargar los usuarios de prueba en la demo publicada.
  - Tests de la configuración y del seed, `.env.example` y README (sección "Deploy del back (Render)").
- **Decisiones tomadas:**
  - Front en Vercel, back en Render (con Docker) y base PostgreSQL de Render: alcanza para que el profesor lo controle, aunque la base gratis vence a los 30 días.
  - HTTPS con una variable propia y no con `DJANGO_DEBUG`, porque el CI corre con `DEBUG=False` y por http.
  - Migraciones y seed en el arranque, porque el plan gratis de Render no tiene consola ni paso previo al deploy.
  - Fotos en Cloudinary (#177), porque Render borra los archivos del servidor en cada reinicio.
- **Problemas y cómo los resolví:**
  - El seed se negaba a correr con `DEBUG=False`: agregué `--allow-production`, que solo usa `start.sh`; sin la opción sigue protegido.
  - WhiteNoise avisaba en los tests que no existe `staticfiles/`: filtré ese aviso en pytest.
  - No pude armar la imagen de Docker porque Docker Desktop estaba cerrado; probé con `runserver` y `DEBUG=False` que el admin, Swagger y la API responden y los estilos salen comprimidos. `check --deploy` solo deja dos avisos de HSTS que no aplican a `onrender.com`.
- **Pendiente:** PR de #176; crear la cuenta de Cloudinary y hacer #177; publicar y probar en línea (#178).
- **PR:** pendiente
- **IA usada:** Claude Code — para la prueba de punta a punta en el navegador, proponer la división de la épica, escribir la configuración de producción, los tests y la documentación.

## 2026-11-27 — Fotos en Cloudinary (CR-04b)

- **Tarjeta:** #177 (CR-04b, sub-tarjeta de la épica #42, CR-04)
- **Rama:** feature/cr04-177-fotos-cloudinary
- **Área:** devops, back, test, docs
- **Qué hice:**
  - Con `CLOUDINARY_URL`, las fotos subidas y las del seed se guardan en Cloudinary con `django-cloudinary-storage`; sin la variable siguen en `backend/media/`. La API devuelve la dirección de Cloudinary y el front no necesitó cambios (ya muestra fotos de cualquier dirección).
  - Los tests nunca suben a Cloudinary, aunque el `.env` tenga la variable.
  - Tests: la configuración elige Cloudinary solo con la variable, y el seed no vuelve a subir fotos al correr de nuevo (Cloudinary las guarda sin extensión y con un sufijo al azar).
  - Probé la imagen de producción de CR-04a con Docker y PostgreSQL: migraciones, seed, gunicorn, admin con estilos, login y redirección a https. Después, con mi cuenta de Cloudinary: el seed subió las 10 fotos, al reiniciar no las volvió a subir, las direcciones abren y una foto subida desde la API también fue a Cloudinary.
  - `.env.example` y README al día.
- **Decisiones tomadas:**
  - `django-cloudinary-storage` en lugar de un almacenamiento propio: es el paquete de uso común y alcanzó sin cambios.
  - La clave de Cloudinary nunca pasa por el chat: la cargué en el `.env` con un comando que la pide en la terminal.
- **Problemas y cómo los resolví:** la primera vez la línea de `CLOUDINARY_URL` quedó con un espacio antes del nombre de la nube; lo saqué y la conexión respondió bien.
- **Pendiente:** PR de #177; publicar en Render y Vercel y probar en línea (#178).
- **PR:** pendiente
- **IA usada:** Claude Code — para elegir el paquete, escribir la configuración y los tests, y probar la imagen de producción con PostgreSQL y Cloudinary.

## 2026-11-27 — Versión v0.2 y app publicada en Render y Vercel (CR-04c)

- **Tarjeta:** #178 (CR-04c, sub-tarjeta de la épica #42, CR-04); versión v0.2 en #67 (GE-01)
- **Rama:** feature/cr04-178-publicacion (y feature/ge01-67-version-v02 para el README de la versión)
- **Área:** devops, docs
- **Qué hice:**
  - Saqué la versión **v0.2**: README (PR #181), PR `develop` → `main` (#182), etiqueta `v0.2`, Release "v0.2 — Adopción" y cierre del hito.
  - Back en Render desde `main` (Docker con `Dockerfile.prod`, región Virginia, plan Free) con PostgreSQL de Render y fotos en Cloudinary: <https://callejeros-api.onrender.com>.
  - Front en Vercel desde `main`, con `NEXT_PUBLIC_API_URL` y `MOCK_VERIFICATION_CODE`: <https://callejeros-app.vercel.app>. CORS del back limitado a esa dirección.
  - Prueba en línea sin sesión en 375px: inicio, catálogo (pestañas, Adoptados, buscador, Limpiar Filtros), fotos desde Cloudinary, ficha, "Iniciá sesión para continuar" en favoritos y adoptar, y validaciones de registro y recupero. API, Swagger y admin responden; http redirige a https.
  - README: direcciones publicadas, sección "Publicación en línea", deploy del front en Vercel y versión actual v0.2.
- **Decisiones tomadas:**
  - Render y Vercel publican `main`, que solo recibe versiones cerradas; por eso saqué la v0.2 antes de publicar.
  - Las variables del front en Vercel son de tipo *Config*: `NEXT_PUBLIC_API_URL` se ve en el navegador y no es secreta.
  - Las claves se cargaron en Render copiándolas al portapapeles con comandos, sin escribirlas en el chat ni en el código.
- **Problemas y cómo los resolví:**
  - Un primer servicio de Render había quedado en Oregon con datos incompletos; lo borré y lo creé en Virginia, la región de la base.
  - El buscador de "Dockerfile Path" de Render no listaba `Dockerfile.prod` porque guardaba los archivos de antes del merge; se escribe a mano.
  - En una captura se vieron claves de producción: cambiar `DJANGO_SECRET_KEY` y la clave de Cloudinary.
- **Pendiente:** probar con sesión en línea (miembro, refugio, staff y admin), pasarle al profesor las direcciones y la contraseña de las cuentas de prueba, y cerrar la épica #42. La base gratis de Render vence a los 30 días.
- **PR:** pendiente
- **IA usada:** Claude Code — para sacar la versión, guiar la configuración de Render y Vercel paso a paso, verificar el back y el front publicados y actualizar el README.

## 2026-11-27 — README como portada y documentación técnica en docs/

- **Tarjeta:** #67 (GE-01)
- **Rama:** feature/ge01-67-readme-profesional
- **Área:** docs
- **Qué hice:**
  - Reorganicé el README como portada de un proyecto profesional: pasó de 772 a unas 220 líneas.
  - Arriba: insignias de CI y versión, y los enlaces a la app publicada, Swagger, la Wiki, el maquetado y el tablero.
  - Secciones: funcionalidades con su estado, tecnologías, arquitectura con diagrama, inicio rápido con Docker, tests, variables de entorno, tabla compacta de endpoints, vista general de la base, publicación, documentación, versiones, flujo de trabajo y equipo.
  - Moví el detalle sin perder contenido a `docs/desarrollo.md`, `docs/api.md`, `docs/base-de-datos.md` y `docs/deploy.md`. Sumé `docs/arquitectura.md` (nuevo, a partir de la Wiki) y `CONTRIBUTING.md` con el flujo de trabajo.
- **Decisiones tomadas:**
  - El detalle técnico va en `docs/` del repo y no en la Wiki: cambia junto con el código, se revisa en el mismo PR y sigue a cada versión. La Wiki queda para lo narrativo y va a enlazar a `docs/`.
  - Quedan a la vista en el README la vista general de la base, las variables de entorno y los endpoints.
  - Sin licencia y sin mencionar `docs/bitacora/`, que no va a estar en el proyecto final.
- **Problemas y cómo los resolví:**
  - El inicio rápido viejo no corría `migrate` antes del `seed`; lo agregué.
  - Revisé con un script que no haya enlaces internos rotos, y comparé la tabla de endpoints con las rutas del back.
  - Vi el resultado renderizado como en GitHub, con los diagramas, antes de commitear.
- **Pendiente:** actualizar y reordenar la Wiki (enlazar `docs/`, versión v0.2 y publicación). Ajustar las reglas 8 y 17 en el `AGENTS.md` de Ulises y Leandro (el archivo no está en el repo).
- **PR:** pendiente
- **IA usada:** Claude Code — para analizar el README y la Wiki, proponer la estructura, mover el contenido, verificar los enlaces y armar la vista previa.

## 2026-11-27 — Wiki actualizada a la v0.2 y cuentas de la demo

- **Tarjeta:** #67 (GE-01)
- **Rama:** feature/ge01-67-cuentas-demo (la Wiki se sube directo, sin PR)
- **Área:** docs
- **Qué hice:**
  - Actualicé la Wiki a la v0.2. Menú en dos bloques: "El proyecto" (Versiones, Cómo trabajamos, Bitácora de progreso, Tecnologías y Cierre) y "Documentación técnica".
  - Siete páginas cortas de documentación técnica (Arquitectura, Desarrollo local, API, Swagger, Base de datos, Deploy y Cómo contribuir), cada una con una explicación breve y el enlace al documento de `docs/` del repo.
  - Inicio con los enlaces a la app publicada y el estado de cada módulo; Versiones con la v0.2; la vieja "Arquitectura" pasó a "Tecnologías", sumando Render, Vercel, Cloudinary y PostgreSQL; Cierre y pie de página al día.
  - "Cómo trabajamos" y "Bitácora de progreso" de la v0.2: tarjeta por tarjeta, con las decisiones y los problemas de cada épica, a partir de las bitácoras de los tres.
  - Una captura por tarjeta: sumé las de FR-06, FR-08, FR-10, BK-15 y la app publicada (sacadas de `develop` en local, con los datos de prueba), el tablero Kanban y el diagrama general para DB-01. Las copié también a `docs/capturas/` con su descripción en el LEEME.
  - Cuentas de la demo (los 4 roles y su contraseña) en el README, en `docs/deploy.md` y en la página Deploy de la Wiki.
- **Decisiones tomadas:**
  - El detalle técnico sigue en `docs/` y la Wiki lo enlaza con páginas cortas, para no duplicarlo.
  - Las capturas de la base las saco yo desde VS Code o DBeaver: DB-02a queda sin foto hasta entonces.
  - Publicar la contraseña de la demo: son datos de prueba, todo es baja lógica y el `seed` restaura las cuentas en cada arranque del back.
- **Problemas y cómo los resolví:** los enlaces de la Wiki a `docs/` apuntan a `develop`, porque `docs/` todavía no está en `main`; se pueden pasar a `main` con la v0.3.
- **Pendiente:** captura de la base para DB-02a; mandar el correo al profesor con los enlaces.
- **PR:** #185
- **IA usada:** Claude Code — para revisar la Wiki, sacar las capturas, verificar los enlaces y redactar el borrador del correo.

## 2026-11-29 — División de BK-09 y BK-09a: publicar y ver alertas

- **Tarjeta:** #12 (BK-09) y su sub-tarjeta #187 (BK-09a)
- **Rama:** feature/bk09-187-publicar-alertas
- **Área:** back / db / test / docs
- **Qué hice:**
  - Dividí la épica BK-09 en 4 sub-tarjetas por funcionalidad: BK-09a publicar y ver alertas (#187), BK-09b el autor gestiona sus alertas (#188), BK-09c moderación de Staff (#189) y BK-09d notificaciones al autor (#190). Las colgué de #12 y las ubiqué en el tablero.
  - App `apps.alerts` con el modelo `Alert` según el diseño de DB-01: situación, especie, ubicación, latitud y longitud con 3 decimales, foto obligatoria, estado abierta o resuelta, y los campos de resolución y de moderación. Migración nueva, admin de Django sin borrado físico e índice `status + situation + created_at`.
  - `POST /api/alerts/` con cuenta: foto obligatoria (≤ 5 MB) y coordenadas obligatorias, redondeadas a nivel cuadra en el servicio. Se publica al instante.
  - Listado público paginado (por defecto solo abiertas, filtros por situación y estado), mapa sin paginar con solo las abiertas y ficha.
  - El teléfono no sale si el autor apagó "Mostrar mi teléfono en mis alertas". Lo siguen viendo el autor y Staff o Admin.
  - `seed`: las 4 alertas del maquetado (abiertas) y 2 resueltas, con fotos reales en `apps/alerts/seed_images/` y coordenadas aproximadas de Río Cuarto.
  - Tests de pytest de cada regla y documentación en `docs/base-de-datos.md`, `docs/api.md` y `docs/desarrollo.md`.
- **Decisiones tomadas:**
  - Una alerta resuelta es final (no se reabre) y ocultar también (como una mascota rechazada); el motivo de ocultar es opcional, con uno genérico.
  - Sin tabla de historial para las alertas: los campos `resolved_*` y `hidden_*` ya guardan quién y cuándo, como estaba en DB-01.
  - Las borradas, las ocultas y las de usuarios desactivados no se ven en lo público; la ficha de una oculta la siguen viendo su autor y Staff o Admin.
  - No se avisa a terceros de alertas cercanas: los usuarios no tienen coordenadas para calcular la cercanía. BK-09d solo avisa al autor.
  - El `seed` recalcula las fechas en cada corrida (la demo siempre muestra "hace 18 min") y respeta las alertas que se resolvieron, ocultaron o borraron desde la app.
- **Problemas y cómo los resolví:**
  - En mi compu fallaban 29 tests que no tenían que ver con alertas: al `.venv` le faltaban partes de Pillow y PyJWT. Lo reinstalé desde `uv.lock` (`uv sync --reinstall`) y pasaron los 482.
  - Swagger avisaba de un choque de nombres entre la especie de mascotas y la de alertas; le di un nombre propio a cada una (`PetSpeciesEnum`, `AlertSpeciesEnum`).
  - El mapa fallaba al combinar `only()` con el `select_related` del listado; lo saqué para el mapa, que no necesita al autor.
- **Pendiente:** BK-09b, BK-09c y BK-09d. Anotar los autores de las fotos de Unsplash para los créditos de la Wiki (el id de cada foto quedó en `apps/alerts/seed.py`).
- **PR:** pendiente
- **IA usada:** Claude Code — para proponer la división de la épica, programar y testear la sub-tarjeta y redactar la documentación.

## 2026-11-30 — BK-09b: el autor gestiona sus alertas

- **Tarjeta:** #188 (BK-09b), de la épica #12 (BK-09)
- **Rama:** feature/bk09-188-gestionar-mis-alertas
- **Área:** back / test / docs
- **Qué hice:**
  - Mergeé el PR #191 de BK-09a y arranqué BK-09b desde `develop` actualizado.
  - `GET /api/alerts/mine/` ("Mis alertas"): las propias que no se borraron, también las resueltas y las ocultas por Staff, con el motivo.
  - `PATCH /api/alerts/{id}/`: el autor edita lo que manda (y puede cambiar la foto); las coordenadas se vuelven a redondear. `DELETE /api/alerts/{id}/`: baja lógica.
  - `POST /api/alerts/{id}/resolve/`: la resuelven el autor, Staff o Admin, y guarda quién y cuándo.
  - Tests de pytest de cada regla, `docs/api.md`, `docs/base-de-datos.md` y la tabla de endpoints del README.
- **Decisiones tomadas:**
  - Editar y borrar son solo del autor: Staff y Admin moderan ocultando (BK-09c), no editando.
  - Una alerta resuelta u oculta ya no se edita ni se resuelve; borrarla sí se puede.
  - En "Mis alertas" el autor ve el motivo de una alerta oculta, pero no quién la ocultó (como el rechazo de una mascota).
  - Para editar reusé la validación de publicar con un modo parcial (valida solo lo que llega), así las reglas están escritas una sola vez.
- **Problemas y cómo los resolví:** en BK-09a no había sumado las alertas a la tabla de endpoints del README; las agregué en este PR.
- **Pendiente:** BK-09c (moderación) y BK-09d (notificaciones al autor). En la tabla de endpoints del README faltan también los de notificaciones (BK-08a).
- **PR:** pendiente
- **IA usada:** Claude Code — para programar y testear la sub-tarjeta y redactar la documentación.

## 2026-11-30 — BK-09c: moderación de alertas

- **Tarjeta:** #189 (BK-09c), de la épica #12 (BK-09)
- **Rama:** feature/bk09-189-moderar-alertas
- **Área:** back / test / docs
- **Qué hice:**
  - Mergeé el PR #193 de BK-09b y arranqué BK-09c desde `develop` actualizado.
  - `GET /api/alerts/moderation/` (Staff o Admin): la cola para la pestaña de alertas de `/panel-staff`, con todas las alertas no borradas (abiertas, resueltas, ocultas y de usuarios desactivados), quién la resolvió, los datos de moderación y filtros por estado, situación y ocultas.
  - `POST /api/alerts/{id}/hide/` (Staff o Admin): oculta la alerta y guarda quién, cuándo y el motivo. Sale del listado, del mapa y de la ficha pública; el autor la sigue viendo en "Mis alertas" con el motivo.
  - Tests de pytest de cada regla, `docs/api.md`, `docs/base-de-datos.md` y la tabla de endpoints del README.
- **Decisiones tomadas:**
  - El motivo es opcional: si Staff no escribe uno, se guarda uno genérico (como el rechazo de una mascota, para no darle explicaciones a quien publica contenido malicioso).
  - Ocultar es final, y se puede ocultar también una alerta resuelta.
  - El permiso se controla en la vista (`IsStaffOrAdmin`) y se repite en el servicio.
  - La cola marca con `author_is_active` las alertas de cuentas desactivadas, que no se ven en lo público pero Staff sigue viendo.
- **Problemas y cómo los resolví:** ninguno.
- **Pendiente:** BK-09d (notificaciones al autor), que ya se puede hacer porque BK-08b (#192) está en `develop`.
- **PR:** pendiente
- **IA usada:** Claude Code — para programar y testear la sub-tarjeta y redactar la documentación.

## 2026-11-30 — BK-09d: avisos al autor de una alerta

- **Tarjeta:** #190 (BK-09d), de la épica #12 (BK-09)
- **Rama:** feature/bk09-190-notificar-alertas
- **Área:** back / test / docs
- **Qué hice:**
  - Mergeé el PR #194 de BK-09c y arranqué BK-09d desde `develop`, que ya tenía las notificaciones automáticas de BK-08b (#192, de Leandro).
  - Siguiendo el patrón de BK-08b, sumé `notify_alert_hidden` y `notify_alert_resolved_by_staff` en `apps/notifications/services.py` y las llamo desde los servicios de alertas.
  - Cuando Staff oculta una alerta, el autor recibe "Ocultamos tu alerta «…»" con el motivo y enlace a `/mis-alertas`. Cuando Staff o Admin la resuelven, recibe que se marcó como resuelta, con enlace a la ficha.
  - Tests de punta a punta por la API y documentación en `docs/api.md` y `docs/base-de-datos.md`.
- **Decisiones tomadas:**
  - Si el autor resuelve su propia alerta, no se le manda nada.
  - Etiqueta "Publicación" y preferencia "Solicitudes y publicaciones", como los avisos de mascotas: "Urgente" está atada a "alertas cerca de mi barrio", que es para avisar a terceros.
  - No se avisa a otros vecinos de alertas cercanas: los usuarios no tienen coordenadas para calcular la cercanía.
  - Los enlaces `/mis-alertas` y `/alertas/{id}` siguen los nombres de las rutas del front que ya existen; las pantallas las arma FR-12.
- **Problemas y cómo los resolví:** ninguno.
- **Pendiente:** cerrar la épica BK-09 (#12) al mergear este PR. Sigue FR-12 (pantallas de alertas, mapa y pestaña del panel), que ya tiene toda la API.
- **PR:** pendiente
- **IA usada:** Claude Code — para programar y testear la sub-tarjeta y redactar la documentación.

## 2026-12-03 — BK-13a: publicar y ver noticias

- **Tarjeta:** #196 (BK-13a), de la épica #16 (BK-13)
- **Rama:** feature/bk13-196-publicar-ver-noticias
- **Área:** back / db / test / docs
- **Qué hice:**
  - Dividí la épica en BK-13a (#196), BK-13b (#197, editar y dar de baja) y BK-13c (#198, avisos).
  - App `apps.news` con el modelo `News`, su migración y el admin de Django.
  - `GET /api/news/`, `GET /api/news/{id}/` (públicos) y `POST /api/news/` (Refugio verificado, Staff o Admin).
  - Las 2 noticias del maquetado en el `seed`, con fotos reales de Unsplash.
  - Tests de pytest y documentación (`docs/`, README y Swagger).
- **Decisiones tomadas:**
  - Sin borradores, revisión, destacados ni categorías: el maquetado no los tiene.
  - El lugar es opcional, porque no toda noticia es un evento.
  - Las noticias de un usuario desactivado se ocultan para todos, como el resto de su contenido.
  - Cada uno edita o da de baja las suyas; Staff y Admin, todas (BK-13b).
  - Las noticias nuevas se avisan a quien tenga activada la preferencia "noticias y eventos" (BK-13c).
  - BK-13 se adelanta, pero queda en el hito v0.4.
- **Problemas y cómo los resolví:** la épica y `docs/base-de-datos.md` no nombraban al Admin entre quienes publican; lo corregí según el alcance.
- **Pendiente:** BK-13b y BK-13c.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — BK-13b: editar y dar de baja noticias

- **Tarjeta:** #197 (BK-13b), de la épica #16 (BK-13)
- **Rama:** feature/bk13-197-editar-baja-noticias (sale de la rama de BK-13a)
- **Área:** back / test / docs
- **Qué hice:**
  - `PATCH` y `DELETE /api/news/{id}/`: el autor gestiona las suyas mientras pueda publicar; Staff y Admin, todas.
  - Baja lógica, tests de cada permiso y documentación.
- **Decisiones tomadas:** quedan para aprobar en el PR (por ejemplo, que una noticia de un usuario desactivado no se gestione por la API).
- **Problemas y cómo los resolví:** BK-13a todavía no está en `develop`, así que esta rama sale de la suya; los PR se mergean en orden.
- **Pendiente:** BK-13c.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — BK-13c: avisos de una noticia nueva

- **Tarjeta:** #198 (BK-13c), de la épica #16 (BK-13)
- **Rama:** feature/bk13-198-avisar-noticia-nueva (sale de la rama de BK-13b)
- **Área:** back / test / docs
- **Qué hice:**
  - Al publicar una noticia se avisa a los usuarios activos con la preferencia "noticias y eventos" activada, menos al autor.
  - Los avisos se crean en bloque, para no hacer varias consultas por usuario.
  - Tests de punta a punta y documentación.
- **Decisiones tomadas:** quedan para aprobar en el PR (por ejemplo, el texto del aviso).
- **Problemas y cómo los resolví:** BK-13b todavía no está en `develop`, así que esta rama sale de la suya; los PR se mergean en orden.
- **Pendiente:** revisar y mergear los PR en orden, y cerrar la épica #16.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — BK-13d: quién da de baja una noticia

- **Tarjeta:** #202 (BK-13d), de la épica #16 (BK-13)
- **Rama:** feature/bk13-202-quien-da-de-baja
- **Área:** back / db / test / docs
- **Qué hice:**
  - Revisé las decisiones de BK-13a, BK-13b y BK-13c y mergeé sus PR (#199, #200 y #201).
  - `News` guarda quién la dio de baja y cuándo, por la API y desde el admin de Django (migración nueva).
  - Tests y documentación.
- **Decisiones tomadas:**
  - El dato se ve solo en el admin de Django, y al reactivar se vacía.
  - Las noticias de un usuario desactivado siguen ocultas sin darlas de baja, para que vuelvan solas.
  - Para una noticia dada de baja, FR-16 usa el mensaje del maquetado.
- **Problemas y cómo los resolví:** ninguno.
- **Pendiente:** cerrar la épica #16 al mergear este PR.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — BK-10a: leer y escribir comentarios

- **Tarjeta:** #204 (BK-10a), de la épica #13 (BK-10)
- **Rama:** feature/bk10-204-leer-comentar
- **Área:** back / db / test / docs
- **Qué hice:**
  - App `apps/comments` con el modelo `Comment` y su migración.
  - Leer (público) y escribir (con cuenta) comentarios en alertas y noticias.
  - Cantidad de comentarios en las alertas.
  - Los 17 comentarios del maquetado y uno oculto en el `seed`.
  - Tests y documentación.
- **Decisiones tomadas:**
  - Nombre e inicial del apellido, como en el maquetado.
  - Los comentarios de una alerta oculta los leen solo Staff y Admin.
  - Los autores del `seed` son 14 vecinos ficticios con la contraseña de prueba.
  - El resto queda para aprobar en el PR.
- **Problemas y cómo los resolví:** el test del `seed` de usuarios contaba todos los usuarios; ahora corre solo ese `seed`.
- **Pendiente:** BK-10b, BK-10c y BK-10d.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — BK-10b: editar y borrar comentarios

- **Tarjeta:** #205 (BK-10b), de la épica #13 (BK-10)
- **Rama:** feature/bk10-205-editar-borrar (sale de la rama de BK-10a)
- **Área:** back / test / docs
- **Qué hice:**
  - `PATCH` y `DELETE /api/comments/{id}/`, solo para el autor y con baja lógica.
  - Tests de cada permiso y documentación.
- **Decisiones tomadas:** en una alerta resuelta se puede borrar, pero no editar. El resto queda para aprobar en el PR.
- **Problemas y cómo los resolví:** BK-10a todavía no está en `develop`, así que esta rama sale de la suya; los PR se mergean en orden.
- **Pendiente:** BK-10c y BK-10d.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — BK-10c: moderación de comentarios

- **Tarjeta:** #206 (BK-10c), de la épica #13 (BK-10)
- **Rama:** feature/bk10-206-moderar (sale de la rama de BK-10b)
- **Área:** back / test / docs
- **Qué hice:**
  - Lista de moderación para Staff y Admin, con filtros por oculto y por alerta o noticia.
  - Ocultar un comentario con motivo.
  - Tests y documentación.
- **Decisiones tomadas:** ocultar es final y el motivo es opcional, como en las alertas. El resto queda para aprobar en el PR.
- **Problemas y cómo los resolví:** BK-10b todavía no está en `develop`, así que esta rama sale de la suya; los PR se mergean en orden.
- **Pendiente:** BK-10d.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — BK-10d: avisos de comentarios

- **Tarjeta:** #207 (BK-10d), de la épica #13 (BK-10)
- **Rama:** feature/bk10-207-avisos (sale de la rama de BK-10c)
- **Área:** back / test / docs
- **Qué hice:**
  - Aviso al autor cuando Staff oculta su comentario, con el motivo.
  - Aviso a quien publicó una alerta cuando recibe comentarios.
  - Tests de punta a punta y documentación.
- **Decisiones tomadas:** si ya hay un aviso sin leer de esa alerta, no se suma otro. El resto queda para aprobar en el PR.
- **Problemas y cómo los resolví:** BK-10c todavía no está en `develop`, así que esta rama sale de la suya; los PR se mergean en orden.
- **Pendiente:** revisar y mergear los PR en orden, y cerrar la épica #13.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — FR-12a: listado y ficha de alertas

- **Tarjeta:** #212 (FR-12a), de la épica #30 (FR-12)
- **Rama:** feature/fr12-212-listado-y-ficha
- **Área:** front / test / docs
- **Qué hice:**
  - Listado de alertas con filtros por situación, resueltas aparte y páginas de a 12.
  - Ficha: ventana sobre el listado o página propia si se entra por un enlace.
  - Texto del botón flotante en Alerta Callejeros, como en el maquetado.
  - Tests y comparación con el maquetado.
- **Decisiones tomadas:** la división de FR-12 en 4 sub-tarjetas. Las resueltas van en un botón más de los filtros. Si el autor oculta su teléfono, la ficha lo avisa. Los comentarios los suma FR-13 y "Mis alertas" queda para FR-17.
- **Problemas y cómo los resolví:** los 5 filtros no entran en una fila a 375px, así que pasan a dos.
- **Pendiente:** FR-12b (mapa), FR-12c (reportar) y FR-12d (resolver y moderar). Hasta FR-12c, el botón flotante lleva a "No encontramos esta alerta".
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — FR-12b: mapa de alertas

- **Tarjeta:** #213 (FR-12b), de la épica #30 (FR-12)
- **Rama:** feature/fr12-213-mapa
- **Área:** front / test / docs
- **Qué hice:**
  - Mapa real de Leaflet y OpenStreetMap arriba del listado, con las alertas abiertas.
  - Cada marcador tiene el color y el ícono de su situación y abre la ficha, con el mouse o el teclado.
  - En el celular, un dedo mueve la página y dos mueven el mapa.
  - Estados de carga y error, tests y comparación con el maquetado.
- **Decisiones tomadas:** el título y la leyenda van arriba del mapa para no taparlo. En modo oscuro el mapa se oscurece. La rueda del mouse no hace zoom, así no traba el desplazamiento de la página.
- **Problemas y cómo los resolví:** al salir y volver a la pantalla, Next la guarda oculta y Leaflet destruye su mapa; ahora se arma uno nuevo al volver. La esquina redondeada cortaba el texto de OpenStreetMap y le sumé margen.
- **Pendiente:** FR-12c (reportar) y FR-12d (resolver y moderar).
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — FR-12c: reportar una alerta

- **Tarjeta:** #214 (FR-12c), de la épica #30 (FR-12)
- **Rama:** feature/fr12-214-reportar
- **Área:** front / test / docs
- **Qué hice:**
  - Pantalla "Publicar Reporte de Mascota" en `/alertas/reportar`, solo con sesión iniciada.
  - Formulario como el del maquetado: foto obligatoria, situación, especie, título, ubicación, descripción y teléfono.
  - Mapa para marcar el punto: tocando el mapa, con "Usar mi ubicación" o con "Marcar el centro del mapa" (para el teclado).
  - Aviso si el punto queda lejos de Río Cuarto, aviso final "¡Alerta Publicada!" y errores del back junto a cada campo.
  - La validación de fotos y el mapa base ahora se comparten con mascotas y con el mapa del listado.
  - Tests y comparación con el maquetado.
  - Antes, en otra rama (#218, tarjeta BF-01 #77): actualicé `cross-spawn` por una falla de seguridad que marcaba `npm audit`.
- **Decisiones tomadas:** la situación arranca sin elegir, como en el maquetado. El teléfono se completa con el de la cuenta. El aviso de "lejos" aparece a más de 15 km del centro, pero deja publicar igual. El resto queda para aprobar en el PR.
- **Problemas y cómo los resolví:** al enviar vacío, el foco iba a "Situación" y no a la foto, que es el primer campo; ahora el foco sigue el orden de la pantalla.
- **Pendiente:** FR-12d (resolver y moderar). Aparte: el menú del celular da un aviso de Next al cargar con la sesión iniciada (no es de esta tarjeta).
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — Error de hidratación en el menú del celular

- **Tarjeta:** #77 (BF-01)
- **Rama:** bugfix/bf01-77-hidratacion-menu
- **Área:** front / test / docs
- **Qué hice:**
  - Arreglé el error de Next que aparecía al cargar una página con la sesión iniciada: el menú del celular mostraba "Cuenta activa" y el servidor había armado "Bienvenido a Callejeros".
  - Tests de que el servidor y la primera carga del navegador dan lo mismo.
- **Decisiones tomadas:** mientras React hidrata, `useAuth` responde lo mismo que el servidor (sin sesión y cargando). Apenas termina, se ve la sesión. Así se arregla para todas las pantallas, no solo para el menú.
- **Problemas y cómo los resolví:** el encabezado se hidrata después que el resto, cuando la sesión ya está cargada. Por eso no coincidía con el HTML del servidor.
- **Pendiente:** nada.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.

## 2026-12-03 — FR-12d: resolver y moderar alertas

- **Tarjeta:** #215 (FR-12d), de la épica #30 (FR-12)
- **Rama:** feature/fr12-215-moderar
- **Área:** front / test / docs
- **Qué hice:**
  - Pestaña "🚨 Alertas" en el panel de Staff, con filtros Abiertas, Resueltas y Ocultas (arranca en abiertas y visibles).
  - Ocultar con motivo opcional y marcar como resuelta, las dos con una confirmación que avisa que no se puede deshacer.
  - "Marcar como resuelta" en la ficha, solo para quien publicó la alerta. Al resolverla, el listado y el mapa se actualizan.
  - Tests y comparación con el sistema de diseño.
- **Decisiones tomadas:** las ocultas van aparte, sean abiertas o resueltas. Una resuelta todavía se puede ocultar. El resto queda para aprobar en el PR.
- **Problemas y cómo los resolví:** la confirmación se abre encima de la ficha, que ya es una ventana: Escape cerraba las dos y se soltaba el scroll del fondo. Ahora Escape cierra solo la de arriba y el fondo sigue fijo.
- **Pendiente:** cerrar la épica FR-12 (#30) cuando se mergee.
- **PR:** pendiente
- **IA usada:** Claude Code — como ayuda puntual en el código, los tests y la documentación.
