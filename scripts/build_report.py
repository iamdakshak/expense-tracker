#!/usr/bin/env python3
"""
Generate a Java-focused project report (.docx) for the Expense Tracker.
Diagrams are rendered server-side by mermaid.ink and embedded as PNGs.
"""
from __future__ import annotations

import base64
import sys
import tempfile
import urllib.request
import zlib
from pathlib import Path
from typing import Optional

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "docs" / "Expense_Tracker_Java_Project_Report.docx"


# ─────────────────────────────────────────────────────────────────────────────
# Mermaid → PNG via mermaid.ink (with pako fallback for long sources)
# ─────────────────────────────────────────────────────────────────────────────

def _encode_pako(source: str) -> str:
    compressed = zlib.compress(source.encode("utf-8"), 9)
    return "pako:" + base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")


def fetch_mermaid_png(source: str, out_path: Path) -> bool:
    encoders = [
        lambda s: base64.urlsafe_b64encode(s.encode()).decode("ascii").rstrip("="),
        _encode_pako,
    ]
    for enc in encoders:
        try:
            url = f"https://mermaid.ink/img/{enc(source.strip())}?type=png&bgColor=FFFFFF"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = r.read()
            if data and len(data) > 200:
                out_path.write_bytes(data)
                return True
        except Exception as exc:
            print(f"  mermaid.ink encoder failed: {exc}", file=sys.stderr)
    return False


# ─────────────────────────────────────────────────────────────────────────────
# Word helpers
# ─────────────────────────────────────────────────────────────────────────────

def set_paragraph_shading(paragraph, hex_fill: str) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    pPr.append(shd)


def add_code(doc: Document, code: str, caption: Optional[str] = None) -> None:
    if caption:
        p = doc.add_paragraph()
        run = p.add_run(caption)
        run.bold = True
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
        p.paragraph_format.space_after = Pt(2)

    for line in code.strip("\n").splitlines() or [""]:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Inches(0.1)
        run = p.add_run(line if line else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(9)
        rPr = run._element.get_or_add_rPr()
        rFonts = OxmlElement("w:rFonts")
        rFonts.set(qn("w:ascii"), "Consolas")
        rFonts.set(qn("w:hAnsi"), "Consolas")
        rPr.append(rFonts)
        set_paragraph_shading(p, "F1F5F9")

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(6)


def add_diagram(doc: Document, title: str, mermaid_src: str, tmpdir: Path) -> None:
    safe = "".join(c if c.isalnum() else "_" for c in title)
    out = tmpdir / f"{safe}.png"
    print(f"  rendering: {title}")
    if fetch_mermaid_png(mermaid_src, out):
        doc.add_picture(str(out), width=Inches(6.3))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cap.add_run(f"Figure: {title}")
        run.italic = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)
        cap.paragraph_format.space_after = Pt(12)
    else:
        warn = doc.add_paragraph()
        warn_run = warn.add_run(f"[diagram '{title}' could not be rendered — Mermaid source below]")
        warn_run.italic = True
        warn_run.font.color.rgb = RGBColor(0xB4, 0x53, 0x09)
        add_code(doc, mermaid_src, "Mermaid source")


def add_inline_code(paragraph, text: str) -> None:
    run = paragraph.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(0x9D, 0x17, 0x4D)


def add_para(doc: Document, text: str) -> None:
    """Add a paragraph supporting `inline code` markdown-ish backticks."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    parts = text.split("`")
    for i, part in enumerate(parts):
        if i % 2 == 0:
            p.add_run(part)
        else:
            add_inline_code(p, part)


def add_bullet(doc: Document, text: str, level: int = 0) -> None:
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(2)
    parts = text.split("`")
    for i, part in enumerate(parts):
        if i % 2 == 0:
            p.add_run(part)
        else:
            add_inline_code(p, part)


def page_break(doc: Document) -> None:
    doc.add_page_break()


# ─────────────────────────────────────────────────────────────────────────────
# Content
# ─────────────────────────────────────────────────────────────────────────────

DIAGRAMS = {
    "system_architecture": """
graph LR
  classDef ext fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a
  classDef fe fill:#dcfce7,stroke:#166534,color:#14532d
  classDef be fill:#fef3c7,stroke:#92400e,color:#78350f
  classDef db fill:#fce7f3,stroke:#9f1239,color:#9d174d

  Browser["Browser"]:::ext
  React["React SPA<br/>(Vite :5173)"]:::fe
  Boot["Spring Boot 3.5<br/>JVM :8081"]:::be
  Sec["Spring Security<br/>+ JwtAuthFilter"]:::be
  Ctrl["REST Controllers"]:::be
  Svc["Service Layer"]:::be
  Repo["JPA Repositories"]:::be
  H2[("H2 file DB")]:::db

  Browser --> React
  React -.->|"fetch + Bearer JWT"| Boot
  Boot --> Sec --> Ctrl --> Svc --> Repo --> H2
""",

    "layered_architecture": """
graph TB
  classDef l1 fill:#dbeafe,stroke:#1d4ed8
  classDef l2 fill:#dcfce7,stroke:#166534
  classDef l3 fill:#fef3c7,stroke:#92400e
  classDef l4 fill:#fce7f3,stroke:#9f1239

  subgraph "Presentation Layer"
    AC["AuthController"]:::l1
    CC["CategoryController"]:::l1
    EC["ExpenseController"]:::l1
  end

  subgraph "Service Layer (Business Logic)"
    AS["AuthService"]:::l2
    CS["CategoryService"]:::l2
    ES["ExpenseService"]:::l2
    JS["JwtService"]:::l2
  end

  subgraph "Repository Layer (Data Access)"
    UR["UserRepository"]:::l3
    CR["CategoryRepository"]:::l3
    ER["ExpenseRepository"]:::l3
  end

  subgraph "Persistence"
    DB[("H2 Database")]:::l4
  end

  AC --> AS
  CC --> CS
  EC --> ES
  AS --> UR
  AS --> JS
  CS --> CR
  ES --> ER
  ES --> CR
  UR --> DB
  CR --> DB
  ER --> DB
""",

    "er_diagram": """
