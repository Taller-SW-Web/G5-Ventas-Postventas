# Evidencia de interfaz y experiencia de usuario mejorada
Punto 6 de la entrega final. Última actualización: **2026-12-09**.

| Parte | Responsable | Pantallas |
|---|---|---|
| A. Postventa (M2) | Fabrizio | Reclamos, Reembolsos, Dashboard, Atención prioritaria, Calificaciones y reportes |
| B. Ventas (M1) y cliente | Johan | Pedidos, Ingreso con OTP, Mis pedidos, Detalle del pedido, Anulaciones, Devoluciones, pantallas de carga y error |

- **App desplegada:** <https://g5-ventas-postventas-frontend.vercel.app> (portal del Gestor en `/admin`, rol `ADMIN_VENTAS`).
- **Código:** `Taller-SW-Web/G5-Ventas-Postventas-Frontend`.
- **Diseño base ("antes"):** wireframes en `diseno/wireframes/`, mockups en `diseno/mockups/` y propuestas de mejora en `diseno/mockups/propuestas-ux-ui/`.
- **Guía visual aplicada:** `diseno/guia_ux_ui/` (paleta, contraste, tipografía, patrones y redacción de interfaz).

## Cómo se documenta cada mejora
Cada mejora sigue esta plantilla. Las capturas van en `capturas/` con el nombre `<pantalla>-antes.png` y `<pantalla>-despues.png`.

```markdown
### X.N <Pantalla> — <mejora en una línea>
| Antes | Después |
|---|---|
| ![](capturas/<pantalla>-antes.png) | ![](capturas/<pantalla>-despues.png) |

- **Problema:** qué le costaba al usuario.
- **Mejora:** qué cambió en la pantalla.
- **Heurística de Nielsen:** cuál resuelve y por qué.
- **Implementado en:** commit o PR (enlace).
```

**Medición:** al final de cada parte va una tabla con el puntaje de **Accesibilidad** de Lighthouse por pantalla. Para obtenerlo: Chrome → F12 → pestaña *Lighthouse* → modo *Navigation*, dispositivo *Desktop*, solo la categoría *Accessibility* → *Analyze page load*. Guarden también la captura del resultado.

---

## A. Postventa (M2) — Fabrizio

### A.1 Reclamos — semáforo de plazo con cuenta regresiva
| Antes | Después |
|---|---|
| ![](capturas/reclamos-antes.png) | ![](capturas/reclamos-despues.png) |

- **Problema:** en el wireframe W06 y el primer mockup, la columna "SLA" solo decía "En plazo" o "Próximo". El Gestor no sabía si "Próximo" eran horas o días y tenía que abrir cada reclamo para ver la fecha límite, que en el Libro de Reclamaciones tiene peso legal.
- **Mejora** ([propuesta 01](../mockups/propuestas-ux-ui/propuesta-01-sla-reclamos.md)):
  - La bandeja muestra el tiempo exacto dentro del badge: "Quedan 15 días", "Vence hoy", "Vencido (+5 días)" o "Atendido".
  - El color cambia según la urgencia (en plazo, por vencer, crítico y vencido).
  - El detalle muestra el plazo en días hábiles ("Quedan 5 días hábiles") y, si el reclamo ya se cerró, si se cumplió o se excedió.
  - Hay dos filtros separados, **Estado** (ciclo del reclamo) y **SLA** (urgencia), para no mezclar las dos cosas.
  - El buscador acepta el código de reclamo, el pedido o el cliente.
- **Heurística de Nielsen:** H1, *visibilidad del estado del sistema*, porque el plazo se ve sin abrir el caso. H6, *reconocer antes que recordar*, porque el Gestor ya no calcula fechas de memoria.
- **Implementado en:** [`a047023`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/a047023) feat(f6): dashboard y reclamos (mockups 01 y 07). Las pruebas de los textos del plazo están en `src/pages/Reclamos/formato.test.ts` ([`14f993a`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/14f993a)).

### A.2 Reclamos — formato imprimible y archivos del reclamo
| Antes | Después |
|---|---|
| ![](capturas/reclamos-formato-antes.png) | ![](capturas/reclamos-formato-despues.png) |

