# C4 Nivel 1 — Diagrama de Contexto

Esta vista muestra el **Módulo D (Ventas y Postventa)** como una caja cerrada dentro del ecosistema de la plataforma de e-commerce deportivo, identificando los usuarios humanos y los seis módulos externos con los que intercambia operaciones reales.

![C4 Nivel 1 — Contexto del Módulo D](diagramas/c4-01-contexto.svg)

Archivo editable: [c4-01-contexto.drawio](drawio/c4-01-contexto.drawio)

---

## 1. Actores humanos

| Actor | Rol JWT (G7) | Interacción principal con el Módulo D |
|---|---|---|
| **Cliente** | `CLIENTE` | Consulta sus pedidos (`/mis-pedidos`), solicita anulaciones (F2), registra devoluciones o cambios con evidencias (F3), responde encuestas CSAT (F5) y presenta reclamos en el Libro de Reclamaciones (F6). |
| **Gestor de Ventas** | `ADMIN_VENTAS` | Opera el Portal del Gestor (`/admin/*`): monitorea el dashboard de KPIs, cambia pedidos a preparación y solicita despacho (F1), autoriza o rechaza anulaciones en preparación (F2), evalúa devoluciones y registra recepción física (F3), gestiona reembolsos (F4) y atiende reclamos bajo SLA (F6). |

> Los nombres `CLIENTE` y `ADMIN_VENTAS` corresponden al catálogo cerrado de roles emitido por Seguridad (G7). En auditoría interna (`ventas.historial_estado.actor`), las acciones del Gestor se registran bajo el actor de dominio `GESTOR`.

---

## 2. Sistemas externos

| Módulo | Dirección del tráfico | Propósito funcional | Mecanismo real |
|---|---|---|---|
| **G1 — Marketplace** | Bidireccional | Crea pedidos online, consulta historial/estado y registra CSAT; recibe notificaciones de avance logístico del envío. | REST + JWT S2S (`modulo-marketplace`) / Webhook saliente H-05 (`ShipmentStatusUpdated`). |
| **G3 — Chatbot** | Entrante | Crea pedidos conversacionales, notifica resultado de pago propio (`1.2`), consulta pedidos, solicita anulaciones (`1.7`) y opera F3–F6 en nombre del cliente. | REST + JWT S2S (`modulo-chatbot`) y JWT de cliente para F3–F6. |
| **G4 — Retail (POS)** | Entrante | Registra ventas presenciales (`PAGADO → ENTREGADO` inmediato con `comprobanteReferencia` y `CREDITO_CAMBIO`), busca pedidos por DNI/RUC (`1.4c`), consulta bandeja *pickup* (`1.15`) y confirma entregas en tienda (`1.16`). | REST + JWT S2S (`modulo-retail`). |
| **G7 — Seguridad** | Saliente | Autenticación de usuarios (login, 2FA OTP, refresh token), publicación de llaves públicas JWKS (RS256) y emisión de tokens M2M (`client_credentials`). | HTTPS directo desde Frontend y JWKS; **Azure APIM** para emisión de tokens M2M de M1 y M2. |
| **G2 — Despacho y Logística** | Bidireccional | M1 solicita la creación o cancelación del despacho; G2 notifica los 7 eventos del ciclo logístico (reprogramación, en camino, entregado, entrega fallida, cancelado). | REST + JWT S2S (`modulo-ventas` ↔ `modulo-despacho`, webhook `1.5`). |
| **G6 — Productos y Ofertas** | Bidireccional | M1 reserva/confirma/libera stock y valida/consume/libera cupones (HTTP H5 con polling durable); M2 consulta disponibilidad y solicita reintegro físico de stock; G6 consulta evidencia de cupón (`1.17`). | REST + JWT S2S vía Azure APIM de G6 (integración completada y verificada en modo real). |