erDiagram
  USER ||--o{ CATEGORY : owns
  USER ||--o{ EXPENSE : owns
  CATEGORY ||--o{ EXPENSE : "tags (optional)"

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
""",

    "filter_chain": """
graph LR
  classDef f fill:#fef3c7,stroke:#92400e
  classDef sec fill:#fce7f3,stroke:#9f1239
  classDef app fill:#dcfce7,stroke:#166534

  Req["HTTP Request"] --> CORS["CorsFilter"]:::f
  CORS --> JWT["JwtAuthFilter<br/>(custom)"]:::f
  JWT --> AUTH["UsernamePassword<br/>AuthenticationFilter"]:::f
  AUTH --> EXC["ExceptionTranslationFilter"]:::f
  EXC --> AUTHZ["AuthorizationFilter"]:::sec
  AUTHZ --> Disp["DispatcherServlet"]:::app
  Disp --> CtrlMethod["@RestController method"]:::app
""",

    "login_sequence": """
sequenceDiagram
  autonumber
  participant U as User
  participant FE as React (5173)
  participant Ctrl as AuthController
  participant Svc as AuthService
  participant AuthMgr as AuthenticationManager
  participant UDS as AppUserDetailsService
  participant Repo as UserRepository
  participant Jwt as JwtService
  participant DB as H2

  U->>FE: enters username + password
  FE->>Ctrl: POST /api/auth/login
  Ctrl->>Svc: login(LoginRequest)
  Svc->>AuthMgr: authenticate(UsernamePasswordToken)
  AuthMgr->>UDS: loadUserByUsername(username)
  UDS->>Repo: findByUsername(username)
  Repo->>DB: SELECT * FROM users WHERE username=?
  DB-->>Repo: User row
  Repo-->>UDS: User
  UDS-->>AuthMgr: UserPrincipal
  AuthMgr->>AuthMgr: BCrypt.matches(rawPwd, hash)
  AuthMgr-->>Svc: Authentication
  Svc->>Jwt: issue(userId, username)
  Jwt-->>Svc: signed JWT
  Svc-->>Ctrl: AuthResponse
  Ctrl-->>FE: 200 {token, userId, username}
  FE->>FE: localStorage.setItem(token)
""",

    "request_sequence": """
sequenceDiagram
  autonumber
  participant FE as React
  participant Filter as JwtAuthFilter
  participant Sec as SecurityContext
  participant Ctrl as ExpenseController
  participant Svc as ExpenseService
  participant Repo as ExpenseRepository
  participant DB as H2

  FE->>Filter: GET /api/expenses<br/>Authorization: Bearer <jwt>
  Filter->>Filter: parse + verify JWT
  Filter->>Sec: setAuthentication(UserPrincipal)
  Sec->>Ctrl: dispatch
  Ctrl->>Ctrl: CurrentUser.requireId()
  Ctrl->>Svc: search(userId, from, to, categoryId)
  Svc->>Repo: search(...)
  Repo->>DB: SELECT ... WHERE user_id = ?
  DB-->>Repo: rows
  Repo-->>Svc: List<Expense>
  Svc->>Svc: convert to ExpenseDto
  Svc-->>Ctrl: List<ExpenseDto>
  Ctrl-->>FE: 200 [...]
""",

    "summary_sequence": """
sequenceDiagram
  autonumber
  participant FE as React Dashboard
  participant Ctrl as ExpenseController
  participant Svc as ExpenseService
  participant Repo as ExpenseRepository
  participant CatRepo as CategoryRepository
  participant DB as H2

  FE->>Ctrl: GET /api/expenses/summary?month=2026-04
  Ctrl->>Svc: monthlySummary(userId, "2026-04")
  Svc->>Svc: parse month → YearMonth, [from..to]
  Svc->>Repo: sumByCategoryBetween(userId, from, to)
  Repo->>DB: SELECT category_id, SUM(amount)<br/>GROUP BY category_id
  DB-->>Repo: aggregated rows
  Repo-->>Svc: List<CategoryTotal>
  Svc->>CatRepo: findAllByUserIdOrderByNameAsc
  CatRepo-->>Svc: List<Category>
  Svc->>Svc: build CategoryBreakdown[]
  Svc->>Svc: sort desc by total
  Svc-->>Ctrl: MonthlySummary
  Ctrl-->>FE: 200 {month, total, byCategory:[...]}
""",
}


def add_title_page(doc: Document) -> None:
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("\n\n\n\nExpense Tracker")
    run.bold = True
    run.font.size = Pt(36)
    run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub.add_run("A Java + Spring Boot REST Application")
    run.font.size = Pt(18)
    run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    sub2 = doc.add_paragraph()
    sub2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub2.add_run("\nProject Report")
    run.italic = True
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    for _ in range(8):
        doc.add_paragraph()

    meta_lines = [
        ("Technology", "Java 17 · Spring Boot 3.5 · Spring Security · Spring Data JPA"),
        ("Database", "H2 (file-based, embedded)"),
        ("Frontend (integration)", "React 18 + TypeScript (REST consumer)"),
        ("Build Tool", "Apache Maven (with Maven Wrapper)"),
        ("Auth", "JSON Web Tokens (HS512) + BCrypt"),
    ]
    for k, v in meta_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p.add_run(k + ":  ")
        r1.bold = True
        r1.font.size = Pt(11)
        r2 = p.add_run(v)
        r2.font.size = Pt(11)

    page_break(doc)


def add_toc(doc: Document) -> None:
    doc.add_heading("Table of Contents", level=1)
    toc = [
        "1. Introduction",
        "2. Technology Stack",
        "3. High-Level Design (HLD)",
        "4. Project Structure",
        "5. Domain Model & Persistence Layer",
        "6. Authentication & Security Module",
        "7. Category Management Module",
        "8. Expense Management Module",
        "9. Dashboard & Monthly Summary",
        "10. Cross-Cutting Concerns",
        "11. Configuration & Bootstrapping",
        "12. Integration with the React Frontend",
        "13. Testing Strategy",
        "14. Build & Deployment",
        "15. Conclusion",
    ]
    for item in toc:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(item)
        run.font.size = Pt(11)
    page_break(doc)


def section_intro(doc: Document) -> None:
    doc.add_heading("1. Introduction", level=1)

    doc.add_heading("1.1 Project Overview", level=2)
    add_para(doc,
        "Expense Tracker is a full-stack personal finance application whose backend is implemented "
        "entirely in Java using the Spring Boot framework. The backend exposes a stateless REST API "
        "that handles authentication, per-user category management, expense recording, and monthly "
        "spend aggregation. A React + TypeScript single-page application consumes this API; however, "
        "the focus of this report is the Java code that powers the system."
    )
    add_para(doc,
        "The application demonstrates idiomatic Java enterprise patterns — layered architecture, "
        "dependency injection, declarative transactions, JPA-based persistence, filter-based security, "
        "and DTO-based contracts — within a small, fully working codebase that can be run end-to-end "
        "with a single command."
    )

    doc.add_heading("1.2 Objectives", level=2)
    for line in [
        "Build a production-shaped Java REST backend covering authentication, CRUD, and aggregation.",
        "Apply Spring Boot’s opinionated stack (Web, Security, Data JPA, Validation) cohesively.",
        "Implement stateless JWT authentication with BCrypt-hashed passwords.",
        "Enforce per-user data ownership at the service layer (multi-tenant scoping).",
        "Provide a custom JPQL aggregation query for the monthly summary feature.",
        "Use modern Java language features — records, var, enhanced switch — where they improve clarity.",
        "Achieve the above with no XML configuration; rely on annotation-driven auto-configuration.",
    ]:
        add_bullet(doc, line)

    doc.add_heading("1.3 Scope", level=2)
    add_para(doc,
        "The Java backend implements: user registration and login, JWT issuance and parsing, a "
        "filter-based authentication chain, CRUD endpoints for categories and expenses, a custom "
        "monthly aggregation endpoint, global exception handling, request validation, and a one-time "
        "data seeder for a demo account. Out of scope (and noted in the Conclusion) are refresh "
        "tokens, password reset flows, and a production database migration framework."
    )

    page_break(doc)


def section_tech_stack(doc: Document) -> None:
    doc.add_heading("2. Technology Stack", level=1)
    add_para(doc,
        "Each component below was chosen to maximise the amount of behaviour we get for free from "
        "Spring Boot’s ecosystem while keeping the codebase small enough to read in a single sitting."
    )

    items = [
        ("Java 17 (LTS)",
         "Long-term support release. Provides records (used for DTOs), pattern matching for `instanceof`, "
         "enhanced switch, and `var` for local variable type inference. Spring Boot 3.x mandates JDK 17+."),
        ("Spring Boot 3.5",
         "Auto-configures embedded Tomcat, Jackson, dispatcher servlet, security filter chain, JPA "
         "EntityManagerFactory, validation, and devtools. The `@SpringBootApplication` annotation "
         "wires everything via component scanning, removing virtually all glue code."),
        ("Spring Web (Spring MVC)",
         "Annotation-driven REST controllers with content negotiation, request body deserialization, "
         "and bean validation integration. Returns JSON automatically when classpath sees Jackson."),
        ("Spring Data JPA + Hibernate 6",
         "Repository abstraction generates query implementations from method names "
         "(`findByUsername`, `existsByEmail`). Custom JPQL via `@Query` for aggregation. Hibernate "
         "is the default JPA provider."),
        ("Spring Security 6",
         "Filter-chain based security. Configured imperatively with `@Configuration` + "
         "`SecurityFilterChain` bean. Uses `DaoAuthenticationProvider` with our custom "
         "`UserDetailsService` and a `BCryptPasswordEncoder`."),
        ("JJWT 0.12",
         "io.jsonwebtoken: produces and verifies HS512-signed JWTs with the fluent builder API. "
         "Pure-Java, no native dependencies."),
        ("H2 Database",
         "Embedded SQL database that runs in-process. The dev profile uses a file-based URL "
         "(`jdbc:h2:file:./data/expense-tracker`) so data persists across restarts. Tests use "
         "in-memory URLs for isolation."),
        ("Apache Maven (Wrapper)",
         "Standard Java build tool. The Maven Wrapper (`./mvnw`) is committed so contributors do "
         "not need a globally installed Maven."),
        ("Project Lombok",
         "Annotation processor that generates getters, setters, builders, and constructors at "
         "compile time. Removes boilerplate from JPA entities (`@Getter @Setter @Builder`)."),
        ("Jakarta Bean Validation (Hibernate Validator)",
         "Declarative validation via annotations such as `@NotBlank`, `@Email`, `@DecimalMin`. "
         "Triggered with `@Valid` on controller parameters; failures produce 400 responses with "
         "structured field errors."),
        ("JUnit 5 + AssertJ + Spring Test",
         "Test framework with `@SpringBootTest` for context-aware integration tests. AssertJ "
         "provides fluent assertions; `@Transactional` on tests rolls back changes per method."),
        ("Spring Boot DevTools",
         "Detects classpath changes and triggers an automatic application restart during "
         "development. Disabled in production by classpath exclusion."),
    ]
    for name, desc in items:
        h = doc.add_paragraph()
        run = h.add_run(name)
        run.bold = True
        run.font.size = Pt(11)
        h.paragraph_format.space_after = Pt(0)
        add_para(doc, desc)

    page_break(doc)


def section_hld(doc: Document, tmpdir: Path) -> None:
    doc.add_heading("3. High-Level Design (HLD)", level=1)

    doc.add_heading("3.1 System Architecture", level=2)
    add_para(doc,
        "The system runs as two cooperating processes during development. The Java JVM hosts the "
        "Spring Boot REST API and the embedded H2 database. The Node.js Vite dev server hosts the "
        "React SPA. The browser loads the SPA, then makes cross-origin XHR requests directly to the "
        "Spring Boot API, presenting a JWT in the `Authorization` header on every protected call."
    )
    add_diagram(doc, "System architecture", DIAGRAMS["system_architecture"], tmpdir)

    add_para(doc,
        "Inside the JVM the request flows through Spring Security’s filter chain into the dispatcher "
        "servlet, then into the appropriate controller method. From there it goes to the service "
        "layer (business logic + transactional boundary), to the repository layer (Spring Data JPA "
        "interfaces), down to Hibernate, and finally to H2."
    )

    doc.add_heading("3.2 Layered Architecture", level=2)
    add_para(doc,
        "The Java code follows the classic three-tier layered pattern. Each layer has a single "
        "responsibility and depends only on the layer beneath it."
    )
    add_diagram(doc, "Layered architecture (Java packages)", DIAGRAMS["layered_architecture"], tmpdir)

    for line in [
        "**Controllers** are thin: they extract the authenticated user, delegate to a service, "
        "and return a DTO. They never talk to repositories directly.",
        "**Services** own business logic, validation that depends on existing data, and "
        "transactional boundaries (`@Transactional`).",
        "**Repositories** are Spring Data JPA interfaces. Method-name derivation handles most "
        "queries; `@Query` is used for the one aggregation we need.",
        "**Entities** map directly to database rows and contain no behaviour beyond JPA lifecycle "
        "callbacks (`@PrePersist`).",
    ]:
        add_bullet(doc, line)

    doc.add_heading("3.3 Process Boundaries", level=2)
    for line in [
        "**JVM process (port 8081)** — Spring Boot, embedded Tomcat, Hibernate, H2.",
        "**Node process (port 5173)** — Vite, only relevant in development; in production the "
        "React bundle is served by any static host.",
        "**Database** — H2 lives inside the JVM, not as a separate process.",
    ]:
        add_bullet(doc, line)

    page_break(doc)


def section_project_structure(doc: Document) -> None:
    doc.add_heading("4. Project Structure", level=1)

    doc.add_heading("4.1 Maven Layout", level=2)
    add_para(doc,
        "The project uses the standard Maven directory layout. The `pom.xml` declares Spring Boot "
        "as the parent (inheriting dependency versions and build plugins), then adds Web, Security, "
        "Data JPA, Thymeleaf-validation, H2, Lombok, JJWT, and the Spring Boot starter-test."
    )
    add_code(doc, """
expense-tracker-java/
├── pom.xml
├── mvnw, mvnw.cmd, .mvn/             ← Maven Wrapper
├── src/main/java/com/dakshak/expensetracker/   ← Java sources
├── src/main/resources/
│   └── application.properties
├── src/test/java/com/dakshak/expensetracker/   ← JUnit 5 tests
└── target/                           ← build output
""", caption="Project root")

    doc.add_heading("4.2 Package Organisation", level=2)
    add_para(doc,
        "Java packages are organised by feature (vertical slices), not by layer. Each feature "
        "package contains its own controller, service, repository, entity, and DTOs. Cross-cutting "
        "concerns live under `common/` and `config/`."
    )
    add_code(doc, """
com.dakshak.expensetracker
├── ExpenseTrackerApplication       ← @SpringBootApplication entry point
├── auth/                           ← register, login, JWT machinery
│   ├── AuthController
│   ├── AuthService
│   ├── AppUserDetailsService
│   ├── JwtService
│   ├── JwtAuthFilter
│   ├── UserPrincipal
│   ├── CurrentUser                  ← static helper
│   └── dto/AuthRequests             ← Register / Login / AuthResponse records
├── user/
│   ├── User                          ← @Entity
│   └── UserRepository                ← extends JpaRepository
├── category/                        ← per-user expense categories
├── expense/                         ← per-user expenses + summary
├── common/                          ← ApiError, NotFoundException, exception handler
└── config/                          ← SecurityConfig, DataSeeder
""", caption="Java packages")

    doc.add_heading("4.3 Application Entry Point", level=2)
    add_para(doc,
        "`ExpenseTrackerApplication` is the standard Spring Boot bootstrap class. The "
        "`@SpringBootApplication` meta-annotation is equivalent to "
        "`@Configuration` + `@EnableAutoConfiguration` + `@ComponentScan`, which together start the "
        "Spring container, scan this package and its sub-packages for `@Component`-annotated types, "
        "and trigger Spring Boot’s auto-configuration."
    )
    add_code(doc, """
@SpringBootApplication
public class ExpenseTrackerApplication {
    public static void main(String[] args) {
        SpringApplication.run(ExpenseTrackerApplication.class, args);
    }
}
""", caption="ExpenseTrackerApplication.java")

    page_break(doc)


def section_domain_model(doc: Document, tmpdir: Path) -> None:
    doc.add_heading("5. Domain Model & Persistence Layer", level=1)

    doc.add_heading("5.1 Entity Relationships", level=2)
    add_para(doc,
        "The model has three entities: `User`, `Category`, and `Expense`. A user owns many "
        "categories and many expenses; an expense optionally references a category. We deliberately "
        "do not declare bidirectional `@OneToMany` associations — instead, ownership is expressed "
        "by a foreign-key column (`user_id`) on the child entity, and the service layer enforces "
        "scoping via `findByIdAndUserId(...)`. This keeps the entities lean and avoids N+1 lazy-load "
        "surprises."
    )
    add_diagram(doc, "Entity-Relationship diagram", DIAGRAMS["er_diagram"], tmpdir)

    doc.add_heading("5.2 The User Entity", level=2)
    add_para(doc,
        "`User` represents an authentication identity. The username and email are unique. The "
        "password is never stored in plaintext — only its BCrypt hash is. A JPA lifecycle callback "
        "(`@PrePersist`) sets `createdAt` automatically the first time the entity is persisted."
    )
    add_code(doc, """
@Entity
@Table(name = "users", uniqueConstraints = {
        @UniqueConstraint(columnNames = "username"),
        @UniqueConstraint(columnNames = "email")
})
@Getter @Setter @NoArgsConstructor @AllArgsConstructor @Builder
public class User {

    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 60)
    private String username;

    @Column(nullable = false, length = 120)
    private String email;

    @Column(nullable = false)
    private String passwordHash;

    @Column(nullable = false)
    private Instant createdAt;

    @PrePersist
    void onCreate() {
        if (createdAt == null) createdAt = Instant.now();
    }
}
""", caption="user/User.java")

    add_para(doc,
        "Key annotations explained:"
    )
    for line in [
        "`@Entity` — marks the class as a JPA-managed entity; Hibernate creates a corresponding row mapping.",
        "`@Table(name=\"users\")` — `user` is a reserved keyword in some databases, so we name the table explicitly.",
        "`@UniqueConstraint` — generates `UNIQUE` indexes that protect against duplicate registrations.",
        "`@Id @GeneratedValue(IDENTITY)` — primary key generated by an auto-incrementing column.",
        "`@Builder` (Lombok) — generates a fluent builder so we can write `User.builder().username(...).build()`.",
        "`@PrePersist` — JPA callback fired before the first INSERT, used to stamp `createdAt`.",
    ]:
        add_bullet(doc, line)

    doc.add_heading("5.3 The Category Entity", level=2)
    add_para(doc,
        "`Category` is per-user — the composite unique constraint `(user_id, name)` lets two "
        "different users both have a “Food” category without colliding."
    )
    add_code(doc, """
@Entity
@Table(name = "categories", uniqueConstraints = {
        @UniqueConstraint(columnNames = {"user_id", "name"})
})
@Getter @Setter @NoArgsConstructor @AllArgsConstructor @Builder
public class Category {

    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 60)
    private String name;

    @Column(length = 9)
    private String color;     // e.g. "#ef4444"

    @Column(name = "user_id", nullable = false)
    private Long userId;
}
""", caption="category/Category.java")

    doc.add_heading("5.4 The Expense Entity", level=2)
    add_para(doc,
        "`Expense` is the workhorse entity. Money is stored as `BigDecimal` (precision 12, scale 2) — "
        "never `double` — to avoid the floating-point rounding surprises that plague financial code. "
        "An explicit composite index `(user_id, date)` accelerates the most common access pattern: "
        "“list one user’s expenses in a date range, newest first.” A null `categoryId` is allowed, "
        "representing an uncategorised expense."
    )
    add_code(doc, """
@Entity
@Table(name = "expenses", indexes = {
        @Index(name = "idx_expense_user_date", columnList = "user_id,date")
})
@Getter @Setter @NoArgsConstructor @AllArgsConstructor @Builder
public class Expense {

    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, precision = 12, scale = 2)
    private BigDecimal amount;

    @Column(length = 255)
    private String description;

    @Column(nullable = false)
    private LocalDate date;

    @Column(name = "category_id")
    private Long categoryId;

    @Column(name = "user_id", nullable = false)
    private Long userId;
}
""", caption="expense/Expense.java")

    doc.add_heading("5.5 Repositories", level=2)
    add_para(doc,
        "Spring Data JPA generates implementations for these interfaces at runtime. The method names "
        "follow the “query derivation” convention — Spring parses the name and synthesises the "
        "appropriate JPQL. Where a method name would be too unwieldy or where we need aggregation, "
        "we drop down to `@Query` with explicit JPQL."
    )
    add_code(doc, """
