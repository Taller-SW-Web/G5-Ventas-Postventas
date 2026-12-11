"""Generador de diagramas C4 y de arquitectura final (Hito 6) para el Modulo D - Ventas y Postventa (G5).

Diseno ortogonal anti-telarana con paleta oficial C4, buses de distribucion limpios
y capas horizontales por responsabilidad. Refleja el estado real del codigo y despliegues
al 2026-12-10.
"""
from html import escape
from pathlib import Path
import textwrap

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "diagramas"
OUT.mkdir(parents=True, exist_ok=True)

FONT = "Segoe UI, Arial, Helvetica, sans-serif"

# Paleta oficial C4 limpia (sin colores chillones)
PAL_PERSON = ("#08427B", "#052E56", "#FFFFFF")
PAL_SYSTEM = ("#1168BD", "#0B4884", "#FFFFFF")
PAL_CONTAINER = ("#438DD5", "#2E6295", "#FFFFFF")
PAL_COMP = ("#85BBF0", "#5D92C4", "#0F2942")
PAL_COMP_ENTRY = ("#2E6DA4", "#1E4B73", "#FFFFFF")
PAL_COMP_INT = ("#5C85AD", "#3D5F80", "#FFFFFF")
PAL_DB = ("#1F7A5C", "#13523D", "#FFFFFF")
PAL_BROKER = ("#C26D1F", "#8A4B12", "#FFFFFF")
PAL_OBS = ("#5B4B8A", "#3D3161", "#FFFFFF")
PAL_EXT = ("#6B7280", "#4B5563", "#FFFFFF")
PAL_EXT_SIM = ("#F3F4F6", "#6B7280", "#1F2937")
PAL_CLOUD = ("#F8FAFC", "#94A3B8", "#334155")

LINE_COLOR = "#475569"
LINE_ASYNC = "#B45309"
LINE_OBS = "#5B4B8A"


class SvgCanvas:
    def __init__(self, w: int, h: int, title: str, subtitle: str):
        self.w = w
        self.h = h
        self.parts: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">',
            "<defs>",
            '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0,1 L9,5 L0,9 z" fill="{LINE_COLOR}"/></marker>',
            '<marker id="arrow-async" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0,1 L9,5 L0,9 z" fill="{LINE_ASYNC}"/></marker>',
            '<marker id="arrow-obs" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0,1 L9,5 L0,9 z" fill="{LINE_OBS}"/></marker>',
            "</defs>",
            f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>',
            f'<text x="{w / 2:.1f}" y="40" font-family="{FONT}" font-size="25" font-weight="700" '
            f'fill="#0F172A" text-anchor="middle">{escape(title)}</text>',
            f'<text x="{w / 2:.1f}" y="65" font-family="{FONT}" font-size="14" fill="#475569" '
            f'text-anchor="middle">{escape(subtitle)}</text>',
        ]

    def add(self, s: str) -> None:
        self.parts.append(s)

    def text(self, x: float, y: float, txt: str, size: float = 13, color: str = "#1E293B",
             weight: str = "400", anchor: str = "middle", italic: bool = False) -> None:
        st = ' font-style="italic"' if italic else ""
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}"{st}>{escape(txt)}</text>'
        )

    def wrap_lines(self, txt: str, max_chars: int) -> list[str]:
        out: list[str] = []
        for raw in txt.split("\n"):
            out.extend(textwrap.wrap(raw, width=max_chars) or [""])
        return out

    def boundary(self, x: float, y: float, w: float, h: float, title: str, subtitle: str = "",
                 fill: str = "#F8FAFC", stroke: str = "#94A3B8") -> None:
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.8" stroke-dasharray="9 5"/>'
        )
        self.text(x + 16, y + 24, title, 15, "#0F172A", "700", "start")
        if subtitle:
            self.text(x + 16, y + 42, subtitle, 12, "#475569", "400", "start", italic=True)

    def lane(self, x: float, y: float, w: float, h: float, title: str, fill: str = "#F8FAFC",
             stroke: str = "#CBD5E1") -> None:
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.5"/>'
        )
        self.text(x + 16, y + 23, title, 13, "#334155", "700", "start")

    def person(self, x: float, y: float, w: float, h: float, name: str, desc: str) -> None:
        bg, border, fg = PAL_PERSON
        cx = x + w / 2
        self.add(f'<circle cx="{cx:.1f}" cy="{y + 24}" r="22" fill="{bg}" stroke="{border}" stroke-width="2"/>')
        body_y = y + 48
        body_h = h - 48
        self.add(
            f'<rect x="{x}" y="{body_y}" width="{w}" height="{body_h}" rx="22" '
            f'fill="{bg}" stroke="{border}" stroke-width="2"/>'
        )
        self.text(cx, body_y + 26, name, 15, fg, "700")
        self.text(cx, body_y + 43, "[Persona]", 11, "#CBD5E1", italic=True)
        lines = self.wrap_lines(desc, max(16, int((w - 24) / 7)))
        for i, ln in enumerate(lines[:3]):
            self.text(cx, body_y + 62 + i * 16, ln, 12, fg)

    def box(self, x: float, y: float, w: float, h: float, title: str, tech: str, desc: str,
            palette=PAL_CONTAINER, dashed: bool = False) -> None:
        bg, border, fg = palette
        da = ' stroke-dasharray="7 4"' if dashed else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{bg}" '
            f'stroke="{border}" stroke-width="2"{da}/>'
        )
        cx = x + w / 2
        title_lines = self.wrap_lines(title, max(14, int((w - 20) / 8.5)))
        ty = y + 25
        for i, ln in enumerate(title_lines[:2]):
            self.text(cx, ty + i * 18, ln, 14.5, fg, "700")
        cur_y = ty + len(title_lines[:2]) * 18 + 2
        if tech:
            sub_col = "#E2E8F0" if fg == "#FFFFFF" else "#475569"
            self.text(cx, cur_y, tech, 11, sub_col, italic=True)
            cur_y += 18
        if desc:
            lines = self.wrap_lines(desc, max(16, int((w - 22) / 6.8)))
            for i, ln in enumerate(lines[:4]):
                self.text(cx, cur_y + i * 15.5, ln, 11.8, fg)

    def db(self, x: float, y: float, w: float, h: float, title: str, tech: str, desc: str,
           palette=PAL_DB) -> None:
        bg, border, fg = palette
        ry = 14
        cx = x + w / 2
        self.add(
            f'<path d="M{x},{y + ry} A{w / 2:.1f},{ry} 0 0 1 {x + w},{y + ry} '
            f'V{y + h - ry} A{w / 2:.1f},{ry} 0 0 1 {x},{y + h - ry} Z" '
            f'fill="{bg}" stroke="{border}" stroke-width="2"/>'
        )
        self.add(
            f'<ellipse cx="{cx:.1f}" cy="{y + ry}" rx="{w / 2:.1f}" ry="{ry}" '
            f'fill="{bg}" stroke="{border}" stroke-width="2"/>'
        )
        self.text(cx, y + 46, title, 14, fg, "700")
        self.text(cx, y + 63, tech, 11, "#D1FAE5", italic=True)
        lines = self.wrap_lines(desc, max(14, int((w - 20) / 6.8)))
        for i, ln in enumerate(lines[:3]):
            self.text(cx, y + 81 + i * 15, ln, 11.5, fg)

    def line(self, pts: list[tuple[float, float]], label: str | None = None,
             lpos: tuple[float, float] | None = None, dashed: bool = False,
             arrow_end: bool = True, arrow_start: bool = False, kind: str = "sync") -> None:
        color = LINE_COLOR
        marker = "arrow"
        if kind == "async":
            color = LINE_ASYNC
            marker = "arrow-async"
        elif kind == "obs":
            color = LINE_OBS
            marker = "arrow-obs"
        d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        da = ' stroke-dasharray="7 4"' if dashed else ""
        m_end = f' marker-end="url(#{marker})"' if arrow_end else ""
        m_start = f' marker-start="url(#{marker})"' if arrow_start else ""
        self.add(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-linejoin="round"{da}{m_start}{m_end}/>'
        )
        if label:
            if lpos is None:
                mid = len(pts) // 2
                p1, p2 = pts[max(0, mid - 1)], pts[mid]
                lpos = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
            self.pill(lpos[0], lpos[1], label, color)

    def pill(self, x: float, y: float, label: str, border_color: str = "#CBD5E1") -> None:
        lines = label.split("\n")
        max_len = max(len(ln) for ln in lines)
        bw = max(64, max_len * 6.5 + 16)
        bh = len(lines) * 14.5 + 8
        self.add(
            f'<rect x="{x - bw / 2:.1f}" y="{y - bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
            f'rx="5" fill="#FFFFFF" stroke="{border_color}" stroke-width="1"/>'
        )
        start_y = y - bh / 2 + 15
        for i, ln in enumerate(lines):
            self.text(x, start_y + i * 14.5, ln, 11.2, "#1E293B", "500")

    def legend(self, x: float, y: float, items: list[tuple[tuple[str, str, str], str, bool]]) -> None:
        item_w = 215
        total_w = len(items) * item_w + 20
        self.add(
            f'<rect x="{x}" y="{y}" width="{total_w}" height="42" rx="8" '
            f'fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>'
        )
        for i, (pal, label, dashed) in enumerate(items):
            ix = x + 14 + i * item_w
            da = ' stroke-dasharray="4 3"' if dashed else ""
            self.add(
                f'<rect x="{ix}" y="{y + 11}" width="24" height="20" rx="4" '
                f'fill="{pal[0]}" stroke="{pal[1]}" stroke-width="1.5"{da}/>'
            )
            self.text(ix + 32, y + 25, label, 12, "#334155", "500", "start")

    def save(self, filename: str) -> None:
        self.add("</svg>")
        (OUT / filename).write_text("\n".join(self.parts), encoding="utf-8")