- **Problema:** para entregar la hoja de reclamación había que armarla aparte, y los archivos adjuntos no se veían en el detalle.
- **Mejora:** un modal genera el formato del reclamo listo para imprimir, con etiquetas legibles (por ejemplo, "Cobro indebido o no reconocido" en lugar de `COBRO_INDEBIDO_O_NO_RECONOCIDO`) y fechas en formato `DD/MM/AAAA`. El detalle muestra una tarjeta con los archivos adjuntos.
- **Heurística de Nielsen:** H2, *relación entre el sistema y el mundo real*, porque se usan palabras del negocio y no códigos internos. H7, *flexibilidad y eficiencia*, porque se imprime en un paso.
- **Implementado en:** [`308dc3e`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/308dc3e) (etiquetas, fecha e impresión) y [`f2fe080`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/f2fe080) (tarjeta de archivos).

### A.3 Reembolsos — origen diferenciado por color y acciones confirmadas
| Antes | Después |
|---|---|
| ![](capturas/reembolsos-antes.png) | ![](capturas/reembolsos-despues.png) |

- **Problema:** en el diseño base (W07), la columna "Origen" era texto gris igual al resto, así que el Gestor tenía que leer fila por fila para separar anulaciones de devoluciones al cuadrar caja.
- **Mejora** ([propuesta 03](../mockups/propuestas-ux-ui/propuesta-03-origen-reembolsos.md)):
  - El origen va en una píldora de color: **Anulación** en naranja y **Devolución** en azul.
  - Hay un filtro por origen.
  - Autorizar, ejecutar y reintentar piden confirmación en un modal que explica qué pasará. Por ejemplo: "se conservará la clave idempotente; no se creará un segundo reembolso".
  - El detalle muestra la línea de tiempo del reembolso.
- **Heurística de Nielsen:** H2, *relación con el mundo real*, porque se distinguen los dos orígenes del dinero. H5, *prevención de errores*, porque se confirma antes de mover dinero y se avisa que un reintento no duplica.
- **Implementado en:** [`b68799b`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/b68799b) (vista inicial con origen), [`66dec7b`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/66dec7b) (filtros y paginación) y [`4ceda8c`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/4ceda8c) (detalle e historial). Responsable de F4: Luis Alejandro.

### A.4 Dashboard — indicadores con comparación y acceso directo a lo urgente
| Antes | Después |
|---|---|
| ![](capturas/dashboard-antes.png) | ![](capturas/dashboard-despues.png) |

- **Problema:** el wireframe W01 mostraba cifras sueltas, sin decir si eran buenas o malas ni llevar a ningún lado. Para atender lo urgente, el Gestor tenía que ir al Hub de Postventa y buscar.
- **Mejora:**
  - Filtro por rango de fechas y canal.
  - Cada tarjeta compara contra el periodo anterior ("vs. periodo anterior") y explica la cifra al pie. Por ejemplo: "Anulados sobre pedidos creados en el periodo".
  - Gráficos de tendencia, ventas por canal y pedidos por estado.
  - Panel de **Atención prioritaria** con botones "Ver" y "Ver todas" que abren la bandeja ya filtrada; "Atrás" devuelve al Dashboard.
  - Los periodos sin datos lo dicen ("Sin ventas en el periodo") en vez de mostrar un gráfico vacío.
- **Heurística de Nielsen:** H1, *visibilidad del estado*, porque se ve la tendencia y la comparación. H7, *eficiencia*, porque se llega al caso urgente en un clic. H8, *diseño minimalista*, porque cada tarjeta tiene una sola cifra con su explicación.
- **Implementado en:** [`19e2c08`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/19e2c08) (rango de fechas e indicadores), [`4801598`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/4801598) (métricas por canal), [`8473371`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/8473371) y [`a7c873e`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/a7c873e) (panel de atención prioritaria), y [`6bb6d25`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/6bb6d25) (los indicadores salen de un endpoint de M1 en vez de paginar todos los pedidos, así que la pantalla carga más rápido).

### A.5 Atención prioritaria — una sola bandeja para lo urgente
| Antes | Después |
|---|---|
| ![](capturas/prioritarios-antes.png) | ![](capturas/prioritarios-despues.png) |