public interface UserRepository extends JpaRepository<User, Long> {
    Optional<User> findByUsername(String username);
    boolean existsByUsername(String username);
    boolean existsByEmail(String email);
}
""", caption="user/UserRepository.java")

    add_code(doc, """
public interface ExpenseRepository extends JpaRepository<Expense, Long> {

    Optional<Expense> findByIdAndUserId(Long id, Long userId);

    @Query(\"\"\"
            SELECT e FROM Expense e
            WHERE e.userId = :userId
              AND (:from IS NULL OR e.date >= :from)
              AND (:to IS NULL OR e.date <= :to)
              AND (:categoryId IS NULL OR e.categoryId = :categoryId)
            ORDER BY e.date DESC, e.id DESC
            \"\"\")
    List<Expense> search(@Param(\"userId\") Long userId,
                         @Param(\"from\") LocalDate from,
                         @Param(\"to\") LocalDate to,
                         @Param(\"categoryId\") Long categoryId);

    @Query(\"\"\"
            SELECT COALESCE(e.categoryId, 0) AS categoryId, COALESCE(SUM(e.amount), 0) AS total
            FROM Expense e
            WHERE e.userId = :userId AND e.date BETWEEN :from AND :to
            GROUP BY e.categoryId
            \"\"\")
    List<CategoryTotal> sumByCategoryBetween(@Param(\"userId\") Long userId,
                                             @Param(\"from\") LocalDate from,
                                             @Param(\"to\") LocalDate to);

    interface CategoryTotal {
        Long getCategoryId();
        BigDecimal getTotal();
    }
}
""", caption="expense/ExpenseRepository.java")

    add_para(doc,
        "Two patterns to highlight here:"
    )
    for line in [
        "**Optional-IS-NULL filtering.** The `search` query treats each `@Param` as optional — if "
        "the parameter is `null` the corresponding predicate is short-circuited. This lets one query "
        "method serve all combinations of filters (date-from, date-to, category) without code duplication.",
        "**Interface-based projection.** `CategoryTotal` is a Spring Data projection: at runtime "
        "Spring synthesises an implementation that maps the SELECT columns to the getter names. "
        "It avoids declaring a separate DTO class for an internal query result.",
    ]:
        add_bullet(doc, line)

    page_break(doc)


def section_auth(doc: Document, tmpdir: Path) -> None:
    doc.add_heading("6. Authentication & Security Module", level=1)
    add_para(doc,
        "Authentication is the largest non-trivial subsystem in the backend. It uses Spring Security "
        "(filter-chain based authorisation) layered on top of JWT (stateless credential carrier). "
        "Passwords are stored as BCrypt hashes; tokens are signed with HS512."
    )

    doc.add_heading("6.1 Security Architecture & Filter Chain", level=2)
    add_para(doc,
        "Spring Security is implemented as a chain of servlet filters. We register one custom "
        "filter — `JwtAuthFilter` — before Spring’s built-in `UsernamePasswordAuthenticationFilter`. "
        "Our filter inspects the `Authorization` header on every request, parses the JWT if present, "
        "and populates the `SecurityContext` with a `UserPrincipal`. From that point on the rest of "
        "the security chain treats the request as authenticated."
    )
    add_diagram(doc, "Spring Security filter chain", DIAGRAMS["filter_chain"], tmpdir)

    doc.add_heading("6.2 JwtService — issuing and parsing tokens", level=2)
    add_para(doc,
        "`JwtService` is the only component that knows how to mint and verify JWTs. The signing key "
        "is constructed from the `app.jwt.secret` property (which must be at least 32 bytes, "
        "enforced at startup). Tokens carry the user id as the `sub` claim and the username as a "
        "custom claim, both of which are consumed by `JwtAuthFilter`."
    )
    add_code(doc, """
@Service
public class JwtService {

    private final SecretKey key;
    private final long expirationMs;

    public JwtService(@Value(\"${app.jwt.secret}\") String secret,
                      @Value(\"${app.jwt.expiration-ms}\") long expirationMs) {
        byte[] bytes = secret.getBytes(StandardCharsets.UTF_8);
        if (bytes.length < 32) {
            throw new IllegalStateException(\"app.jwt.secret must be at least 32 bytes\");
        }
        this.key = Keys.hmacShaKeyFor(bytes);
        this.expirationMs = expirationMs;
    }

    public String issue(Long userId, String username) {
        Date now = new Date();
        return Jwts.builder()
                .subject(String.valueOf(userId))
                .claim(\"username\", username)
                .issuedAt(now)
                .expiration(new Date(now.getTime() + expirationMs))
                .signWith(key)
                .compact();
    }

    public Claims parse(String token) {
        return Jwts.parser()
                .verifyWith(key)
                .build()
                .parseSignedClaims(token)
                .getPayload();
    }
}
""", caption="auth/JwtService.java")

    doc.add_heading("6.3 UserPrincipal & AppUserDetailsService", level=2)
    add_para(doc,
        "Spring Security needs a `UserDetails` object to represent an authenticated principal. We "
        "implement it as a Java record — `UserPrincipal` — that holds just the user id, username, "
        "and password hash. `AppUserDetailsService` is the bridge between Spring Security and our "
        "JPA repository: given a username, it loads the `User` and wraps it as a `UserPrincipal`."
    )
    add_code(doc, """
public record UserPrincipal(Long id, String username, String passwordHash) implements UserDetails {

    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return List.of(new SimpleGrantedAuthority(\"ROLE_USER\"));
    }
    @Override public String getPassword() { return passwordHash; }
    @Override public String getUsername() { return username; }
    // ... other UserDetails methods return true
}
""", caption="auth/UserPrincipal.java")

    add_code(doc, """
@Service
@RequiredArgsConstructor
public class AppUserDetailsService implements UserDetailsService {

    private final UserRepository userRepository;

    @Override
    public UserDetails loadUserByUsername(String username) {
        return userRepository.findByUsername(username)
                .map(u -> new UserPrincipal(u.getId(), u.getUsername(), u.getPasswordHash()))
                .orElseThrow(() -> new UsernameNotFoundException(\"User not found: \" + username));
    }
}
""", caption="auth/AppUserDetailsService.java")

    doc.add_heading("6.4 JwtAuthFilter — the per-request gatekeeper", level=2)
    add_para(doc,
        "This is the most security-critical class. It extends `OncePerRequestFilter` so the servlet "
        "container guarantees it runs at most once per HTTP request, even when forwards or "
        "asynchronous dispatch are involved. Its job is small but precise: read the bearer token, "
        "verify it, and place a `UserPrincipal` into the `SecurityContext`. If the token is missing "
        "or invalid, the request continues anonymously and Spring Security’s normal rules will reject "
        "it with 401 if the path is protected."
    )
    add_code(doc, """
@Component
@RequiredArgsConstructor
public class JwtAuthFilter extends OncePerRequestFilter {

    public static final String COOKIE_NAME = \"AUTH_TOKEN\";
    private final JwtService jwtService;

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain chain)
            throws ServletException, IOException {

        String token = extractToken(request);
        if (token != null && SecurityContextHolder.getContext().getAuthentication() == null) {
            try {
                Claims claims = jwtService.parse(token);
                Long userId = Long.valueOf(claims.getSubject());
                String username = claims.get(\"username\", String.class);
                UserPrincipal principal = new UserPrincipal(userId, username, \"\");
                var auth = new UsernamePasswordAuthenticationToken(
                        principal, null, principal.getAuthorities());
                SecurityContextHolder.getContext().setAuthentication(auth);
            } catch (JwtException | IllegalArgumentException ignored) {
                // invalid/expired token → leave anonymous
            }
        }
        chain.doFilter(request, response);
    }

    private String extractToken(HttpServletRequest request) {
        String header = request.getHeader(\"Authorization\");
        if (header != null && header.startsWith(\"Bearer \")) return header.substring(7);
        if (request.getCookies() != null) {
            for (Cookie c : request.getCookies()) {
                if (COOKIE_NAME.equals(c.getName())) return c.getValue();
            }
        }
        return null;
    }
}
""", caption="auth/JwtAuthFilter.java")

    doc.add_heading("6.5 SecurityConfig — wiring it all together", level=2)
    add_para(doc,
        "`SecurityConfig` is a `@Configuration` class that exposes three beans: a "
        "`PasswordEncoder` (BCrypt), a `DaoAuthenticationProvider` connecting Spring Security to "
        "our `UserDetailsService`, and a `SecurityFilterChain` describing the rules. The chain "
        "permits `/api/auth/**` and CORS preflight, requires authentication for everything else, "
        "and registers `JwtAuthFilter` before the standard authentication filter."
    )
    add_code(doc, """
@Configuration
@RequiredArgsConstructor
public class SecurityConfig {

    private final JwtAuthFilter jwtAuthFilter;
    private final UserDetailsService userDetailsService;

    @Bean public PasswordEncoder passwordEncoder() { return new BCryptPasswordEncoder(); }

    @Bean
    public DaoAuthenticationProvider authenticationProvider(PasswordEncoder enc) {
        DaoAuthenticationProvider p = new DaoAuthenticationProvider();
        p.setUserDetailsService(userDetailsService);
        p.setPasswordEncoder(enc);
        return p;
    }

    @Bean
    public AuthenticationManager authenticationManager(DaoAuthenticationProvider p) {
        return p::authenticate;
    }

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {
        http
            .cors(c -> c.configurationSource(corsConfigurationSource()))
            .csrf(AbstractHttpConfigurer::disable)
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth
                .requestMatchers(
                    AntPathRequestMatcher.antMatcher(\"/api/auth/**\"),
                    AntPathRequestMatcher.antMatcher(HttpMethod.OPTIONS, \"/**\")
                ).permitAll()
                .anyRequest().authenticated())
            .exceptionHandling(eh -> eh.authenticationEntryPoint(
                    new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED)))
            .addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class);
        return http.build();
    }
}
""", caption="config/SecurityConfig.java (excerpt)")

    add_para(doc,
        "Several deliberate decisions are encoded in this configuration:"
    )
    for line in [
        "`STATELESS` session policy — Spring will not create an HTTP session; every request must "
        "carry its own credential. This is what makes the server horizontally scalable.",
        "`csrf().disable()` — CSRF protection is unnecessary for a stateless JWT API; the token "
        "is supplied explicitly in the header, so a third-party site cannot forge a request.",
        "`HttpStatusEntryPoint(401)` — when an unauthenticated request hits a protected route, we "
        "respond with a plain 401 instead of redirecting. The SPA decides what to do.",
        "`addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class)` — places "
        "our token parser early enough that subsequent filters see an authenticated context.",
    ]:
        add_bullet(doc, line)

    doc.add_heading("6.6 AuthService — register and login", level=2)
    add_para(doc,
        "`AuthService` is the business logic for the two auth endpoints. `register` checks for "
        "username/email collisions, hashes the password, persists the new user, and immediately "
        "issues a JWT so the client can proceed. `login` delegates the credential check to Spring’s "
        "`AuthenticationManager` (which transparently invokes BCrypt’s constant-time compare) and "
        "then issues a JWT on success."
    )
    add_code(doc, """
@Service
@RequiredArgsConstructor
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final AuthenticationManager authenticationManager;
    private final JwtService jwtService;

    @Transactional
    public AuthResponse register(RegisterRequest req) {
        if (userRepository.existsByUsername(req.username()))
            throw new BadRequestException(\"Username already taken\");
        if (userRepository.existsByEmail(req.email()))
            throw new BadRequestException(\"Email already registered\");

        User user = User.builder()
                .username(req.username())
                .email(req.email())
                .passwordHash(passwordEncoder.encode(req.password()))
                .build();
        userRepository.save(user);
        return new AuthResponse(jwtService.issue(user.getId(), user.getUsername()),
                                user.getId(), user.getUsername());
    }

    public AuthResponse login(LoginRequest req) {
        Authentication auth = authenticationManager.authenticate(
                new UsernamePasswordAuthenticationToken(req.username(), req.password()));
        UserPrincipal p = (UserPrincipal) auth.getPrincipal();
        return new AuthResponse(jwtService.issue(p.id(), p.username()), p.id(), p.username());
    }
}
""", caption="auth/AuthService.java")

    doc.add_heading("6.7 AuthController — the HTTP entry points", level=2)
    add_code(doc, """
@RestController
@RequestMapping(\"/api/auth\")
@RequiredArgsConstructor
public class AuthController {

    private final AuthService authService;

    @PostMapping(\"/register\")
    public AuthResponse register(@Valid @RequestBody RegisterRequest req,
                                 HttpServletResponse response) {
        AuthResponse res = authService.register(req);
        setAuthCookie(response, res.token());
        return res;
    }

    @PostMapping(\"/login\")
    public AuthResponse login(@Valid @RequestBody LoginRequest req,
                              HttpServletResponse response) {
        AuthResponse res = authService.login(req);
        setAuthCookie(response, res.token());
        return res;
    }
}
""", caption="auth/AuthController.java (excerpt)")

    doc.add_heading("6.8 Login Sequence", level=2)
    add_para(doc,
        "The diagram below traces a successful login through every Java component."
    )
    add_diagram(doc, "Login sequence", DIAGRAMS["login_sequence"], tmpdir)

    page_break(doc)


def section_categories(doc: Document) -> None:
    doc.add_heading("7. Category Management Module", level=1)
    add_para(doc,
        "Categories are how a user organises their expenses. The category module is the simplest "
        "CRUD subsystem in the application — its job is to expose four endpoints (list, create, "
        "update, delete) while ensuring that one user can never see or mutate another user’s data."
    )

    doc.add_heading("7.1 CategoryService", level=2)
    add_para(doc,
        "Every public method takes a `userId` as the first argument. This is not loaded from "
        "session state inside the service; it is passed in from the controller, which read it from "
        "the `SecurityContext`. The service uses repository methods that include the user id in "
        "every WHERE clause, so a malicious user cannot mutate someone else’s category by guessing "
        "an id."
    )
    add_code(doc, """
@Service
@RequiredArgsConstructor
public class CategoryService {

    private final CategoryRepository categoryRepository;

    public List<CategoryDto> list(Long userId) {
        return categoryRepository.findAllByUserIdOrderByNameAsc(userId).stream()
                .map(CategoryService::toDto)
                .toList();
    }

    @Transactional
    public CategoryDto create(Long userId, CategoryRequest req) {
        if (categoryRepository.existsByUserIdAndNameIgnoreCase(userId, req.name())) {
            throw new BadRequestException(\"Category with that name already exists\");
        }
        Category c = Category.builder()
                .userId(userId)
                .name(req.name().trim())
                .color(normalizeColor(req.color()))
                .build();
        return toDto(categoryRepository.save(c));
    }

    @Transactional
    public CategoryDto update(Long userId, Long id, CategoryRequest req) {
        Category c = categoryRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new NotFoundException(\"Category not found\"));
        c.setName(req.name().trim());
        c.setColor(normalizeColor(req.color()));
        return toDto(c);                  // managed entity → flushed on tx commit
    }
    // delete(...) and helpers omitted for brevity
}
""", caption="category/CategoryService.java (excerpt)")

    doc.add_heading("7.2 CategoryController", level=2)
    add_para(doc,
        "The controller is intentionally trivial. It pulls the authenticated user’s id from the "
        "static helper `CurrentUser.requireId()` (which reads `SecurityContextHolder`) and forwards "
        "to the service. Validation annotations on the request DTO trigger Bean Validation."
    )
    add_code(doc, """
@RestController
@RequestMapping(\"/api/categories\")
@RequiredArgsConstructor
public class CategoryController {

    private final CategoryService categoryService;

    @GetMapping
    public List<CategoryDto> list() {
        return categoryService.list(CurrentUser.requireId());
    }

    @PostMapping
    public CategoryDto create(@Valid @RequestBody CategoryRequest req) {
        return categoryService.create(CurrentUser.requireId(), req);
    }

    @PutMapping(\"/{id}\")
    public CategoryDto update(@PathVariable Long id, @Valid @RequestBody CategoryRequest req) {
        return categoryService.update(CurrentUser.requireId(), id, req);
    }

    @DeleteMapping(\"/{id}\")
    public void delete(@PathVariable Long id) {
        categoryService.delete(CurrentUser.requireId(), id);
    }
}
""", caption="category/CategoryController.java")

    doc.add_heading("7.3 DTOs as Java records", level=2)
    add_para(doc,
        "Both the request and the response are immutable Java records. Records reduce DTOs to a "
        "single line of intent and automatically generate equals, hashCode, toString, and accessors. "
        "Validation annotations live alongside the record components."
    )
    add_code(doc, """
public record CategoryRequest(
        @NotBlank @Size(max = 60) String name,
        @Pattern(regexp = \"^#?[0-9a-fA-F]{6}$\",
                 message = \"color must be a hex like #aabbcc\") String color
) {}

public record CategoryDto(Long id, String name, String color) {}
""", caption="category/dto/CategoryRequest & CategoryDto")

    page_break(doc)


def section_expenses(doc: Document, tmpdir: Path) -> None:
    doc.add_heading("8. Expense Management Module", level=1)
    add_para(doc,
        "The expense module is the heart of the application. Every other feature exists to support "
        "creating, querying, and aggregating expenses."
    )

    doc.add_heading("8.1 Defining an Expense — ExpenseService.create", level=2)
    add_para(doc,
        "Creating an expense is a transactional operation. Before persistence we verify that the "
        "supplied `categoryId`, if any, actually belongs to the same user — otherwise a user could "
        "tag their expense with a category they do not own. The verification is centralised in a "
        "`verifyCategory()` helper so we don’t repeat the check in `update()`."
    )
    add_code(doc, """
@Transactional
public ExpenseDto create(Long userId, ExpenseRequest req) {
    verifyCategory(userId, req.categoryId());
    Expense e = Expense.builder()
            .userId(userId)
            .amount(req.amount())
            .description(req.description())
            .date(req.date())
            .categoryId(req.categoryId())
            .build();
    Expense saved = expenseRepository.save(e);
    return toDto(saved, loadCategoryNames(userId));
}

private void verifyCategory(Long userId, Long categoryId) {
    if (categoryId == null) return;        // uncategorised is allowed
    categoryRepository.findByIdAndUserId(categoryId, userId)
            .orElseThrow(() -> new BadRequestException(\"Invalid category for this user\"));
}
""", caption="expense/ExpenseService.create + verifyCategory")

    add_para(doc,
        "The request DTO carries Bean Validation annotations that fire before this method is even "
        "entered. Spring MVC’s argument resolver invokes the validator; failures bubble up to "
        "`GlobalExceptionHandler` and are converted into a 400 response. The service can therefore "
        "trust that `amount > 0`, `date != null`, and `description.length() <= 255` without "
        "re-checking."
    )
    add_code(doc, """
public record ExpenseRequest(
        @NotNull @DecimalMin(value = \"0.01\", message = \"amount must be > 0\")
        BigDecimal amount,

        @Size(max = 255) String description,

        @NotNull LocalDate date,

        Long categoryId
) {}
""", caption="expense/dto/ExpenseRequest.java")

    doc.add_heading("8.2 Showing Expenses — ExpenseService.search", level=2)
    add_para(doc,
        "The list endpoint accepts three optional filters: `from`, `to`, and `categoryId`. Rather "
        "than build a dynamic Criteria query, we lean on the optional-IS-NULL pattern in JPQL "
        "(see §5.5). The service’s job is to call the repository, then map each `Expense` to an "
        "`ExpenseDto` enriched with the category’s name (so the FE doesn’t have to make a second "
        "round-trip)."
    )
    add_code(doc, """
public List<ExpenseDto> search(Long userId, LocalDate from, LocalDate to, Long categoryId) {
    List<Expense> expenses = expenseRepository.search(userId, from, to, categoryId);
    Map<Long, String> categoryNames = loadCategoryNames(userId);
    return expenses.stream()
            .map(e -> toDto(e, categoryNames))
            .toList();
}

private Map<Long, String> loadCategoryNames(Long userId) {
    Map<Long, String> map = new HashMap<>();
    categoryRepository.findAllByUserIdOrderByNameAsc(userId)
            .forEach(c -> map.put(c.getId(), c.getName()));
    return map;
}

private static ExpenseDto toDto(Expense e, Map<Long, String> categoryNames) {
    String catName = e.getCategoryId() == null ? null : categoryNames.get(e.getCategoryId());
    return new ExpenseDto(e.getId(), e.getAmount(), e.getDescription(), e.getDate(),
            e.getCategoryId(), catName);
}
""", caption="expense/ExpenseService.search + helpers")

    doc.add_heading("8.3 Update / Delete with ownership scoping", level=2)
    add_para(doc,
        "Mutating endpoints follow the same defensive shape: load the entity by `(id, userId)`, "
        "throw `NotFoundException` (which becomes 404) if no row matches, and otherwise mutate. A "
        "user attempting to delete another user’s expense gets the same 404 they would get for a "
        "non-existent expense — we deliberately do not leak information about whether a row exists."
    )
    add_code(doc, """
@Transactional
public ExpenseDto update(Long userId, Long id, ExpenseRequest req) {
    Expense e = expenseRepository.findByIdAndUserId(id, userId)
            .orElseThrow(() -> new NotFoundException(\"Expense not found\"));
    verifyCategory(userId, req.categoryId());
    e.setAmount(req.amount());
    e.setDescription(req.description());
    e.setDate(req.date());
    e.setCategoryId(req.categoryId());
    return toDto(e, loadCategoryNames(userId));   // dirty checking → automatic UPDATE
}

@Transactional
public void delete(Long userId, Long id) {
    Expense e = expenseRepository.findByIdAndUserId(id, userId)
            .orElseThrow(() -> new NotFoundException(\"Expense not found\"));
    expenseRepository.delete(e);
}
""", caption="expense/ExpenseService update / delete")

    add_para(doc,
        "Note an idiomatic Hibernate detail in `update`: we modify the loaded entity in place and "
        "do not call `save()`. Because the method is `@Transactional`, the persistence context "
        "automatically detects the dirty state at commit and emits the appropriate UPDATE — a "
        "feature called *automatic dirty checking*."
    )

    doc.add_heading("8.4 ExpenseController — the HTTP surface", level=2)
    add_code(doc, """
@RestController
@RequestMapping(\"/api/expenses\")
@RequiredArgsConstructor
public class ExpenseController {

    private final ExpenseService expenseService;

    @GetMapping
    public List<ExpenseDto> list(
            @RequestParam(required = false)
            @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false)
            @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @RequestParam(required = false) Long categoryId) {
        return expenseService.search(CurrentUser.requireId(), from, to, categoryId);
    }

    @PostMapping
    public ExpenseDto create(@Valid @RequestBody ExpenseRequest req) {
        return expenseService.create(CurrentUser.requireId(), req);
    }

    @PutMapping(\"/{id}\")
    public ExpenseDto update(@PathVariable Long id, @Valid @RequestBody ExpenseRequest req) {
        return expenseService.update(CurrentUser.requireId(), id, req);
    }

    @DeleteMapping(\"/{id}\")
    public void delete(@PathVariable Long id) {
        expenseService.delete(CurrentUser.requireId(), id);
    }

    @GetMapping(\"/summary\")
    public MonthlySummary summary(@RequestParam(required = false) String month) {
        return expenseService.monthlySummary(CurrentUser.requireId(), month);
    }
}
""", caption="expense/ExpenseController.java")

    doc.add_heading("8.5 Authenticated Request Flow", level=2)
    add_para(doc,
        "The diagram below traces a `GET /api/expenses` call through the filter chain into the "
        "controller, service, repository, and back."
    )
    add_diagram(doc, "Authenticated request flow", DIAGRAMS["request_sequence"], tmpdir)

    page_break(doc)


def section_dashboard(doc: Document, tmpdir: Path) -> None:
    doc.add_heading("9. Dashboard & Monthly Summary", level=1)
    add_para(doc,
        "The dashboard is powered by a single aggregation endpoint — `GET /api/expenses/summary?month=YYYY-MM`. "
        "It returns the user’s total spend for the month plus a per-category breakdown sorted by "
        "magnitude. The frontend renders this as a doughnut chart."
    )

    doc.add_heading("9.1 The Aggregation Query", level=2)
    add_para(doc,
        "Spring Data cannot derive a `GROUP BY` query from a method name, so we drop down to "
        "explicit JPQL. The query returns rows shaped like `(categoryId, total)`. We use a Spring "
        "Data interface projection (`CategoryTotal`) to bind those columns to typed getters without "
        "declaring a separate DTO class."
    )
    add_code(doc, """
@Query(\"\"\"
        SELECT COALESCE(e.categoryId, 0) AS categoryId, COALESCE(SUM(e.amount), 0) AS total
        FROM Expense e
        WHERE e.userId = :userId AND e.date BETWEEN :from AND :to
        GROUP BY e.categoryId
        \"\"\")
List<CategoryTotal> sumByCategoryBetween(@Param(\"userId\") Long userId,
                                         @Param(\"from\") LocalDate from,
                                         @Param(\"to\") LocalDate to);

interface CategoryTotal {
    Long getCategoryId();
    BigDecimal getTotal();
}
""", caption="expense/ExpenseRepository.java — aggregation")

    doc.add_heading("9.2 monthlySummary() Method Walkthrough", level=2)
    add_para(doc,
        "The service parses the requested month string into a `YearMonth` (using `java.time` — never "
        "a legacy `Date`), computes the inclusive date range, runs the aggregation query, then joins "
        "the results against the user’s categories so each row carries the category name and color. "
        "The result is sorted descending by total so the largest category appears first."
    )
    add_code(doc, """
public MonthlySummary monthlySummary(Long userId, String month) {
    YearMonth ym = parseMonth(month);
    LocalDate from = ym.atDay(1);
    LocalDate to   = ym.atEndOfMonth();

    List<CategoryTotal> rows =
            expenseRepository.sumByCategoryBetween(userId, from, to);

    Map<Long, Category> categoriesById = new HashMap<>();
    categoryRepository.findAllByUserIdOrderByNameAsc(userId)
            .forEach(c -> categoriesById.put(c.getId(), c));

    BigDecimal total = BigDecimal.ZERO;
    List<CategoryBreakdown> breakdown = new ArrayList<>();
    for (var row : rows) {
        BigDecimal rowTotal = row.getTotal() == null ? BigDecimal.ZERO : row.getTotal();
        total = total.add(rowTotal);
        Long catId = row.getCategoryId();
        Category cat = (catId == null || catId == 0) ? null : categoriesById.get(catId);
        breakdown.add(new CategoryBreakdown(
                cat == null ? null : cat.getId(),
                cat == null ? \"Uncategorized\" : cat.getName(),
                cat == null ? null : cat.getColor(),
                rowTotal));
    }
    breakdown.sort((a, b) -> b.total().compareTo(a.total()));
    return new MonthlySummary(ym.toString(), total, breakdown);
}
""", caption="expense/ExpenseService.monthlySummary")

    doc.add_heading("9.3 The Response Shape", level=2)
    add_code(doc, """
public record MonthlySummary(
        String month, BigDecimal total, List<CategoryBreakdown> byCategory) {

    public record CategoryBreakdown(
            Long categoryId, String categoryName, String color, BigDecimal total) {}
}
""", caption="expense/dto/MonthlySummary.java")

    doc.add_heading("9.4 Sequence Diagram", level=2)
    add_diagram(doc, "Monthly summary sequence", DIAGRAMS["summary_sequence"], tmpdir)

    page_break(doc)


def section_cross_cutting(doc: Document) -> None:
    doc.add_heading("10. Cross-Cutting Concerns", level=1)

    doc.add_heading("10.1 Global Exception Handling", level=2)
    add_para(doc,
        "All controller exceptions funnel through a single `@RestControllerAdvice`. This keeps "
        "controllers free of try/catch noise and guarantees a uniform error envelope on every "
        "non-2xx response. The handler maps known exception types to HTTP statuses and converts "
        "Bean Validation failures into a structured `fieldErrors` map."
    )
    add_code(doc, """
@RestControllerAdvice(basePackages = \"com.dakshak.expensetracker\")
public class GlobalExceptionHandler {

    @ExceptionHandler(NotFoundException.class)
    public ResponseEntity<ApiError> handleNotFound(NotFoundException ex) {
        return ResponseEntity.status(NOT_FOUND)
                .body(ApiError.of(404, \"Not Found\", ex.getMessage()));
    }

    @ExceptionHandler(BadRequestException.class)
    public ResponseEntity<ApiError> handleBadRequest(BadRequestException ex) {
        return ResponseEntity.status(BAD_REQUEST)
                .body(ApiError.of(400, \"Bad Request\", ex.getMessage()));
    }

    @ExceptionHandler(BadCredentialsException.class)
    public ResponseEntity<ApiError> handleBadCreds(BadCredentialsException ex) {
        return ResponseEntity.status(UNAUTHORIZED)
                .body(ApiError.of(401, \"Unauthorized\", \"Invalid username or password\"));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ApiError> handleValidation(MethodArgumentNotValidException ex) {
        Map<String, String> fieldErrors = new LinkedHashMap<>();
        ex.getBindingResult().getFieldErrors().forEach(fe ->
                fieldErrors.put(fe.getField(), fe.getDefaultMessage()));
        return ResponseEntity.status(BAD_REQUEST)
                .body(ApiError.of(400, \"Validation Failed\",
                                  \"Request body has invalid fields\", fieldErrors));
    }
}
""", caption="common/GlobalExceptionHandler.java")

    add_para(doc,
        "The error envelope is itself a record, so its JSON shape is dictated by Jackson’s default "
        "rules with no extra configuration:"
    )
    add_code(doc, """
public record ApiError(Instant timestamp, int status, String error,
                       String message, Map<String, String> fieldErrors) {

    public static ApiError of(int status, String error, String message) {
        return new ApiError(Instant.now(), status, error, message, Map.of());
    }

    public static ApiError of(int status, String error, String message,
                              Map<String, String> fieldErrors) {
        return new ApiError(Instant.now(), status, error, message, fieldErrors);
    }
}
""", caption="common/ApiError.java")

    doc.add_heading("10.2 Bean Validation", level=2)
    add_para(doc,
        "Validation runs before any controller body executes. Annotations like `@NotBlank`, "
        "`@Email`, `@Size`, `@Pattern`, `@DecimalMin`, and `@NotNull` declare constraints "
        "alongside the DTO components, where they belong. The `@Valid` annotation on the controller "
        "parameter triggers validation; if anything fails, Spring throws "
        "`MethodArgumentNotValidException` and our advice converts it into a structured 400."
    )

    doc.add_heading("10.3 The CurrentUser Helper", level=2)
    add_para(doc,
        "Every authenticated controller method needs the current user’s id. Rather than scatter "
        "boilerplate that reaches into `SecurityContextHolder`, we put it in one tiny helper:"
    )
    add_code(doc, """
public final class CurrentUser {
    private CurrentUser() {}

    public static Long requireId() {
        Object principal = SecurityContextHolder.getContext().getAuthentication().getPrincipal();
        if (principal instanceof UserPrincipal up) return up.id();
        throw new IllegalStateException(\"No authenticated user in context\");
    }
}
""", caption="auth/CurrentUser.java")

    add_para(doc,
        "The method uses Java 16’s pattern matching for `instanceof` to extract the principal in "
        "one line. If the security filter chain is misconfigured — say, a public endpoint reaches "
        "this code — we fail loudly with `IllegalStateException` rather than silently returning null."
    )

    page_break(doc)


def section_config(doc: Document) -> None:
    doc.add_heading("11. Configuration & Bootstrapping", level=1)

    doc.add_heading("11.1 application.properties", level=2)
    add_para(doc,
        "All configurable knobs live in `src/main/resources/application.properties`. Any property "
        "can be overridden at runtime via an environment variable thanks to Spring’s placeholder "
        "syntax (`${ENV_VAR:default}`)."
    )
    add_code(doc, """
spring.application.name=expense-tracker
server.port=${SERVER_PORT:8081}

# H2 file-based DB
spring.datasource.url=jdbc:h2:file:./data/expense-tracker;AUTO_SERVER=TRUE
spring.datasource.driver-class-name=org.h2.Driver
spring.datasource.username=sa

spring.jpa.hibernate.ddl-auto=update
spring.jpa.open-in-view=false

# CORS for the React dev server
app.cors.allowed-origins=${CORS_ALLOWED_ORIGINS:http://localhost:5173}

# JWT (override via env in prod). At least 32 bytes for HS256/HS512.
app.jwt.secret=${JWT_SECRET:change-me-in-prod-please-use-a-very-long-random-secret-key-here-32bytes-min}
app.jwt.expiration-ms=86400000
""", caption="src/main/resources/application.properties (excerpt)")

    doc.add_heading("11.2 The DataSeeder", level=2)
    add_para(doc,
        "`DataSeeder` implements Spring Boot’s `CommandLineRunner` interface. Spring invokes its "
        "`run` method exactly once after the application context is fully initialised. We use it to "
        "create a demo user with sample expenses on a fresh database, so reviewers can log in "
        "(`demo` / `demo1234`) and see a populated dashboard immediately."
    )
    add_code(doc, """
@Component
@RequiredArgsConstructor
@Slf4j
public class DataSeeder implements CommandLineRunner {

    private final UserRepository userRepository;
    private final CategoryRepository categoryRepository;
    private final ExpenseRepository expenseRepository;
    private final PasswordEncoder passwordEncoder;

    @Override
    @Transactional
    public void run(String... args) {
        if (userRepository.count() > 0) return;            // idempotent

        User demo = userRepository.save(User.builder()
                .username(\"demo\")
                .email(\"demo@example.com\")
                .passwordHash(passwordEncoder.encode(\"demo1234\"))
                .build());

        var categories = categoryRepository.saveAll(List.of(
                Category.builder().userId(demo.getId()).name(\"Food\").color(\"#ef4444\").build(),
                Category.builder().userId(demo.getId()).name(\"Transport\").color(\"#3b82f6\").build(),
                Category.builder().userId(demo.getId()).name(\"Entertainment\").color(\"#a855f7\").build(),
                Category.builder().userId(demo.getId()).name(\"Bills\").color(\"#f59e0b\").build()
        ));
        // ... seven sample expenses inserted across the four categories
        log.info(\"Seeded demo user with {} categories\", categories.size());
    }
}
""", caption="config/DataSeeder.java (excerpt)")

    doc.add_heading("11.3 CORS Configuration", level=2)
    add_para(doc,
        "Because the React dev server runs on a different origin (port 5173) than the backend "
        "(port 8081), the browser blocks cross-origin XHRs by default. Spring’s "
        "`CorsConfigurationSource` whitelists the SPA’s origin and allows credentials, so "
        "`Authorization` headers are accepted."
    )
    add_code(doc, """
@Bean
public CorsConfigurationSource corsConfigurationSource() {
    CorsConfiguration cfg = new CorsConfiguration();
    cfg.setAllowedOrigins(List.of(allowedOrigins.split(\",\")));
    cfg.setAllowedMethods(List.of(\"GET\", \"POST\", \"PUT\", \"DELETE\", \"OPTIONS\"));
    cfg.setAllowedHeaders(List.of(\"*\"));
    cfg.setAllowCredentials(true);
    cfg.setMaxAge(3600L);
    UrlBasedCorsConfigurationSource src = new UrlBasedCorsConfigurationSource();
    src.registerCorsConfiguration(\"/**\", cfg);
    return src;
}
""", caption="config/SecurityConfig.java — CORS bean")

    page_break(doc)


def section_react_integration(doc: Document) -> None:
    doc.add_heading("12. Integration with the React Frontend", level=1)
    add_para(doc,
        "Although the focus of this report is the Java backend, a brief description of how the SPA "
        "consumes the API completes the picture."
    )

    doc.add_heading("12.1 The Contract", level=2)
    for line in [
        "Transport: HTTPS (HTTP in dev). All payloads JSON.",
        "Authentication: JWT in the `Authorization: Bearer …` header. The token is also "
        "set as an `HttpOnly` cookie (`AUTH_TOKEN`) by the backend as a fallback.",
        "Errors: every non-2xx response is a JSON `ApiError` with `status`, `error`, `message`, "
        "and optional `fieldErrors`.",
        "CORS: backend whitelists the SPA origin via `CORS_ALLOWED_ORIGINS`.",
    ]:
        add_bullet(doc, line)

    doc.add_heading("12.2 What the SPA Does", level=2)
    add_para(doc,
        "The React app is a thin client — it has no business logic of its own. After login it "
        "stores the JWT in `localStorage`, attaches it to every subsequent `fetch` call, and "
        "redirects to `/login` whenever the backend returns 401. The dashboard simply calls "
        "`GET /api/expenses/summary?month=YYYY-MM` and renders the result with Chart.js."
    )

    doc.add_heading("12.3 What This Means for the Backend", level=2)
    for line in [
        "Statelessness: the backend never holds session state for the SPA — every request is "
        "self-contained, validated against the JWT.",
        "Cacheability: GETs are pure functions of the (path, query, JWT) tuple, so HTTP caching "
        "would be straightforward to add later.",
        "Independent deployment: the React bundle can be hosted on any static CDN; the Java jar "
        "can run anywhere with a JVM. They are coupled only by the JSON contract.",
    ]:
        add_bullet(doc, line)

    page_break(doc)


def section_testing(doc: Document) -> None:
    doc.add_heading("13. Testing Strategy", level=1)

    doc.add_heading("13.1 Approach", level=2)
    add_para(doc,
        "Tests are written with JUnit 5, AssertJ, and Spring Boot Test. They run against a "
        "real Hibernate + H2 stack inside a Spring application context — there are no mocks of the "
        "persistence layer. Each test class uses an in-memory H2 schema scoped to that class, and "
        "every test method is wrapped in a transaction that rolls back at the end, so tests cannot "
        "interfere with each other."
    )

    doc.add_heading("13.2 AuthServiceTest", level=2)
    add_code(doc, """
@SpringBootTest
@TestPropertySource(properties = {
        \"spring.datasource.url=jdbc:h2:mem:authtest;DB_CLOSE_DELAY=-1\",
        \"app.jwt.secret=test-secret-test-secret-test-secret-32b-min-please\"
})
@Transactional
class AuthServiceTest {

    @Autowired AuthService authService;
    @Autowired UserRepository userRepository;

    @Test
    void registersAndIssuesToken() {
        var res = authService.register(
                new RegisterRequest(\"alice\", \"alice@example.com\", \"password123\"));
        assertThat(res.token()).isNotBlank();
        assertThat(userRepository.existsByUsername(\"alice\")).isTrue();
    }

    @Test
    void rejectsDuplicateUsername() {
        authService.register(new RegisterRequest(\"bob\", \"bob@example.com\", \"password123\"));
        assertThatThrownBy(() ->
                authService.register(new RegisterRequest(\"bob\", \"o@e.com\", \"password123\")))
            .isInstanceOf(BadRequestException.class);
    }

    @Test
    void loginFailsWithWrongPassword() {
        authService.register(new RegisterRequest(\"dave\", \"d@e.com\", \"password123\"));
        assertThatThrownBy(() ->
                authService.login(new LoginRequest(\"dave\", \"wrong\")))
            .isInstanceOf(BadCredentialsException.class);
    }
}
""", caption="src/test/java/.../auth/AuthServiceTest.java (excerpt)")

    doc.add_heading("13.3 ExpenseServiceTest", level=2)
    add_para(doc,
        "The expense tests cover the most security-critical invariant of the system: a user can "
        "never see, modify, or delete another user’s expenses. They exercise every code path that "
        "applies the `(id, userId)` filter."
    )
    add_code(doc, """
@Test
void otherUsersExpensesAreNotVisible() {
    expenseService.create(userId, new ExpenseRequest(
            new BigDecimal(\"12.50\"), \"Lunch\", LocalDate.of(2026, 4, 15), foodCategoryId));

    var list = expenseService.search(otherUserId, null, null, null);
    assertThat(list).isEmpty();
}

@Test
void cannotDeleteAnotherUsersExpense() {
    var e = expenseService.create(userId, new ExpenseRequest(
            new BigDecimal(\"12.50\"), \"Lunch\", LocalDate.of(2026, 4, 15), foodCategoryId));

    assertThatThrownBy(() -> expenseService.delete(otherUserId, e.id()))
            .isInstanceOf(NotFoundException.class);
}
""", caption="ExpenseServiceTest — ownership scoping")

    add_para(doc,
        "A separate test exercises the monthly summary aggregation, asserting that expenses "
        "outside the requested month are excluded and that the breakdown is sorted descending by "
        "total."
    )

    page_break(doc)


def section_build(doc: Document) -> None:
    doc.add_heading("14. Build & Deployment", level=1)

    doc.add_heading("14.1 Building with Maven", level=2)
    add_para(doc,
        "The project uses the Maven Wrapper, which bootstraps a known Maven version on first run. "
        "There is no need for a globally installed Maven."
    )
    add_code(doc, """
# compile + run all tests
./mvnw test

# package as an executable jar
./mvnw -DskipTests package
# → target/expense-tracker-0.0.1-SNAPSHOT.jar

# run the packaged app
java -jar target/expense-tracker-0.0.1-SNAPSHOT.jar
""", caption="terminal")

    doc.add_heading("14.2 Running the Application (development)", level=2)
    add_para(doc,
        "During development, `./mvnw spring-boot:run` is convenient because it integrates with the "
        "Spring Boot DevTools auto-restart. The application picks up `application.properties` from "
        "the classpath; environment variables override individual properties."
    )
    add_code(doc, """
# minimal run
./mvnw spring-boot:run

# with overrides
SERVER_PORT=9000 \\
JWT_SECRET=$(openssl rand -base64 48) \\
CORS_ALLOWED_ORIGINS=https://expense.example.com \\
./mvnw spring-boot:run
""", caption="terminal")

    doc.add_heading("14.3 Production Considerations", level=2)
    for line in [
        "Replace H2 with Postgres or MySQL by changing `spring.datasource.url`, adding the JDBC driver "
        "to the pom, and switching to a migration tool such as Flyway.",
        "Set `JWT_SECRET` to a real random secret (≥ 48 bytes recommended).",
        "Set `spring.h2.console.enabled=false` (or remove H2 entirely).",
        "Restrict `CORS_ALLOWED_ORIGINS` to the production frontend origin.",
        "Front the JVM with HTTPS via a reverse proxy (Nginx, Caddy, or a managed platform).",
    ]:
        add_bullet(doc, line)

    page_break(doc)


def section_conclusion(doc: Document) -> None:
    doc.add_heading("15. Conclusion", level=1)

    doc.add_heading("15.1 Summary", level=2)
    add_para(doc,
        "The Expense Tracker backend demonstrates how a small but realistic domain can be built "
        "cleanly using Spring Boot’s opinionated stack. Layered architecture, dependency injection, "
        "JPA-based persistence, filter-based security, declarative validation, and a tightly scoped "
        "REST API combine to produce roughly 1,300 lines of Java that exercise most of the "
        "platform’s core capabilities."
    )

    doc.add_heading("15.2 Key Takeaways", level=2)
    for line in [
        "Spring Boot eliminates ceremony — auto-configuration, component scanning, and starters "
        "let the developer focus on domain code rather than wiring.",
        "Java records are an excellent fit for DTOs: immutable, concise, no boilerplate.",
        "Stateless JWT authentication is straightforward to integrate with Spring Security via a "
        "single custom filter.",
        "The repository abstraction in Spring Data JPA removes virtually all hand-written query "
        "code; `@Query` is reserved for the small set of cases where method-name derivation is "
        "insufficient (here, the monthly aggregation).",
        "Per-user data scoping must be enforced consistently in the service layer — at every read "
        "and write — because relying on the URL alone (e.g. `/users/{id}/expenses`) is not enough "
        "if the URL is user-controllable.",
    ]:
        add_bullet(doc, line)

    doc.add_heading("15.3 Future Enhancements", level=2)
    for line in [
        "Refresh tokens with rotation; move JWT to an HttpOnly cookie to defend against XSS.",
        "Budget per category with a monthly cap; render a progress bar on the dashboard.",
        "CSV import / export of expenses.",
        "Recurring expenses (subscriptions, rent).",
        "Postgres + Flyway migration; eliminate Hibernate’s `ddl-auto=update` in production.",
        "Pagination + cursor for the expenses list.",
        "Containerise with Docker; add a CI workflow (build, test, image push).",
    ]:
        add_bullet(doc, line)


def build():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)

        doc = Document()
        # default style
        doc.styles["Normal"].font.size = Pt(11)
        doc.styles["Normal"].font.name = "Calibri"

        add_title_page(doc)
        add_toc(doc)
        section_intro(doc)
        section_tech_stack(doc)
        section_hld(doc, tmpdir)
        section_project_structure(doc)
        section_domain_model(doc, tmpdir)
        section_auth(doc, tmpdir)
        section_categories(doc)
        section_expenses(doc, tmpdir)
        section_dashboard(doc, tmpdir)
        section_cross_cutting(doc)
        section_config(doc)
        section_react_integration(doc)
        section_testing(doc)
        section_build(doc)
        section_conclusion(doc)

        doc.save(str(OUT_PATH))
        print(f"\nWrote {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