# ==============================================================================
# 1. C4 NIVEL 1 — CONTEXTO DEL SISTEMA
# ==============================================================================
def build_c4_context() -> None:
    c = SvgCanvas(
        1720, 980,
        "Módulo D: Ventas y Postventa (G5) — C4 Nivel 1: Contexto del Sistema",
        "Arquitectura Final Actualizada (Hito 6 · 2026-12-11) · Actores e integraciones reales"
    )

    # Franja 1: Personas (arriba)
    c.person(260, 100, 260, 150, "Cliente", "Consulta sus pedidos, solicita devoluciones, reclamos y califica CSAT")
    c.person(730, 100, 260, 150, "Gestor de Ventas", "Rol ADMIN_VENTAS: gestiona pedidos, despachos, anulaciones, F3–F6 y KPIs")
    c.person(1200, 100, 260, 150, "Vendedor POS", "Registra ventas en tienda, cambios de prenda y entrega Pickup (vía G4)")

    # Bus superior Personas -> G5
    c.line([(390, 250), (390, 295)], arrow_end=False)
    c.line([(860, 250), (860, 355)], "Portal Web / Admin\n[HTTPS + JWT]", (860, 315))
    c.line([(1330, 250), (1330, 295)], arrow_end=False)
    c.line([(390, 295), (1330, 295)], arrow_end=False)
    c.pill(580, 295, "Compras, /mis-pedidos y postventa")
    c.pill(1130, 295, "Ventas mostrador y Pickup (vía Retail)")

    # Franja 2: Sistema G5 (centro)
    c.box(
        560, 355, 600, 165,
        "Módulo D — Ventas y Postventa (G5)",
        "[Sistema de Software · M1 Ventas + M2 Postventa + Portal Web]",
        "Fuente única de verdad del ciclo de vida del pedido (F1), anulaciones (F2), devoluciones/cambios (F3), reembolsos (F4), CSAT (F5), Libro de Reclamaciones y Dashboard (F6).",
        PAL_SYSTEM
    )

    # Bus horizontal inferior hacia los 7 sistemas externos (cero cruces)
    bus_y = 595
    c.line([(860, 520), (860, bus_y)], arrow_end=False)
    c.line([(135, bus_y), (1585, bus_y)], arrow_end=False)

    externals = [
        (30, "G1 Marketplace", "[Canal Web · Integrado]", "Crea/consulta pedidos, CSAT y recibe webhook H-05", "REST + H-05", PAL_EXT, False),
        (255, "G2 Despacho", "[Logística · 100% Cerrado]", "Recibe despachos/cancelaciones y notifica 7 eventos", "REST + Webhook", PAL_EXT, False),
        (480, "G3 Chatbot", "[Canal IA · Integrado]", "Checkout, pago 1.2, anulación, /me y F3–F6", "REST S2S + JWT", PAL_EXT, False),
        (705, "G4 Retail POS", "[Canal Tienda · Integrado]", "Ventas, CREDITO_CAMBIO, Pickup 1.15/1.16 y 1.4c", "REST S2S", PAL_EXT, False),
        (930, "G6 Productos", "[Catálogo/Stock · Integrado]", "Reservas, cupones, reintegros y evidencia-cupon", "HTTP H5 / APIM", PAL_EXT, False),
        (1155, "G7 Seguridad", "[IAM · 100% Integrado]", "Login/MFA, JWKS RS256 y tokens M2M (Azure APIM)", "JWT / APIM", PAL_EXT, False),
        (1380, "Grafana Cloud", "[Observabilidad · Hito 6]", "Scraping de métricas Prometheus de los 4 servicios", "Metrics / Auth", PAL_OBS, False),
    ]
    for x, title, tech, desc, lbl, pal, dashed in externals:
        cx = x + 105
        c.line([(cx, bus_y), (cx, 690)], lbl, (cx, 642), dashed=dashed, arrow_start=True, arrow_end=True)
        c.box(x, 690, 210, 170, title, tech, desc, pal, dashed=dashed)

    c.legend(420, 900, [
        (PAL_PERSON, "Persona / Actor", False),
        (PAL_SYSTEM, "Sistema Propio (G5)", False),
        (PAL_EXT, "Sistema Externo Integrado", False),
        (PAL_OBS, "Observabilidad (Hito 6)", False),
    ])
    c.save("c4-01-contexto.svg")


