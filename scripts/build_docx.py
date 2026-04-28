#!/usr/bin/env python3
"""
Builds a Word (.docx) version of docs/index.html.

Mermaid diagrams are rendered to PNG via mermaid.ink (no local install needed).
Output: docs/expense-tracker.docx
"""

from __future__ import annotations

import base64
import io
import sys
import urllib.request
import urllib.error
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Inches, Cm

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "expense-tracker.docx"

# ---------- Mermaid → PNG via mermaid.ink ----------

def fetch_mermaid_png(source: str) -> bytes:
    """Encode mermaid source as base64 and fetch PNG from mermaid.ink."""
    encoded = base64.urlsafe_b64encode(source.strip().encode("utf-8")).decode("ascii")
    url = f"https://mermaid.ink/img/{encoded}?type=png"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; ExpenseTrackerDocsBuilder/1.0)",
        "Accept": "image/png",
    })
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        print(f"WARN: mermaid.ink HTTP {e.code} for diagram", file=sys.stderr)
        return b""
    except Exception as e:
        print(f"WARN: mermaid.ink failed: {e}", file=sys.stderr)
        return b""

# ---------- Helpers ----------

def shade_cell(cell, color_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    tc_pr.append(shd)

def shade_paragraph(paragraph, color_hex: str) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    p_pr.append(shd)

def add_horizontal_rule(doc):
    p = doc.add_paragraph()
    p_pr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "CBD5E1")
    pbdr.append(bottom)
    p_pr.append(pbdr)

def add_code_block(doc, code: str, language: str = "") -> None:
    p = doc.add_paragraph(style="CodeBlock")
    run = p.add_run(code)
    run.font.name = "Consolas"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

def add_para(doc, text: str, italic: bool = False) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(11)
    if italic:
        run.italic = True