- **Problema:** los reclamos por vencer y las devoluciones pendientes estaban en pantallas distintas.
- **Mejora:** una bandeja junta reclamos ordenados por SLA, devoluciones y cambios pendientes de evaluación, con filtro por tipo y un botón que lleva a la pantalla donde se resuelve cada caso. Si un módulo no responde, la bandeja igual muestra lo que sí llegó, en vez de quedarse en blanco.
- **Heurística de Nielsen:** H1, *visibilidad del estado*, y H9, *ayudar a recuperarse de errores*, por la carga parcial con aviso.
- **Implementado en:** [`960a175`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/960a175) y [`0bd17e4`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/0bd17e4) (Joseph) y [`170a622`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/170a622) (enlace desde el Dashboard y coherencia de datos).

### A.6 Calificaciones y reportes — comparar periodos y exportar
| Antes | Después |
|---|---|
| ![](capturas/reportes-antes.png) | ![](capturas/reportes-despues.png) |

- **Problema:** el W08 solo mostraba el periodo actual. Para comparar o compartir el reporte había que copiar las cifras a mano.
- **Mejora:**
  - Los filtros de periodo y canal quedan visibles como "filtros aplicados".
  - El modal **Comparar** enfrenta el periodo elegido con el anterior de la misma duración.
  - El reporte se exporta a CSV (se abre en Excel).
  - La sección CSAT (Johan) usa los mismos filtros y avisa cuando la distribución no está disponible.
- **Heurística de Nielsen:** H6, *reconocer antes que recordar*, por los filtros visibles. H7, *eficiencia*, por la comparación y la exportación en un clic.
- **Implementado en:** [`c9a7fd1`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/c9a7fd1) (comparar y resumen), [`c83a265`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/c83a265) (exportar CSV) y [`5bd1eb5`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/5bd1eb5) y [`51de397`](https://github.com/Taller-SW-Web/G5-Ventas-Postventas-Frontend/commit/51de397) (CSAT, Johan).

### A.7 Medición — Lighthouse (Accesibilidad)
| Pantalla | Ruta | Puntaje | Captura |
|---|---|---|---|
| Reclamos | `/admin/postventa/reclamos` | __ / 100 | `capturas/lighthouse-reclamos.png` |
| Reembolsos | `/admin/postventa/reembolsos` | __ / 100 | `capturas/lighthouse-reembolsos.png` |
| Dashboard | `/admin/dashboard` | __ / 100 | `capturas/lighthouse-dashboard.png` |
| Atención prioritaria | `/admin/postventa/prioritarios` | __ / 100 | `capturas/lighthouse-prioritarios.png` |
| Calificaciones y reportes | `/admin/reportes` | __ / 100 | `capturas/lighthouse-reportes.png` |

**Prácticas de accesibilidad ya presentes:** botones de solo ícono con `aria-label` (por ejemplo, "Volver a Postventa" o "Cerrar detalle"), filtros con etiqueta visible, íconos decorativos con `alt=""` y secciones con `aria-label`.

**Observación para la siguiente iteración:** en Reembolsos, la píldora de origen usa letra de 8 px y la tabla de 10–11 px, por debajo de lo que recomienda `guia_ux_ui/tipografia.md`. Si Lighthouse lo marca, se documenta aquí como hallazgo.

---

## B. Ventas (M1) y cliente — Johan
Usar la misma plantilla. Sugerencias de mejoras a documentar:
- **B.1 Pedidos:** tarjetas de resumen que filtran la tabla con un clic ([propuesta 02](../mockups/propuestas-ux-ui/propuesta-02-kpi-filtros-pedidos.md)) y panel de detalle rápido con atajos a "Ver pedido" y "Anular".
- **B.2 Ingreso:** pantalla rediseñada con verificación OTP para cuentas de administrador y renovación de sesión sin volver a ingresar (commits `c4e09fc`, `b29ad0f` y `69c1777`, de Luis).
- **B.3 Mis pedidos (cliente):** listado propio con control por rol (`f489b66`, `dbe5f29`).
- **B.4 Detalle del pedido, Anulaciones y Devoluciones.**
- **B.5 Pantallas comunes:** cargando, vacío y error con botón "Reintentar" (`EstadoCarga`), acceso denegado y página no encontrada.
- **B.6 Medición:** tabla de Lighthouse igual a la de A.7.