# ==============================================================================
# 2. C4 NIVEL 2 — CONTENEDORES (FLUJO LIMPIO POR FRANJAS)
# ==============================================================================
def build_c4_containers() -> None:
    c = SvgCanvas(
        1920, 1175,
        "Módulo D: Ventas y Postventa (G5) — C4 Nivel 2: Contenedores",
        "Arquitectura real en producción (Hito 6 · 2026-12-11) · G1/G4 vía Gateway, G3/G2/G6 directo, eventos M1→M2 por HTTP"
    )

    # Columna izquierda: Usuarios y Canales (cada sistema aparece UNA sola vez)
    c.person(35, 128, 235, 125, "Gestor / Cliente", "Navegador web (ADMIN_VENTAS y CLIENTE)")
    c.box(35, 290, 235, 115, "G4 Retail POS", "[Canal Tienda · Vía Gateway]", "Ventas 1.1, CREDITO_CAMBIO, 1.4c y Pickup 1.15/1.16", PAL_EXT)
    c.box(35, 435, 235, 120, "G1 Marketplace", "[Canal Web · Vía Gateway]", "Crea/consulta pedidos, CSAT y recibe webhook H-05", PAL_EXT)
    c.box(35, 605, 235, 125, "G3 Chatbot", "[Canal IA · Directo M1/M2]", "Checkout, pago 1.2, anulación, /me y F3–F6", PAL_EXT)

    # Limite del Sistema G5
    c.boundary(360, 95, 1140, 975, "Sistema G5 — Ventas y Postventa", "Despliegue real en Vercel, Render, Supabase y CloudAMQP (inactivo)")

    # Sub-bloque Vercel
    c.boundary(385, 128, 325, 125, "Vercel", "Frontend SPA", "#F5F3FF", "#A78BFA")
    c.box(405, 158, 285, 82, "Portal Web G5", "[React + Vite + Mantine UI]", "Consola Gestor (/admin/*) y /mis-pedidos", PAL_CONTAINER)

    # Sub-bloque Render (4 contenedores Docker)
    c.boundary(385, 275, 1090, 490, "Render (4 Contenedores Docker · Java 21 + Spring Boot)", "Auto-Deploy tras CI · Exponen /actuator/prometheus (Basic Auth)", "#EFF6FF", "#93C5FD")
    c.box(785, 305, 260, 82, "API Gateway", "[g5-api-gateway]", "FE, G1 y G4 · /api/v1, /api/v2, CORS y JWKS", PAL_COMP_ENTRY)
    c.box(415, 455, 340, 150, "M1 — Servicio Ventas", "[g5-servicio-ventas]", "F1 Pedidos, F2 Anulaciones, Pickup 1.15/1.16, CREDITO_CAMBIO, 1.4c, 1.17 evidencia-cupon y JWKS", PAL_SYSTEM)
    c.box(1075, 455, 340, 150, "M2 — Servicio Postventa", "[g5-ventas-postventas-backend]", "F3 Devoluciones/Cambios, F4 Reembolsos, F5 CSAT, F6 Reclamos, Dashboard y JWKS", PAL_SYSTEM)
    c.box(800, 625, 230, 122, "Simulador Pasarela", "[g5-simulador-pasarela]", "Cobros Marketplace (1.2) y extornos F4 (sin BD)", PAL_COMP_INT)

    # Sub-bloque Persistencia y Mensajeria
    c.boundary(385, 795, 1090, 215, "Persistencia Aislada (Supabase) y Mensajería (CloudAMQP)", "Database-per-Service estricto (RNF-07): sin esquemas compartidos ni JOINs cruzados", "#ECFDF5", "#6EE7B7")
    c.db(415, 845, 235, 148, "PostgreSQL · ventas", "[Supabase · Esquema M1]", "pedido, pago, anulacion, historial, outbox, notificacion_envio", PAL_DB)
    c.box(785, 855, 260, 128, "RabbitMQ (CloudAMQP)", "[Implementado H5 · No activado]", "EVENTOS_ASINCRONOS no config. (default false)", PAL_EXT_SIM, dashed=True)
    c.db(1075, 845, 180, 148, "PostgreSQL · postventa", "[Supabase · Esquema M2]", "devolucion, reembolso, reclamo, csat, evento_recibido", PAL_DB)
    c.db(1275, 845, 175, 148, "Storage Privado", "[Supabase Storage]", "Bucket evidencias F3 (URLs firmadas)", PAL_DB)

    # Columna derecha: Sistemas Externos Backend y Observabilidad (cada uno UNA sola vez)
    c.box(1610, 140, 275, 130, "G7 Seguridad (IAM)", "[Render + Azure APIM]", "Login/2FA/Refresh (FE), JWKS RS256 y tokens M2M vía APIM", PAL_EXT)
    c.box(1610, 345, 275, 130, "G2 Despacho", "[Render · Directo a M1]", "POST /despachos, /cancelacion y Webhook 1.5 (7 eventos) a M1", PAL_EXT)
    c.box(1610, 530, 275, 138, "G6 Productos y Ofertas", "[Azure APIM · Directo 1.17]", "Stock/cupones HTTP H5 (M1), reintegros (M2) y 1.17 directo a M1", PAL_EXT, dashed=False)
    c.box(1610, 725, 275, 120, "Grafana Cloud", "[Observabilidad Hito 6]", "Scrapea /actuator/prometheus (Basic Auth) de los 4 servicios", PAL_OBS)

    # Conexiones ortogonales limpias (cero cruces a la izquierda)
    c.line([(270, 198), (405, 198)], "HTTPS", (338, 184))
    c.line([(690, 198), (1610, 198)], "Login, 2FA/OTP y Refresh Token [HTTPS directo a G7]", (1150, 184))
    c.line([(545, 240), (545, 262), (915, 262), (915, 305)], "REST + JWT", (740, 252))

    # G4 y G1 -> API Gateway (vía Gateway en producción)
    c.line([(270, 335), (785, 335)], "G4 S2S (vía Gateway)", (520, 323))
    c.line([(270, 462), (328, 462), (328, 368), (785, 368)], "G1 REST/JWT (vía Gateway)", (555, 356))
    # Webhook saliente H-05 de M1 -> G1
    c.line([(415, 522), (270, 522)], "Webhook H-05", (342, 508))

    # G3 Chatbot -> M1 y M2 directo (por Cloudflare)
    c.line([(270, 642), (328, 642), (328, 575), (415, 575)], "G3 directo", (342, 628))
    c.line([(270, 695), (310, 695), (310, 1038), (1460, 1038), (1460, 575), (1415, 575)], "G3 Chatbot directo a M2 (F3–F6 con JWT cliente)", (915, 1026))

    # API Gateway -> M1 y M2
    c.line([(855, 387), (855, 412), (585, 412), (585, 455)], "/api/v1/**", (695, 400))
    c.line([(975, 387), (975, 412), (1245, 412), (1245, 455)], "/api/v2/**", (1135, 400))

    # M1 <-> M2 (Eventos por HTTP activo + Reembolso F4 + Reemplazo 1.11)
    c.line([(755, 482), (1075, 482)], "POST /v2/eventos (HTTP activo)", (915, 470))
    c.line([(755, 525), (1075, 525)], "POST /v2/reembolsos (F4)", (915, 513))
    c.line([(1075, 568), (755, 568)], "1.3 / 1.11 Reemplazo (F3)", (915, 556))

    # M1/M2 <-> Pasarela
    c.line([(725, 605), (725, 685), (800, 685)], "Cobro MKT (1.2)", (710, 645), arrow_start=True, arrow_end=True)
    c.line([(1105, 605), (1105, 685), (1030, 685)], "Extorno F4", (1120, 645))

    # Persistencia y Mensajeria (RabbitMQ punteado = inactivo en prod)
    c.line([(532, 605), (532, 845)], "JDBC", (505, 725))
    c.line([(685, 605), (685, 775), (855, 775), (855, 855)], "AMQP (inactivo)", (770, 764), dashed=True, kind="async")
    c.line([(975, 855), (975, 775), (1145, 775), (1145, 605)], "AMQP (inactivo)", (1060, 764), dashed=True, kind="async")
    c.line([(1195, 605), (1195, 845)], "JDBC", (1222, 725))
    c.line([(1362, 605), (1362, 845)], "Evidencias", (1395, 725))

    # Bus Derecho: M1 y M2 <-> G7, G2, G6
    c.line([(700, 455), (700, 434), (1237, 434)], arrow_end=False)
    c.add('<path d="M 1237 434 A 8 8 0 0 1 1253 434" fill="none" stroke="#334155" stroke-width="1.7"/>')
    c.line([(1253, 434), (1545, 434)], "M1 ↔ G2/G6/G7", (1475, 421), arrow_start=False, arrow_end=False)
    c.line([(1415, 520), (1545, 520)], "M2 ↔ G6/G7", (1485, 507), arrow_end=False)
    c.line([(1545, 232), (1545, 600)], arrow_end=False)
    c.line([(1545, 232), (1610, 232)], "JWKS + APIM", (1578, 218))
    c.line([(1545, 410), (1610, 410)], "REST + 1.5", (1578, 396), arrow_start=True, arrow_end=True)
    c.line([(1545, 600), (1610, 600)], "H5 + 1.17", (1578, 586), dashed=False, arrow_start=True, arrow_end=True)

    # Grafana Cloud -> Render
    c.line([(1610, 785), (1500, 785), (1500, 690), (1475, 690)], "Scrape /prometheus", (1555, 770), dashed=True, kind="obs")

    c.legend(190, 1088, [
        (PAL_PERSON, "Persona / Actor", False),
        (PAL_SYSTEM, "Microservicio G5 (M1 / M2)", False),
        (PAL_COMP_ENTRY, "Gateway / Frontend / Pasarela", False),
        (PAL_DB, "Persistencia (Supabase)", False),
        (PAL_EXT_SIM, "RabbitMQ (H5, inactivo)", True),
        (PAL_EXT, "Módulo Externo Integrado", False),
        (PAL_OBS, "Observabilidad (H6)", False),
    ])
    c.text(960, 1154, "Nota: EVENTOS_ASINCRONOS no está configurada en Render (por defecto false: M1 → M2 por HTTP). G1 y G4 entran por API Gateway; G3, G2 y G6 (1.17) llaman directo a M1/M2.", 11.5, "#64748B")
    c.save("c4-02-contenedores.svg")