def add_bullets(doc, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        # Allow inline bold via simple **...** markers
        _add_inline_runs(p, item, base_size=11)

def add_numbers(doc, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Number")
        _add_inline_runs(p, item, base_size=11)

def _add_inline_runs(p, text: str, base_size: int = 11):
    """
    Splits `text` on **bold** and `code` markers, adding runs accordingly.
    This is a tiny inline parser — enough for the doc.
    """
    import re
    pattern = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")
    parts = pattern.split(text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
            r.font.size = Pt(base_size)
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(base_size - 1)
            r.font.color.rgb = RGBColor(0xBE, 0x18, 0x5D)
        else:
            r = p.add_run(part)
            r.font.size = Pt(base_size)

def add_table(doc, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.autofit = True

    # Header
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.size = Pt(10)
        shade_cell(hdr[i], "1E293B")
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Rows
    for row_data in rows:
        row_cells = table.add_row().cells
        for i, val in enumerate(row_data):
            row_cells[i].text = ""
            p = row_cells[i].paragraphs[0]
            _add_inline_runs(p, val, base_size=10)

    if col_widths:
        for i, w in enumerate(col_widths):
            for cell in table.columns[i].cells:
                cell.width = Inches(w)

def add_callout(doc, text: str, kind: str = "tip") -> None:
    """kind: tip | warn | info"""
    palette = {
        "tip":  ("ECFDF5", "065F46"),
        "warn": ("FFFBEB", "78350F"),
        "info": ("EFF6FF", "1E3A8A"),
    }
    bg, fg = palette.get(kind, palette["info"])
    p = doc.add_paragraph()
    shade_paragraph(p, bg)
    # Indent left to fake a left-bar
    p.paragraph_format.left_indent = Cm(0.4)
    _add_inline_runs(p, text, base_size=11)
    for run in p.runs:
        run.font.color.rgb = RGBColor.from_string(fg)

def add_diagram(doc, title: str, mermaid_src: str) -> None:
    print(f"  rendering: {title} ...", flush=True)
    png = fetch_mermaid_png(mermaid_src)
    if png:
        cap = doc.add_paragraph()
        cap_run = cap.add_run(f"Figure: {title}")
        cap_run.italic = True
        cap_run.font.size = Pt(9)
        cap_run.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        try:
            run.add_picture(io.BytesIO(png), width=Inches(6.0))
        except Exception as e:
            print(f"WARN: could not embed PNG for '{title}': {e}", file=sys.stderr)
            add_para(doc, f"[Diagram: {title} — see docs/index.html]", italic=True)
    else:
        add_para(doc, f"[Diagram: {title} — see docs/index.html for the rendered version]", italic=True)
        add_code_block(doc, mermaid_src)

def H1(doc, text: str) -> None:
    p = doc.add_heading(level=1)
    run = p.add_run(text)
    run.font.size = Pt(20)

def H2(doc, text: str) -> None:
    p = doc.add_heading(text, level=2)
    for run in p.runs:
        run.font.size = Pt(15)

def H3(doc, text: str) -> None:
    p = doc.add_heading(text, level=3)
    for run in p.runs:
        run.font.size = Pt(12)

# ---------- Build document ----------

def build():
    print("Building Word document …")
    doc = Document()

    # Page setup
    for section in doc.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)

    # Default font
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # CodeBlock style
    if "CodeBlock" not in [s.name for s in doc.styles]:
        cb = doc.styles.add_style("CodeBlock", WD_STYLE_TYPE.PARAGRAPH)
        cb.base_style = doc.styles["Normal"]
        cb.font.name = "Consolas"
        cb.font.size = Pt(9)
        cb.paragraph_format.left_indent = Cm(0.3)
        cb.paragraph_format.space_before = Pt(4)
        cb.paragraph_format.space_after = Pt(4)

    # ===== TITLE PAGE =====
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t = title.add_run("Expense Tracker")
    t.bold = True
    t.font.size = Pt(32)
    t.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s = subtitle.add_run("Project Documentation")
    s.font.size = Pt(14)
    s.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    tags = doc.add_paragraph()
    tags.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for label, color in [("v0.0.1", "2563EB"), ("Spring Boot 3.5", "059669"),
                         ("React 18 + TS", "7C3AED"), ("JWT", "D97706")]:
        r = tags.add_run(f"  {label}  ")
        r.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        # Background color via XML
        rPr = r._element.get_or_add_rPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), color)
        rPr.append(shd)

    blurb = doc.add_paragraph()
    blurb.alignment = WD_ALIGN_PARAGRAPH.CENTER
    b = blurb.add_run(
        "A full-stack personal finance app with a Spring Boot REST backend and a React + TypeScript SPA. "
        "Per-user categories and expenses, monthly summary chart, JWT auth with BCrypt-hashed passwords."
    )
    b.font.size = Pt(11)
    b.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    add_horizontal_rule(doc)

    # ===== TABLE OF CONTENTS =====
    H2(doc, "Table of Contents")
    toc = [
        "1. Overview",
        "2. Tech Stack & Why",
        "3. High-Level Design",
        "4. Data Model",
        "5. Low-Level Design",
        "6. How Backend and Frontend Connect",
        "7. API Reference",
        "8. Design System",
        "9. How to Run",
        "10. Login & Demo",
        "11. Testing",
        "12. Deployment",
        "13. Troubleshooting",
        "14. Roadmap",
    ]
    add_bullets(doc, toc)
    doc.add_page_break()

    # ===== 1. OVERVIEW =====
    H1(doc, "1. Overview")
    add_para(doc,
        "The app lets a user track day-to-day spending. After signing up they create their own "
        "categories (Food, Transport, Bills, etc.) and log individual expenses against those categories. "
        "The dashboard shows total spend for the selected month plus a doughnut chart broken down by category.")

    H2(doc, "What's in scope")
    add_bullets(doc, [
        "JWT-based register/login with BCrypt password hashing",
        "Per-user categories (color-coded) and expenses (amount, date, description, category)",
        "Date- and category-range filtering on the expenses list",
        "Monthly summary endpoint with per-category aggregation",
        "Auto-seeded **demo** user on first boot for instant exploration",
    ])

    H2(doc, "What's intentionally out of scope (v0)")
    add_bullets(doc, [
        "Refresh tokens, password reset, email verification",
        "CSRF (the API is stateless JWT, the SPA stores the token in localStorage)",
        "Postgres / production-grade DB (H2 file is the dev default; swap-friendly)",
        "Docker / CI / observability stack",
    ])

    doc.add_page_break()

    # ===== 2. TECH STACK =====
    H1(doc, "2. Tech Stack & Why")

    H2(doc, "Backend")
    add_table(doc,
        headers=["Choice", "Why"],
        rows=[
            ["**Java 17**", "LTS, records + pattern matching keep DTOs concise. Boot 3.5 requires JDK 17+."],
            ["**Spring Boot 3.5**", "Batteries-included: web, security, JPA, validation, devtools — all auto-configured. Production-tier ecosystem with minimal ceremony."],
            ["**Spring Data JPA + Hibernate**", "Repository interfaces remove boilerplate; @Query handles the only complex aggregation we need."],
            ["**H2 (file-based)**", "Zero-setup persistent DB for dev. Same SQL dialect as Postgres for most queries — swap to Postgres later by changing spring.datasource.url + driver."],
            ["**Spring Security + JJWT 0.12**", "Stateless JWT model fits an SPA. JJWT is the de facto Java JWT library; 0.12 has the cleaner fluent builder API."],
            ["**BCrypt**", "Password hashing standard with built-in salt + adaptive cost factor."],
            ["**Lombok**", "Removes getter/setter/builder boilerplate from JPA entities. Annotation processor only — no runtime impact."],
            ["**Maven (wrapper)**", "Self-bootstrapping — no global Maven needed. Easier onboarding than Gradle for Java newcomers."],
        ],
        col_widths=[2.0, 4.5],
    )

    H2(doc, "Frontend")
    add_table(doc,
        headers=["Choice", "Why"],
        rows=[
            ["**Vite + React 18 + TypeScript**", "Fast dev server with HMR, first-class TS support, zero-config bundling."],
            ["**React Router 6**", "Standard for client-side routing; Outlet-based protected routes are clean."],
            ["**Plain fetch + small wrapper**", "No need for axios. Single api() helper attaches the JWT and parses errors uniformly."],
            ["**Context API for auth state**", "App is small enough that Redux/Zustand are overkill."],
            ["**Bootstrap 5 (CSS only)**", "Drop-in styling without learning a new component library; matches what a Java dev coming to React expects."],
            ["**Chart.js + react-chartjs-2**", "Mature charting; the doughnut is a 5-line component."],
            ["**concurrently**", "One command (npm run dev) boots BE + FE with prefixed logs and signal-propagating shutdown."],
        ],
        col_widths=[2.2, 4.3],
    )

    H2(doc, "Why not <X>")
    add_bullets(doc, [
        "**Why not Thymeleaf / server-rendered Java?** Originally planned, but the app benefits from SPA-style instant interactions (filter changes, charts) and the user is a JS/TS dev. Decoupled FE also makes the API the source of truth.",
        "**Why not Spring Session / cookie auth?** JWT keeps the BE stateless and is friendlier to multi-instance deploys. The cookie is set as a fallback but the SPA uses Authorization: Bearer.",
        "**Why not Tailwind?** Bootstrap was faster to ship a polished look without component composition decisions; nothing prevents a later Tailwind migration.",
    ])

    doc.add_page_break()

    # ===== 3. HLD =====
    H1(doc, "3. High-Level Design")
    add_para(doc,
        "Two processes during development: the React dev server (Vite) and the Spring Boot REST API. "
        "The browser loads the SPA from Vite and makes cross-origin XHRs directly to the backend; "
        "CORS is enabled for the Vite origin.")

    add_diagram(doc, "System architecture", """
flowchart LR
  Browser[Browser]
  Vite[Vite Dev Server :5173]
  React[React SPA + JWT]
  Boot[Spring Boot 3.5 :8081]
  Sec[Security Filter + JwtAuthFilter]
  Ctrl[REST Controllers]
  Svc[Services]
  Repo[Spring Data JPA]
  DB[(H2 file DB)]

  Browser --> Vite
  Vite --> React
  React -. fetch CORS .-> Boot
  Boot --> Sec
  Sec --> Ctrl
  Ctrl --> Svc
  Svc --> Repo
  Repo --> DB
""")

    H2(doc, "Process boundaries")
    add_bullets(doc, [
        "**Vite (Node)** — serves the React bundle on :5173. In dev only; in prod the bundle is built to frontend/dist/ and can be served by any static host.",
        "**Spring Boot (JVM)** — REST API on :8081. Embedded Tomcat, no external app server.",
        "**H2 (in-process)** — runs inside the JVM. The DB file lives at ./data/expense-tracker.mv.db.",
    ])

    H2(doc, "Why this split")
    add_bullets(doc, [
        "**Independent build & deploy.** The FE bundle can ship to a CDN; the BE jar runs anywhere with Java.",
        "**Clear contract.** Everything between the SPA and the JVM is the JSON API — easy to mock, test, version.",
        "**Same-origin not required.** CORS handles cross-origin in dev; behind a reverse proxy in prod they can be served from the same origin if desired.",
    ])

    doc.add_page_break()

    # ===== 4. DATA MODEL =====
    H1(doc, "4. Data Model")
    add_para(doc, "Three entities; per-user scoping via a user_id column on both Category and Expense.")

    add_diagram(doc, "Entity relationship diagram", """
erDiagram
  USER ||--o{ CATEGORY : owns
  USER ||--o{ EXPENSE : owns
  CATEGORY ||--o{ EXPENSE : tags

  USER {
    Long id PK
    String username UK
    String email UK
    String passwordHash
    Instant createdAt
  }
  CATEGORY {
    Long id PK
    String name
    String color
    Long userId FK
  }
  EXPENSE {
    Long id PK
    BigDecimal amount
    String description
    LocalDate date
    Long categoryId FK
    Long userId FK
  }
""")

    H2(doc, "Design notes")
    add_bullets(doc, [
        "**No FK cascading from User.** JPA @OneToMany would have introduced bidirectional baggage; we keep the relationship by ID and enforce ownership in the service layer (findByIdAndUserId).",
        "**Composite index idx_expense_user_date** covers the most common query: list this user's expenses in a date range, newest first.",
        "**BigDecimal for money** — never double. Precision 12, scale 2 is enough for personal finance.",
        "**Nullable category_id:** expenses can be uncategorized. The summary buckets them under \"Uncategorized\".",
        "**Unique (user_id, name)** on category prevents duplicate names per user but doesn't block global names from colliding across users.",
    ])

    doc.add_page_break()

    # ===== 5. LLD =====
    H1(doc, "5. Low-Level Design")

    H2(doc, "Backend package layout")
    add_para(doc, "One package per bounded subdomain; each owns its entity, repository, service, controller, and DTOs.")
    add_code_block(doc, """com.dakshak.expensetracker
├── ExpenseTrackerApplication.java
├── auth/
│   ├── AuthController.java          POST register / login / logout
│   ├── AuthService.java             register + login orchestration
│   ├── AppUserDetailsService.java   loads UserPrincipal for Spring Security
│   ├── JwtService.java              issue / parse JWTs
│   ├── JwtAuthFilter.java           per-request filter that populates SecurityContext
│   ├── UserPrincipal.java           authenticated principal record
│   ├── CurrentUser.java             requireId() helper
│   └── dto/AuthRequests.java        Register/Login/AuthResponse records
├── user/
│   ├── User.java                    JPA entity
│   └── UserRepository.java
├── category/
│   ├── Category.java
│   ├── CategoryRepository.java
│   ├── CategoryService.java
│   ├── CategoryController.java
│   └── dto/{CategoryDto, CategoryRequest}.java
├── expense/
│   ├── Expense.java
│   ├── ExpenseRepository.java
│   ├── ExpenseService.java
│   ├── ExpenseController.java
│   └── dto/{ExpenseDto, ExpenseRequest, MonthlySummary}.java
├── common/
│   ├── ApiError.java                error response shape
│   ├── NotFoundException.java
│   ├── BadRequestException.java
│   └── GlobalExceptionHandler.java  @RestControllerAdvice
└── config/
    ├── SecurityConfig.java          filter chain, CORS, AuthenticationManager
    └── DataSeeder.java              demo user on first run""")

    H2(doc, "Frontend module layout")
    add_code_block(doc, """frontend/src
├── main.tsx                  BrowserRouter + AuthProvider
├── App.tsx                   route table
├── api/client.ts             api() wrapper · ApiError · type defs
├── auth/
│   ├── AuthContext.tsx       login / register / logout · persists token
│   └── ProtectedRoute.tsx    redirects unauthenticated users to /login
├── components/Nav.tsx        top nav (only shown when logged in)
└── pages/
    ├── Login.tsx
    ├── Register.tsx
    ├── Dashboard.tsx         month picker · doughnut chart
    ├── Expenses.tsx          CRUD + filters
    └── Categories.tsx        CRUD with color picker""")

    H2(doc, "Key components")

    H3(doc, "JwtAuthFilter (BE)")
    add_para(doc,
        "Once-per-request filter that runs before Spring Security's authentication processing. "
        "It extracts the token from Authorization: Bearer … (or the AUTH_TOKEN cookie), parses + verifies it, "
        "builds a UserPrincipal, and pushes it into the SecurityContext. If the token is missing or invalid, "
        "the request continues as anonymous and Spring Security's normal rules reject protected routes with 401.")

    H3(doc, "GlobalExceptionHandler (BE)")
    add_para(doc,
        "Maps NotFoundException → 404, BadRequestException → 400, BadCredentialsException → 401, "
        "and Bean Validation failures → 400 with structured fieldErrors. All responses share the ApiError "
        "envelope: { timestamp, status, error, message, fieldErrors }.")

    H3(doc, "AuthProvider (FE)")
    add_para(doc,
        "React Context that persists the JWT and the (userId, username) pair in localStorage. "
        "Exposes login, register, logout. The api() helper attaches the token to every request automatically "
        "and clears it on a 401, so a stale token kicks the user back to /login on the next protected call.")

    H3(doc, "ProtectedRoute (FE)")
    add_para(doc,
        "A wrapper route element that renders <Outlet/> if the user is logged in, otherwise <Navigate to=\"/login\"/>. "
        "Loads as null for one tick to avoid flashing the login page during initial hydration.")

    H2(doc, "Component tree (frontend)")
    add_diagram(doc, "Frontend component tree", """
graph TD
  Main["main.tsx"]
  BR["BrowserRouter"]
  AP["AuthProvider"]
  App["App"]
  Nav["Nav (when logged in)"]
  Routes["Routes"]
  L["/login → Login"]
  R["/register → Register"]
  PR["ProtectedRoute"]
  D["/dashboard → Dashboard"]
  E["/expenses → Expenses"]
  C["/categories → Categories"]

  Main --> BR --> AP --> App
  App --> Nav
  App --> Routes
  Routes --> L
  Routes --> R
  Routes --> PR
  PR --> D
  PR --> E
  PR --> C
""")

    doc.add_page_break()

    # ===== 6. HOW THEY CONNECT =====
    H1(doc, "6. How Backend and Frontend Connect")

    H2(doc, "Connection model")
    add_bullets(doc, [
        "**Transport:** JSON over HTTP. The FE calls the BE directly via CORS; no Vite proxy.",
        "**Auth credential:** JSON Web Token (HS512), signed with a 32+ byte secret. TTL 24h.",
        "**Token transport:** Authorization: Bearer <jwt> header (preferred) or the AUTH_TOKEN HttpOnly cookie (set by the BE on register/login as a fallback).",
        "**Token storage on the SPA:** localStorage. (Trade-off: simpler than HttpOnly cookies for cross-origin dev; XSS-vulnerable, so production use should pair with strict CSP.)",
        "**CORS:** Spring's CorsConfigurationSource allows http://localhost:5173 by default; override with CORS_ALLOWED_ORIGINS.",
    ])

    H2(doc, "Login sequence")
    add_diagram(doc, "Login sequence", """
sequenceDiagram
  autonumber
  participant U as User
  participant FE as React
  participant BE as Spring Boot
  participant DB as H2

  U->>FE: enter username + password
  FE->>BE: POST /api/auth/login
  BE->>DB: findByUsername
  DB-->>BE: User row
  BE->>BE: BCrypt.matches
  alt invalid
    BE-->>FE: 401 ApiError
    FE-->>U: show error
  else valid
    BE->>BE: JwtService.issue
    BE-->>FE: 200 token
    FE->>FE: localStorage.setItem
    FE-->>U: redirect /dashboard
  end
""")

    H2(doc, "Authenticated request sequence")
    add_diagram(doc, "Authenticated request sequence", """
sequenceDiagram
  autonumber
  participant FE as React
  participant Filter as JwtAuthFilter
  participant Sec as Spring Security
  participant Ctrl as ExpenseController
  participant Svc as ExpenseService
  participant Repo as ExpenseRepository
  participant DB as H2

  FE->>Filter: GET /api/expenses + Bearer
  Filter->>Filter: parse + verify JWT
  alt token valid
    Filter->>Sec: setAuthentication
    Sec->>Ctrl: dispatch
    Ctrl->>Ctrl: CurrentUser.requireId
    Ctrl->>Svc: search
    Svc->>Repo: search
    Repo->>DB: SELECT
    DB-->>Repo: rows
    Repo-->>Svc: List
    Svc-->>Ctrl: List<Dto>
    Ctrl-->>FE: 200
  else token invalid
    Filter-->>FE: 401
    FE->>FE: clear token + /login
  end
""")

    H2(doc, "Error envelope")
    add_para(doc, "Every non-2xx response shares one shape, so the FE has one path for showing user-friendly errors:")
    add_code_block(doc, """{
  "timestamp": "2026-04-28T09:09:35Z",
  "status": 400,
  "error": "Validation Failed",
  "message": "Request body has invalid fields",
  "fieldErrors": {
    "email": "must be a well-formed email address"
  }
}""")

    doc.add_page_break()

    # ===== 7. API REFERENCE =====
    H1(doc, "7. API Reference")
    add_para(doc, "Base URL in dev: http://localhost:8081. All /api/** routes except /api/auth/** require a Bearer token.")

    H2(doc, "Auth")
    add_table(doc,
        headers=["Method", "Path", "Body", "Returns"],
        rows=[
            ["POST", "`/api/auth/register`", "`{username, email, password}`", "`{token, userId, username}`"],
            ["POST", "`/api/auth/login`", "`{username, password}`", "`{token, userId, username}`"],
            ["POST", "`/api/auth/logout`", "—", "204 (clears cookie)"],
        ],
        col_widths=[0.7, 1.8, 2.0, 2.0],
    )

    H2(doc, "Categories")
    add_table(doc,
        headers=["Method", "Path", "Body", "Returns"],
        rows=[
            ["GET", "`/api/categories`", "—", "`[{id, name, color}]`"],
            ["POST", "`/api/categories`", "`{name, color}`", "created"],
            ["PUT", "`/api/categories/{id}`", "`{name, color}`", "updated"],
            ["DELETE", "`/api/categories/{id}`", "—", "204"],
        ],
        col_widths=[0.7, 1.8, 2.0, 2.0],
    )

    H2(doc, "Expenses")
    add_table(doc,
        headers=["Method", "Path", "Query / Body", "Returns"],
        rows=[
            ["GET", "`/api/expenses`", "?from&to&categoryId", "`[{id, amount, description, date, categoryId, categoryName}]`"],
            ["POST", "`/api/expenses`", "`{amount, description, date, categoryId}`", "created"],
            ["PUT", "`/api/expenses/{id}`", "`{amount, description, date, categoryId}`", "updated"],
            ["DELETE", "`/api/expenses/{id}`", "—", "204"],
            ["GET", "`/api/expenses/summary`", "?month=YYYY-MM", "`{month, total, byCategory}`"],
        ],
        col_widths=[0.7, 1.8, 2.2, 1.8],
    )

    H2(doc, "Sample request")
    add_code_block(doc, """curl -X POST http://localhost:8081/api/auth/login \\
  -H 'Content-Type: application/json' \\
  -d '{"username":"demo","password":"demo1234"}'""")

    doc.add_page_break()

    # ===== 8. DESIGN SYSTEM =====
    H1(doc, "8. Design System")

    H2(doc, "Color palette")
    add_para(doc, "Bootstrap 5 default theme + the seeded category colors:")
    add_table(doc,
        headers=["Token", "Hex", "Usage"],
        rows=[
            ["Primary", "#0d6efd", "Buttons, links, active nav"],
            ["Dark / Nav", "#212529", "Top navigation background"],
            ["Danger", "#dc3545", "Delete buttons, error alerts"],
            ["Success", "#198754", "Success alerts"],
            ["Food", "#ef4444", "Seeded category color"],
            ["Transport", "#3b82f6", "Seeded category color"],
            ["Entertainment", "#a855f7", "Seeded category color"],
            ["Bills", "#f59e0b", "Seeded category color"],
        ],
        col_widths=[1.5, 1.5, 3.5],
    )

    H2(doc, "Typography & layout")
    add_bullets(doc, [
        "**Font:** Bootstrap's system stack (system-ui, -apple-system, \"Segoe UI\", Roboto, …).",
        "**Container:** Bootstrap .container with .py-4 on the main content area.",
        "**Cards:** .card.shadow-sm for grouping form + table panels.",
        "**Tables:** .table.align-middle with right-aligned amounts and per-row action buttons.",
        "**Forms:** stacked Bootstrap forms with HTML5 validation as the first line of defense; server-side Bean Validation as the source of truth.",
    ])

    H2(doc, "Component conventions")
    add_bullets(doc, [
        "**One file per page** under frontend/src/pages/. Pages own their own state.",
        "**api() first.** All network calls go through the wrapper — no scattered fetch calls. Errors are ApiError instances with a structured fieldErrors map.",
        "**Forms reset via reset()** after save and reset editingId back to null so the form goes back to \"new\" mode.",
        "**Confirm-before-destroy** on delete with window.confirm. Adequate for a dev/personal tool.",
    ])

    doc.add_page_break()

    # ===== 9. HOW TO RUN =====
    H1(doc, "9. How to Run")

    H2(doc, "Prerequisites")
    add_bullets(doc, [
        "JDK 17+ (`brew install openjdk@17` on macOS)",
        "Node 18+ and npm",
    ])

    H2(doc, "One-time setup")
    add_code_block(doc, "npm install   # installs root deps + frontend deps (via postinstall)")

    H2(doc, "Start both BE and FE")
    add_code_block(doc, "npm run dev")
    add_para(doc,
        "This boots the Spring Boot API on :8081 and the Vite dev server on :5173, with prefixed [BE] / [FE] logs. "
        "Open http://localhost:5173.")

    H2(doc, "Stop them")
    add_bullets(doc, [
        "**Ctrl+C** in the running terminal — concurrently --kill-others + exec in each script ensures the JVM and Vite are direct children of npm, so the signal propagates.",
        "**npm run stop** — fallback. SIGTERMs anything bound to :8081/:5173, force-kills after 2s if needed, sweeps for stray ExpenseTrackerApplication / vite processes.",
    ])

    H2(doc, "Other scripts")
    add_table(doc,
        headers=["Command", "What it does"],
        rows=[
            ["`npm run dev:backend`", "BE only (./mvnw spring-boot:run)"],
            ["`npm run dev:frontend`", "Vite only"],
            ["`npm run build`", "frontend → frontend/dist/, backend → target/*.jar"],
            ["`npm test`", "Maven test suite"],
            ["`npm run stop`", "Stop everything bound to dev ports"],
            ["`npm run docs`", "Serve docs/index.html locally"],
        ],
        col_widths=[2.0, 4.5],
    )

    H2(doc, "Configuration")
    add_table(doc,
        headers=["Property", "Env var", "Default"],
        rows=[
            ["server.port", "SERVER_PORT", "8081"],
            ["app.jwt.secret", "JWT_SECRET", "dev placeholder (≥32 bytes)"],
            ["app.jwt.expiration-ms", "—", "86,400,000 (24h)"],
            ["app.cors.allowed-origins", "CORS_ALLOWED_ORIGINS", "http://localhost:5173"],
            ["spring.datasource.url", "—", "H2 file at ./data/expense-tracker"],
            ["FE base URL", "VITE_API_BASE_URL", "http://localhost:8081"],
        ],
        col_widths=[2.2, 2.2, 2.2],
    )

    doc.add_page_break()

    # ===== 10. LOGIN =====
    H1(doc, "10. Login & Demo")

    H2(doc, "Demo account (auto-seeded)")
    add_para(doc, "On first boot (when the DB is empty) DataSeeder creates a demo user with sample data so the dashboard isn't empty:")
    add_callout(doc, "Username: demo · Password: demo1234 — comes with 4 categories (Food, Transport, Entertainment, Bills) and 7 expenses in the current month.", kind="tip")

    H2(doc, "Register a new account")
    add_numbers(doc, [
        "Open http://localhost:5173",
        "Click **Create one** on the login page",
        "Username 3–60 chars, valid email, password 8–100 chars",
        "You're auto-logged in on success and redirected to /dashboard",
    ])

    H2(doc, "Reset the database")
    add_para(doc, "Stop the server, then:")
    add_code_block(doc, "rm -rf data/")
    add_para(doc, "Next start will re-seed the demo account.")

    H2(doc, "H2 console (dev only)")
    add_para(doc, "Inspect the DB at http://localhost:8081/h2-console:")
    add_bullets(doc, [
        "**JDBC URL:** jdbc:h2:file:./data/expense-tracker",
        "**User:** sa  ·  **Password:** (empty)",
    ])

    doc.add_page_break()

    # ===== 11. TESTING =====
    H1(doc, "11. Testing")
    add_para(doc, "Run the JVM test suite:")
    add_code_block(doc, "npm test\n# or: ./mvnw test")
    add_para(doc, "What's covered:")
    add_bullets(doc, [
        "**AuthServiceTest** — register issues a token, duplicate username is rejected, login succeeds with correct password and fails with wrong password.",
        "**ExpenseServiceTest** — create + list, ownership scoping (other users' expenses are invisible), delete authorization, monthly summary aggregation.",
        "**ExpenseTrackerApplicationTests** — full Spring context load smoke test.",
    ])

    H2(doc, "Test isolation")
    add_para(doc,
        "Each test class uses a separate in-memory H2 schema (jdbc:h2:mem:authtest / :expensetest) so they "
        "don't share state with the dev DB or each other. @Transactional rolls back per-test changes.")

    doc.add_page_break()

    # ===== 12. DEPLOYMENT =====
    H1(doc, "12. Deployment")
    add_para(doc, "Two reasonable shapes:")

    H2(doc, "1. Single jar, FE bundled into BE")
    add_para(doc, "Build the React app, copy dist/ into the Spring Boot static resources, package one fat jar:")
    add_code_block(doc, """cd frontend && npm run build
cp -r dist/* ../src/main/resources/static/
cd .. && ./mvnw -DskipTests package
java -jar target/expense-tracker-0.0.1-SNAPSHOT.jar""")
    add_para(doc, "Spring Boot serves index.html at /. Tip: add a SPA fallback controller so deep links like /dashboard still resolve to index.html when refreshed.", italic=True)

    H2(doc, "2. Decoupled (CDN + jar)")
    add_bullets(doc, [
        "Build the FE: `cd frontend && npm run build` → upload dist/ to S3 / Netlify / Vercel.",
        "Build the BE: `./mvnw -DskipTests package` → run on Fly.io / Render / your own box.",
        "Set CORS_ALLOWED_ORIGINS on the BE to your FE origin.",
        "Set VITE_API_BASE_URL at FE build time to the BE URL.",
    ])

    H2(doc, "Production checklist")
    add_callout(doc,
        "• Set JWT_SECRET to a real 32+ byte random secret (openssl rand -base64 48).\n"
        "• Swap H2 → Postgres: change spring.datasource.url and driver, add the Postgres JDBC dep, "
        "set spring.jpa.hibernate.ddl-auto=validate, run migrations (Flyway/Liquibase).\n"
        "• Disable the H2 console (spring.h2.console.enabled=false).\n"
        "• Lock CORS_ALLOWED_ORIGINS to your real origin.\n"
        "• Move the JWT to an HttpOnly cookie if you want to defend against XSS-stolen tokens.\n"
        "• Front the BE with HTTPS (reverse proxy: Nginx, Caddy, Cloudflare).",
        kind="warn")

    H2(doc, "Deployment topology (decoupled)")
    add_diagram(doc, "Decoupled deployment topology", """
graph LR
  User["User"]
  CDN["CDN / Static Host"]
  LB["HTTPS Reverse Proxy"]
  API["Spring Boot jar"]
  PG[("Postgres")]

  User -->|"app.example.com"| CDN
  User -.->|"api.example.com"| LB
  LB --> API
  API --> PG
""")

    doc.add_page_break()

    # ===== 13. TROUBLESHOOTING =====
    H1(doc, "13. Troubleshooting")

    H2(doc, "Port 8080/8081 was already in use")
    add_para(doc,
        "Another process owns the port (often a stale JVM from a previous run that didn't terminate cleanly). "
        "Run npm run stop to clear it, or lsof -ti :8081 -sTCP:LISTEN | xargs kill. "
        "Set SERVER_PORT=9000 npm run dev to use a different port — and update VITE_API_BASE_URL to match.")

    H2(doc, "java -version shows the macOS stub")
    add_para(doc,
        "/usr/bin/java is a stub on macOS that prompts to install Java even when brew has it. "
        "The npm scripts default JAVA_HOME to /opt/homebrew/opt/openjdk@17. "
        "To run java/./mvnw outside npm, add to your shell init:")
    add_code_block(doc, """export JAVA_HOME=/opt/homebrew/opt/openjdk@17
export PATH="$JAVA_HOME/bin:$PATH" """)

    H2(doc, "app.jwt.secret must be at least 32 bytes")
    add_para(doc, "HS512 requires a 32+ byte key. Generate one and set JWT_SECRET:")
    add_code_block(doc, "openssl rand -base64 48")

    H2(doc, "Login returns 500 from the dev frontend")
    add_para(doc,
        "Vite's proxy on macOS + Node 25 has an ECONNREFUSED bug. The FE is configured to call the BE "
        "directly via CORS instead of going through the proxy — verify frontend/vite.config.ts has no proxy block, "
        "and frontend/src/api/client.ts uses API_BASE_URL.")

    H2(doc, "Lost the demo account")
    add_para(doc, "Stop the server, rm -rf data/, restart. The seeder only runs when the DB has zero users.")

    doc.add_page_break()

    # ===== 14. ROADMAP =====
    H1(doc, "14. Roadmap")
    add_bullets(doc, [
        "Refresh tokens with rotation; move JWT to HttpOnly cookie.",
        "Budget per category (monthly cap) + visual progress bar on the dashboard.",
        "CSV import / export of expenses.",
        "Recurring expenses (rent, subscriptions).",
        "Postgres migration with Flyway; multi-tenant isolation tests.",
        "Dockerfile + GitHub Actions CI (build, test, image push).",
        "Pagination + cursor on GET /api/expenses.",
    ])

    add_horizontal_rule(doc)
    footer = doc.add_paragraph()
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    f = footer.add_run("Built with Spring Boot 3.5 · React 18 · TypeScript · H2 · JWT")
    f.italic = True
    f.font.size = Pt(9)
    f.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    size_kb = OUT.stat().st_size // 1024
    print(f"\n  ✓ Saved {OUT.relative_to(ROOT)} ({size_kb} KB)")


if __name__ == "__main__":
    build()