# ==============================================================================
# 3A. C4 NIVEL 3 — COMPONENTES M1 (SERVICIO VENTAS) EN 4 CAPAS
# ==============================================================================
def build_c4_comp_m1() -> None:
    c = SvgCanvas(
        1720, 1060,
        "M1 — Servicio Ventas (servicio-ventas) — C4 Nivel 3: Componentes",
        "Arquitectura en 4 capas limpias · Java 21 + Spring Boot · Esquema aislado ventas"
    )

    # Capa 1: Entrada y Seguridad
    c.lane(40, 95, 1640, 185, "CAPA 1 · Adaptadores de Entrada, Seguridad JWT y Observabilidad", "#F1F5F9", "#94A3B8")
    c.box(70, 140, 290, 120, "PedidoController", "[REST /api/v1/pedidos/**]", "1.1 crear, 1.2 pago, 1.3 detalle, 1.4/1.4b/1.4c, 1.11 reemplazos, 1.12–1.16", PAL_COMP_ENTRY)
    c.box(390, 140, 270, 120, "AnulacionController", "[REST /anulaciones]", "1.7 solicitar anulación, 1.8 bandeja, 1.9 resolver (F2)", PAL_COMP_ENTRY)
    c.box(690, 140, 290, 120, "DespachoEventosController", "[REST /integraciones/despachos]", "1.5 Webhook de 7 eventos de G2 (siempre 200, idempotencia por idEvento)", PAL_COMP_ENTRY)
    c.box(1010, 140, 300, 120, "EvidenciaCuponController", "[REST /productos/.../evidencia-cupon]", "1.17 Solo promotions-svc (G6), scope evidencia-cupon:leer, no-store", PAL_COMP_ENTRY)
    c.box(1340, 140, 310, 120, "SecurityConfig + Filtros", "[JWT JWKS + Basic Auth]", "ValidadorToken (api-ventas), MetricasBasicAuthFilter, CorrelationId", PAL_OBS)

    # Capa 2: Servicios de Dominio
    c.lane(40, 325, 1640, 195, "CAPA 2 · Servicios de Dominio y Máquina de Estados (Lógica de Negocio)", "#EFF6FF", "#93C5FD")
    c.box(70, 370, 245, 130, "CrearPedidoService + Validador", "[F1 · ESP-01]", "Valida payload, montos, RETAIL (CREDITO_CAMBIO), RECOJO_TIENDA e Idempotency-Key", PAL_COMP)
    c.box(340, 370, 240, 130, "NotificacionPagoService", "[F1 · 1.2]", "Procesa cobros, idempotencia por transaccionId y reembolso si ya ANULADO", PAL_COMP)
    c.box(605, 370, 245, 130, "MaquinaEstados", "[F1 · ESP-03]", "Único punto de cambio de estado, auditoría en historial_estado y outbox", PAL_SYSTEM)
    c.box(875, 370, 245, 130, "AnulacionService + Reembolso", "[F2 · ESP-05 / ESP-06]", "Anulación directa/autorizada, cancela despacho y dispara reembolso a M2", PAL_COMP)
    c.box(1145, 370, 245, 130, "Pickup + Reemplazo + Despacho", "[1.11 / 1.12–1.16]", "PickupPedidoService, ReemplazoService (F3) y DespachoPedidoService", PAL_COMP)
    c.box(1415, 370, 235, 130, "EventoDespacho + EvidenciaCupon", "[1.5 / 1.17]", "Aplica eventos G2 (fecha estimada, H-05) y arma snapshot de cupón", PAL_COMP)

    # Capa 3: Integraciones Salientes y Schedulers
    c.lane(40, 565, 1640, 190, "CAPA 3 · Integraciones Externas, Outbox y Recuperación Asíncrona", "#FFFBEB", "#FCD34D")
    c.box(70, 610, 255, 125, "Productos + CuponesClient", "[HTTP H5 + SeguimientoProductos]", "Reservas/consumos/cupones y polling durable con backoff (APIM G6)", PAL_COMP_INT)
    c.box(350, 610, 235, 125, "DespachoClient", "[HTTP · G2]", "POST /despachos y /cancelacion (Idempotency-Key determinística)", PAL_COMP_INT)
    c.box(610, 610, 245, 125, "PostventaClient + Outbox", "[HTTP activo · AMQP inactivo]", "POST /api/v2/eventos (HTTP) y /reembolsos; RabbitMQ (H5) apagado", PAL_COMP_INT)
    c.box(880, 610, 245, 125, "MarketplaceClient + Notificador", "[Webhook H-05]", "EnvioNotificacionesScheduler + token propio de G1 o G7 + Correlation-Id", PAL_COMP_INT)
    c.box(1150, 610, 225, 125, "PasarelaClient", "[HTTP · Simulador]", "Solicita cobros para pedidos MARKETPLACE", PAL_COMP_INT)
    c.box(1400, 610, 250, 125, "TokenServicio", "[OAuth2 · Azure APIM G7]", "Caché thread-safe client_credentials con Ocp-Apim-Subscription-Key", PAL_COMP_INT)

    # Capa 4: Persistencia
    c.lane(40, 800, 1640, 180, "CAPA 4 · Repositorios JPA y Base de Datos Aislada (Supabase · esquema ventas)", "#ECFDF5", "#6EE7B7")
    c.box(80, 845, 420, 110, "Repositorios JPA (Spring Data)", "[PedidoRepository, Pago, Anulacion, Historial]", "Bloqueo pesimista (FOR UPDATE), Specifications (1.4/1.4c) y queries de KPIs/Pickup", PAL_COMP)
    c.box(550, 845, 430, 110, "Repositorios de Resiliencia", "[OutboxEvento, EventoRecibido, NotificacionEnvio]", "Garantizan entrega al menos una vez y deduplicación (G2:, H5:, pasarela)", PAL_COMP)
    c.db(1060, 828, 570, 138, "PostgreSQL · esquema ventas (Supabase)", "[Database-per-Service · Exclusivo M1]", "pedido, detalle_pedido, pago, historial_estado, anulacion, outbox_evento, evento_recibido, notificacion_envio, solicitud_reembolso", PAL_DB)

    # Conectores limpios entre capas (buses horizontales, cero telaranas)
    c.line([(860, 280), (860, 325)], "Delega a servicios de dominio", (860, 302))
    c.line([(860, 520), (860, 565)], "Invoca integraciones y encola en Outbox", (860, 542))
    c.line([(860, 755), (860, 800)], "Persiste entidades, historial y tablas de control", (860, 777))
    c.line([(980, 900), (1060, 900)], "JDBC", (1020, 886))

    c.text(860, 1025, "Nota: Todos los clientes de Capa 3 usan TokenServicio (Azure APIM G7). Los controllers de Capa 1 pasan primero por SecurityConfig (JWKS RS256).", 12, "#64748B")
    c.save("c4-03a-componentes-m1.svg")


# ==============================================================================
# 3B. C4 NIVEL 3 — COMPONENTES M2 (SERVICIO POSTVENTA) EN 4 CAPAS
# ==============================================================================
def build_c4_comp_m2() -> None:
    c = SvgCanvas(
        1720, 1020,
        "M2 — Servicio Postventa (servicio-postventa) — C4 Nivel 3: Componentes",
        "Arquitectura en 4 capas limpias · Java 21 + Spring Boot · Esquema aislado postventa + Supabase Storage"
    )

    # Capa 1: Entrada y Seguridad
    c.lane(40, 95, 1640, 185, "CAPA 1 · Adaptadores de Entrada (REST · HTTP POST /eventos; RabbitMQ H5 apagado) y Seguridad", "#F1F5F9", "#94A3B8")
    c.box(70, 140, 260, 120, "DevolucionController", "[REST /api/v2/devoluciones]", "2.1 upload evidencia, 2.2 registrar, 2.3/2.4/2.4b, 2.5 resolución, 2.5b recepción", PAL_COMP_ENTRY)
    c.box(355, 140, 240, 120, "ReembolsoController", "[REST /api/v2/reembolsos]", "2.6 procesar (X-Idempotency-Key), 2.6b listar, 2.6c detalle", PAL_COMP_ENTRY)
    c.box(620, 140, 250, 120, "Reclamo + Calificacion", "[REST /reclamos y /csat]", "2.7 CSAT (1/3/5), 2.8–2.10b reclamos, 2.11 respuesta del Gestor", PAL_COMP_ENTRY)
    c.box(895, 140, 230, 120, "DashboardController", "[REST /api/v2/dashboard]", "2.12 métricas agregadas (devoluciones, reembolsos, CSAT, SLA)", PAL_COMP_ENTRY)
    c.box(1150, 140, 240, 120, "EventosController (+ Rabbit H5)", "[POST /eventos HTTP · AMQP off]", "2.13 Recibe pedido.pagado, anulado, entregado por HTTP (RabbitMQ inactivo)", PAL_COMP_ENTRY)
    c.box(1415, 140, 235, 120, "SecurityConfig + Filtros", "[JWT JWKS + Basic Auth]", "ValidadorToken (api-postventa), MetricasBasicAuthFilter", PAL_OBS)

    # Capa 2: Servicios de Dominio
    c.lane(40, 325, 1640, 195, "CAPA 2 · Servicios de Dominio (F3, F4, F5, F6 y Proyecciones)", "#EFF6FF", "#93C5FD")
    c.box(70, 370, 290, 130, "Devolucion + RecepcionService", "[F3 · ESP-07 / ESP-08]", "Plazo 7 días, evidencias obligatorias, recepción física, resolución CAMBIO o DEVOLUCION_DINERO", PAL_SYSTEM)
    c.box(390, 370, 280, 130, "ReembolsoService", "[F4 · ESP-09 / ESP-10]", "Idempotencia estricta por X-Idempotency-Key, validación contra M1 y extorno en pasarela", PAL_COMP)
    c.box(700, 370, 280, 130, "ReclamoService + CalculadoraSla", "[F6 · ESP-13 / ESP-14]", "Catálogo cerrado de 5 motivos, plazo legal de 15 días hábiles y seguimiento por código", PAL_COMP)
    c.box(1010, 370, 290, 130, "Calificacion + DashboardService", "[F5 / F6 · ESP-11 / ESP-15]", "Registra CSAT verificando titular/ENTREGADO y consulta agregados de métricas", PAL_COMP)
    c.box(1330, 370, 320, 130, "EventoPedidoService + Proyecciones", "[Eventos M1 → M2]", "Deduplica en evento_recibido, actualiza KPIs, cierra reemplazos F3 y reintegra cambioTienda", PAL_SYSTEM)

    # Capa 3: Integraciones Salientes
    c.lane(40, 565, 1640, 180, "CAPA 3 · Clientes de Integración Saliente (M2 no llama a Despacho ni a /usuarios de G7)", "#FFFBEB", "#FCD34D")
    c.box(80, 610, 350, 115, "VentasClient (M1)", "[HTTP · ventas:pedidos:consultar/reemplazar]", "Consulta pedido 1.3 (titularidad/ENTREGADO) y solicita orden de reemplazo 1.11", PAL_COMP_INT)
    c.box(465, 610, 355, 115, "ProductosClient (G6)", "[HTTP · disponibilidad y reintegros]", "GET /inventario/disponibilidad y POST /inventario/reintegros (F3 y cambioTienda)", PAL_COMP_INT)
    c.box(855, 610, 350, 115, "PasarelaClient + AlmacenEvidencias", "[HTTP Simulador + Supabase Storage]", "Ejecuta extornos idempotentes (F4) y almacena evidencias en bucket privado", PAL_COMP_INT)
    c.box(1240, 610, 405, 115, "TokenServicio (M2)", "[OAuth2 · Azure APIM G7]", "Obtiene token client_credentials de modulo-postventa con Ocp-Apim-Subscription-Key", PAL_COMP_INT)

    # Capa 4: Persistencia
    c.lane(40, 790, 1640, 175, "CAPA 4 · Repositorios JPA, Base de Datos Aislada (postventa) y Almacenamiento", "#ECFDF5", "#6EE7B7")
    c.box(80, 835, 480, 105, "Repositorios JPA (Spring Data)", "[Devolucion, Reembolso, Reclamo, Calificacion, EventoRecibido]", "Aislamiento total de M1; tablas propias, índices de idempotencia y agregados de dashboard", PAL_COMP)
    c.db(620, 818, 560, 135, "PostgreSQL · esquema postventa (Supabase)", "[Database-per-Service · Exclusivo M2]", "devolucion, evidencia_devolucion, recepcion_devolucion, reembolso, reclamo, calificacion, evento_recibido, agregado_metricas", PAL_DB)
    c.db(1240, 818, 400, 135, "Supabase Storage · evidencias", "[Almacenamiento Privado]", "Imágenes (JPEG/PNG/WEBP) y documentos PDF <= 5 MB", PAL_DB)

    # Conectores limpios entre capas
    c.line([(860, 280), (860, 325)], "Delega a servicios de dominio", (860, 302))
    c.line([(860, 520), (860, 565)], "Consulta M1, reintegra en G6, extorna en Pasarela", (860, 542))
    c.line([(860, 745), (860, 790)], "Persiste expedientes, proyecciones y archivos", (860, 767))
    c.line([(560, 888), (620, 888)], "JDBC", (590, 874))

    c.text(860, 995, "Nota: Un CAMBIO (F3) lo ejecuta M1 mediante orden de reemplazo (1.11); M2 nunca coordina directamente con Despacho (G2).", 12, "#64748B")
    c.save("c4-03b-componentes-m2.svg")


# ==============================================================================
# 4. DESPLIEGUE REAL — HITO 6
# ==============================================================================
def build_c4_deployment() -> None:
    c = SvgCanvas(
        1780, 1060,
        "Módulo D: Ventas y Postventa (G5) — Diagrama de Despliegue Final (Hito 6)",
        "Infraestructura real en producción (2026-12-11): Vercel, Render, Supabase, CloudAMQP, Grafana Cloud y Azure APIM"
    )

    # Nodo 1: Vercel
    c.boundary(40, 100, 350, 240, "Vercel (Edge / HTTPS)", "Auto-deploy desde GitHub Actions", "#F5F3FF", "#A78BFA")
    c.box(65, 160, 300, 150, "Frontend-Venta-Postventa", "[React 19 + Vite + Mantine UI]", "Portal Gestor (/admin/*) y Cliente (/mis-pedidos)\nLighthouse Accesibilidad: 100 en prod\nCabeceras OWASP en vercel.json", PAL_CONTAINER)

    # Nodo 2: Render
    c.boundary(450, 100, 840, 440, "Render (Plan Free · 4 Contenedores Docker)", "Auto-Deploy: After CI Checks Pass · Cold start ~40–120 s tras 15 min inactivo", "#EFF6FF", "#60A5FA")
    c.box(480, 165, 360, 145, "g5-api-gateway.onrender.com", "[Docker · Spring Cloud Gateway]", "SEGURIDAD_HABILITADA=true (desde 09/12)\nCORS, Correlation-Id, /actuator/prometheus", PAL_COMP_ENTRY)
    c.box(900, 165, 360, 145, "g5-servicio-ventas.onrender.com", "[Docker · M1 Ventas · Java 21]", "SEGURIDAD_HABILITADA=true\nPASARELA_SIMULADA=false · POSTVENTA_SIMULADO=false\nINTEGRACION_SIMULADA=false (G6) · CUPONES_SIMULADO=false", PAL_SYSTEM)
    c.box(480, 360, 360, 145, "g5-ventas-postventas-backend.onrender.com", "[Docker · M2 Postventa · Java 21]", "SEGURIDAD_HABILITADA=true · INTEGRACION_SIMULADA=false (11/12)\nEVIDENCIAS_ALMACEN=supabase\nSECURITY_APIM_KEY (Azure APIM G7)", PAL_SYSTEM)
    c.box(900, 360, 360, 145, "g5-simulador-pasarela.onrender.com", "[Docker · Simulador · Java 21]", "Cobros Marketplace y extornos F4\nRegla PASARELA_RECHAZAR_MONTOS\n/actuator/prometheus (Basic Auth)", PAL_COMP_INT)

    # Nodo 3: Supabase + CloudAMQP
    c.boundary(450, 595, 840, 260, "Capa de Datos y Mensajería Administrada", "Conexiones TLS cifradas desde Render", "#ECFDF5", "#34D399")
    c.db(480, 650, 240, 175, "Supabase PostgreSQL", "[Esquema ventas]", "Exclusivo de M1\nJDBC sobre TLS (SSL)", PAL_DB)
    c.db(750, 650, 240, 175, "Supabase PostgreSQL", "[Esquema postventa]", "Exclusivo de M2\n+ Bucket privado evidencias", PAL_DB)
    c.box(1020, 665, 240, 150, "CloudAMQP (RabbitMQ)", "[Implementado H5 · Inactivo]", "EVENTOS_ASINCRONOS no config. (default false)\nEventos M1 → M2 salen por HTTP", PAL_EXT_SIM, dashed=True)

    # Nodo 4: Observabilidad (abajo izquierda)
    c.boundary(40, 595, 350, 260, "Grafana Cloud (Hito 6)", "Monitoreo y métricas en producción", "#F5F3FF", "#8B5CF6")
    c.box(65, 660, 300, 165, "Prometheus + Dashboards", "[Scrape /actuator/prometheus]", "Autenticación Basic Auth (MetricasBasicAuthFilter)\nMétricas JVM, HTTP, latencia y salud de los 4 servicios Render", PAL_OBS)

    # Nodo 5: Ecosistema Externo (derecha)
    c.boundary(1360, 100, 380, 755, "Nubes de Módulos Externos", "Comunicación HTTPS + JWT RS256", "#F8FAFC", "#94A3B8")
    c.box(1390, 160, 320, 115, "G7 Seguridad (Render + Azure APIM)", "[g7-seguridad-apim.azure-api.net]", "Tokens M2M vía APIM (30 req/min)\nJWKS y Login/MFA en g7-auth-service", PAL_EXT)
    c.box(1390, 300, 320, 105, "G2 Despacho (Render)", "[taller-api-gateway.onrender.com]", "Despachos/cancelaciones y webhook 1.5", PAL_EXT)
    c.box(1390, 430, 320, 105, "G6 Productos (Azure APIM)", "[apim-g6-productos-chile.azure-api.net]", "HTTP H5 integrado en vivo + evidencia-cupon (1.17)", PAL_EXT, dashed=False)
    c.box(1390, 560, 320, 110, "Canales: G1, G3 y G4", "[Vercel / Railway / Render]", "G1 y G4 entran por API Gateway\nG3 llama directo a M1/M2 · G1 recibe H-05", PAL_EXT)
    c.box(1390, 695, 320, 125, "GitHub Actions (CI/CD)", "[Tests + Docker + Smoke + SemVer]", "Compila, valida OpenAPI/ArchUnit,\nverifica /actuator/health y 401 en vivo", PAL_COMP_INT)

    # Conexiones limpias
    c.line([(365, 235), (480, 235)], "HTTPS / JWT", (422, 220))
    c.line([(660, 310), (660, 335), (1080, 335), (1080, 310)], arrow_end=False)
    c.line([(840, 235), (900, 235)], "/v1", (870, 222))
    c.line([(660, 310), (660, 360)], "/v2", (635, 335))
    c.line([(840, 435), (900, 435)], "Extorno", (870, 420))
    c.line([(1080, 310), (1080, 360)], "Cobro", (1110, 335), arrow_start=True)

    # Render -> Supabase / CloudAMQP
    c.line([(600, 540), (600, 650)], "JDBC TLS", (555, 570))
    c.line([(870, 540), (870, 650)], "JDBC + Storage", (870, 570))
    c.line([(1140, 540), (1140, 665)], "AMQP (inactivo)", (1182, 570), dashed=True, kind="async")

    # Grafana -> Render
    c.line([(215, 595), (215, 435), (450, 435)], "Scrape /prometheus\n(Basic Auth)", (215, 495), dashed=True, kind="obs")

    # Render <-> Externos (bus unico)
    c.line([(1290, 315), (1360, 315)], "HTTPS / JWT", (1325, 300), arrow_start=True)

    c.legend(220, 915, [
        (PAL_CONTAINER, "Frontend (Vercel)", False),
        (PAL_SYSTEM, "Core M1/M2 (Render)", False),
        (PAL_DB, "Supabase (BD/Storage)", False),
        (PAL_EXT_SIM, "CloudAMQP (H5, inactivo)", True),
        (PAL_OBS, "Grafana Cloud (H6)", False),
        (PAL_EXT, "Servicios Externos", False),
    ])
    c.text(890, 995, "Nota: G1 y G4 entran por API Gateway; G3 (Chatbot), G2 (Despacho) y G6 (evidencia de cupón) invocan M1/M2 directamente. Eventos M1 → M2 salen por HTTP.", 12, "#64748B")
    c.save("c4-04-despliegue-h6.svg")


# ==============================================================================
# 5. MAPA DE COMUNICACIÓN ENTRE MÓDULOS (ESTILO G7)
# ==============================================================================
def build_c4_integrations() -> None:
    c = SvgCanvas(
        1820, 1040,
        "Módulo D: Ventas y Postventa (G5) — Mapa Real de Comunicación con los 6 Módulos",
        "Entradas (izquierda) y salidas (derecha) según el código y las pruebas reales al 2026-12-11"
    )

    # Columna izquierda: Quienes consumen a G5
    c.lane(30, 95, 560, 845, "ENTRAN A G5 (Módulos que consumen M1 y/o M2)", "#F8FAFC", "#94A3B8")
    left_cards = [
        (135, "G1 — Marketplace", "ventas:pedidos:crear · rol CLIENTE", "POST /pedidos (1.1), GET /pedidos/me?incluirItems (1.4b), GET /pedidos/{id} (1.3 con montos/fecha), POST /csat (2.7)", PAL_EXT, False),
        (295, "G2 — Despacho", "ventas:pedidos:estado · 100% Probado (27/11)", "POST /integraciones/despachos/eventos (1.5): 7 eventos, siempre 200, idempotencia por idEvento, actualiza fecha estimada", PAL_EXT, False),
        (455, "G3 — Chatbot", "crear · webhook · anular · consultar · rol CLIENTE", "1.1, 1.2 (PaymentSimulator), 1.3 (cliente y conciliación tras 409), 1.4b, 1.7 y F3–F6 completos con token CLIENTE", PAL_EXT, False),
        (615, "G4 — Retail POS", "crear · consultar · estado · buscar-documento", "1.1 (comprobanteReferencia y CREDITO_CAMBIO), 1.3 acotado, 1.4c ?buscar=, 1.15 Pickup y 1.16 entrega-pickup", PAL_EXT, False),
        (775, "G6 — Promotions (promotions-svc)", "ventas:pedidos:evidencia-cupon:leer · Integrado", "GET /integraciones/productos/pedidos/{orderId}/evidencia-cupon (1.17, solo promotions-svc, Cache-Control: no-store)", PAL_EXT, False),
    ]
    for y, title, tech, desc, pal, dashed in left_cards:
        c.box(55, y, 510, 130, title, f"[{tech}]", desc, pal, dashed=dashed)

    # Centro: G5 (M1 y M2)
    c.boundary(670, 175, 480, 690, "Módulo D — Ventas y Postventa (G5)", "Validación JWT RS256 (JWKS) + Scopes + Roles", "#EFF6FF", "#3B82F6")
    c.box(710, 240, 400, 240, "M1 — Servicio Ventas", "[g5-servicio-ventas · /api/v1/**]", "Dueño del pedido, máquina de estados, anulaciones F2, Pickup, CREDITO_CAMBIO, órdenes de reemplazo F3 y evidencia de cupón.", PAL_SYSTEM)
    c.box(710, 560, 400, 230, "M2 — Servicio Postventa", "[g5-ventas-postventas-backend · /api/v2/**]", "Devoluciones/cambios F3, evidencias en Supabase Storage, reembolsos idempotentes F4, CSAT F5, Reclamos F6 y Dashboard.", PAL_SYSTEM)
    c.line([(830, 480), (830, 560)], "Eventos HTTP + Reembolsos", (765, 520))
    c.line([(990, 560), (990, 480)], "1.3 + 1.11 Reemplazo", (1040, 520))

    # Columna derecha: Lo que consume G5
    c.lane(1230, 95, 560, 845, "SALEN DE G5 (Servicios que consumen M1, M2 y Frontend)", "#F8FAFC", "#94A3B8")
    right_cards = [
        (135, "G7 — Seguridad (Render + Azure APIM)", "100% Integrado · JWKS + APIM (09/12)", "FE: login/OTP/refresh (Render). M1/M2: JWKS RS256 y tokens M2M vía Azure APIM (Ocp-Apim-Subscription-Key). Sin GET /usuarios.", PAL_EXT, False),
        (295, "G2 — Despacho", "despachos:crear · despachos:cancelar", "POST /api/v1/despachos (al sellar paquete, guarda fechaProgramada) y POST /cancelacion (al aprobar anulación F2).", PAL_EXT, False),
        (455, "G6 — Productos y Ofertas (Azure APIM)", "HTTP H5 · 100% Integrado y Verificado", "M1: reservas/confirmar/liberar, cupones y polling H5. M2: disponibilidad y reintegros (F3 + cambioTienda).", PAL_EXT, False),
        (615, "G1 — Marketplace (Webhook H-05)", "Token propio G1 o G7 + X-Correlation-Id", "POST /api/v1/webhooks/ventas/envios (ShipmentStatusUpdated v1.0.0) en EN_CAMINO, ENTREGADO y REPROGRAMADO.", PAL_EXT, False),
        (775, "Grafana Cloud (Observabilidad)", "Basic Auth · /actuator/prometheus", "Recolección de métricas Prometheus de Gateway, M1, M2 y Simulador Pasarela + trazas X-Correlation-Id.", PAL_OBS, False),
    ]
    for y, title, tech, desc, pal, dashed in right_cards:
        c.box(1255, y, 510, 130, title, f"[{tech}]", desc, pal, dashed=dashed)

    # Conectores ordenados (bus izquierdo y bus derecho, cero cruces)
    c.line([(615, 200), (615, 840)], arrow_end=False)
    for y in [200, 360, 520, 680, 840]:
        c.line([(565, y), (615, y)], arrow_end=False)
    c.line([(615, 360), (710, 360)], "API v1", (655, 345))
    c.line([(615, 675), (710, 675)], "API v2", (655, 660))

    c.line([(1205, 200), (1205, 840)], arrow_end=False)
    c.line([(1110, 360), (1205, 360)], "M1 out", (1160, 345), arrow_end=False)
    c.line([(1110, 675), (1205, 675)], "M2 out", (1160, 660), arrow_end=False)
    for y, k, dsh in [(200, "sync", False), (360, "sync", False), (520, "sync", False), (680, "sync", False), (840, "obs", True)]:
        c.line([(1205, y), (1255, y)], dashed=dsh, kind=k)

    c.text(910, 990, "Nota: Los 6 módulos externos (G1, G2, G3, G4, G6 y G7) se encuentran integrados y verificados en producción sobre HTTPS + JWT RS256.", 12, "#64748B")
    c.save("c4-05-comunicacion-modulos.svg")


if __name__ == "__main__":
    build_c4_context()
    build_c4_containers()
    build_c4_comp_m1()
    build_c4_comp_m2()
    build_c4_deployment()
    build_c4_integrations()
    print(f"Generados 6 diagramas SVG en {OUT}")
