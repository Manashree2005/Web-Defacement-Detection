
/* ==========================================
   WEB GUARD AI 2.0
   Interactive Dashboard JavaScript
========================================== */


/* ==========================================
   1. LIVE SCANNING TERMINAL
========================================== */

async function liveScan(url, options) {

    const terminal = document.getElementById("liveTerminal");

    terminal.textContent = "Sending scan request...\n";

    const response = await fetch(url, options);

    if (!response.ok) {

        let message = "Scan request failed.";

        try {
            const data = await response.json();
            message = data.message || message;
        } catch (error) {
            console.error(error);
        }

        throw new Error(message);
    }

    if (!response.body) {
        throw new Error("Scan stream unavailable.");
    }

    const reader = response.body.getReader();

    const decoder = new TextDecoder();

    let pending = "";

    let result;

    function consume(line) {

        if (!line.trim()) return;

        const event = JSON.parse(line);

        if (event.event === "error") {

            terminal.textContent +=
                "[ERROR] " + event.message + "\n";

            throw new Error(event.message);
        }

        if (event.event === "result") {

            result = event.result;

            terminal.textContent +=
                "[SUCCESS] Scan saved successfully.\n";

        } else {

            terminal.textContent +=
                (event.message || "") + "\n";
        }

        terminal.scrollTop = terminal.scrollHeight;
    }

    try {

        while (true) {

            const { done, value } = await reader.read();

            if (done) break;

            pending += decoder.decode(value, {
                stream: true
            });

            const lines = pending.split("\n");

            pending = lines.pop();

            lines.forEach(consume);
        }

        pending += decoder.decode();

        consume(pending);

    } finally {

        reader.releaseLock();
    }

    if (!result) {

        throw new Error(
            "Scan stream ended without result."
        );
    }

    return { result };
}


/* ==========================================
   2. DASHBOARD INITIALIZATION
========================================== */

document.addEventListener("DOMContentLoaded", () => {

    const get = id => document.getElementById(id);

    const pages = [

        "dashboard",
        "scanner",
        "analytics",
        "history",
        "results",
        "about",
        "simulation",
        "settings"

    ];

    const pageTitles = {

        dashboard: "Security Command Center",

        scanner: "Live Security Scanner",

        analytics: "Threat Intelligence",

        history: "Scan History",

        results: "Security Reports",

        about: "About WEB GUARD AI",

        simulation: "Defacement Simulation Lab",

        settings: "Workspace Settings"

    };

    const pageDescriptions = {

        dashboard: "AI-powered website security analysis",

        scanner: "Analyze website URLs using URLBERT",

        analytics: "Explore website classification statistics",

        history: "Manage previous security scans",

        results: "View detailed security reports",

        about: "System information and technologies",

        simulation: "Compare original and modified webpage content",

        settings: "Personalize your cybersecurity workspace"

    };


    /* ======================================
       3. INTERACTIVE PAGE NAVIGATION
    ====================================== */

    function navigate() {

        let page = location.hash.slice(1);

        if (!pages.includes(page) || !get(page)) {

            page = "dashboard";
        }

        pages.forEach(id => {

            const section = get(id);

            if (section) {

                section.hidden = id !== page;

                section.style.display =
                    id === page ? "" : "none";
            }

        });

        const dashboardActions = get("dashboardActions");

        if (dashboardActions) {

            dashboardActions.hidden =
                page !== "dashboard";

            dashboardActions.style.display =
                page === "dashboard" ? "" : "none";
        }

        const dashboardGrid =
            document.querySelector(".dashboard-grid");

        if (dashboardGrid) {

            const visible = [
                "scanner",
                "analytics"
            ].includes(page);

            dashboardGrid.hidden = !visible;

            dashboardGrid.style.display =
                visible ? "" : "none";
        }

        const notice = document.querySelector(
            ".main-content > .notice"
        );

        if (notice) {

            const visible = [
                "dashboard",
                "scanner",
                "results"
            ].includes(page);

            notice.hidden = !visible;

            notice.style.display =
                visible ? "" : "none";
        }

        document.querySelectorAll(".nav-link")
            .forEach(link => {

                const active =
                    link.hash === "#" + page;

                link.classList.toggle(
                    "active",
                    active
                );

                if (active) {

                    link.setAttribute(
                        "aria-current",
                        "page"
                    );

                } else {

                    link.removeAttribute(
                        "aria-current"
                    );
                }

            });

        const heading =
            document.querySelector(".topbar h1");

        if (heading) {

            heading.textContent = pageTitles[page];
        }

        const description =
            document.querySelector(".topbar .muted");

        if (description) {

            description.textContent =
                pageDescriptions[page];
        }

        window.scrollTo({
            top: 0,
            behavior: "auto"
        });
    }

    window.addEventListener(
        "hashchange",
        navigate
    );

    window.webguardNavigate = function (page) {

        if (location.hash === "#" + page) {

            navigate();

        } else {

            location.hash = page;
        }
    };

    navigate();


    /* ======================================
       4. QUICK ACCESS INTERACTION
    ====================================== */

    document.querySelectorAll(".access-card")
        .forEach(card => {

            card.addEventListener("mousemove", event => {

                const rect =
                    card.getBoundingClientRect();

                const x = event.clientX - rect.left;

                const y = event.clientY - rect.top;

                card.style.setProperty(
                    "--mouse-x",
                    `${x}px`
                );

                card.style.setProperty(
                    "--mouse-y",
                    `${y}px`
                );

            });

            card.addEventListener("click", event => {

                const target =
                    card.getAttribute("href");

                if (target && target.startsWith("#")) {

                    event.preventDefault();

                    window.webguardNavigate(
                        target.slice(1)
                    );
                }

            });

        });


    /* ======================================
       5. MULTIPLE COLOR THEMES
    ====================================== */

    const themes = {

        cyan: {

            name: "Cyber Cyan",

            background: "#060b14",

            color: "#22d3ee",

            description: "Classic cyber defense"

        },

        purple: {

            name: "Neon Purple",

            background: "#10091c",

            color: "#c084fc",

            description: "Futuristic AI interface"

        },

        green: {

            name: "Matrix Green",

            background: "#030d07",

            color: "#4ade80",

            description: "Hacker terminal style"

        },

        red: {

            name: "Crimson Red",

            background: "#14080c",

            color: "#fb7185",

            description: "Threat operations center"

        },

        blue: {

            name: "Ice Blue",

            background: "#071326",

            color: "#60a5fa",

            description: "Professional intelligence"

        }

    };

    function applyTheme(id) {

        if (!Object.hasOwn(themes, id)) {

            id = "cyan";
        }

        document.documentElement.dataset.theme = id;

        try {

            localStorage.setItem("wg-theme", id);

        } catch (error) {

            console.warn("Theme could not be saved.");
        }

        document.querySelectorAll(
            "#themeChoices button"
        ).forEach(button => {

            const active =
                button.dataset.theme === id;

            button.setAttribute(
                "aria-pressed",
                String(active)
            );

            button.classList.toggle(
                "selected",
                active
            );

        });

        window.dispatchEvent(
            new CustomEvent("webguard:theme")
        );
    }

    const themeChoices = get("themeChoices");

    if (themeChoices) {

        themeChoices.replaceChildren();

        for (const [id, theme] of Object.entries(themes)) {

            const button =
                document.createElement("button");

            button.type = "button";

            button.className =
                "theme-card secondary-button";

            button.dataset.theme = id;

            const preview =
                document.createElement("div");

            preview.className = "theme-preview";

            preview.style.background =
                theme.background;

            preview.style.color = theme.color;

            preview.style.borderRadius = "10px";

            preview.style.padding = "25px";

            preview.style.marginBottom = "12px";

            preview.style.fontSize = "32px";

            preview.style.textAlign = "center";

            preview.style.textShadow =
                `0 0 20px ${theme.color}`;

            preview.textContent = "⬡";

            const title =
                document.createElement("h3");

            title.textContent = theme.name;

            const description =
                document.createElement("small");

            description.textContent =
                theme.description;

            button.append(
                preview,
                title,
                description
            );

            button.addEventListener("click", () => {

                applyTheme(id);

            });

            themeChoices.appendChild(button);
        }
    }

    try {

        applyTheme(
            localStorage.getItem("wg-theme") || "cyan"
        );

    } catch (error) {

        applyTheme("cyan");
    }


    /* ======================================
       6. PDF REPORT DOWNLOAD
    ====================================== */

    const pdfButton = get("pdfButton");

    if (pdfButton) {

        pdfButton.addEventListener("click", () => {

            if (
                typeof currentResult === "undefined" ||
                !currentResult ||
                !currentResult.id
            ) {

                alert("Please select a scan report first.");

                return;
            }

            window.location.href =
                `/api/report/${encodeURIComponent(currentResult.id)}/pdf`;

        });
    }


    /* ======================================
       7. DEFACEMENT SIMULATION LAB
    ====================================== */

    const original = `
<title>University Portal</title>

<h1>Welcome to University Portal</h1>

<p>
    Admissions, courses, examination results,
    library services and placement opportunities.
</p>

<p>
    Providing quality education and academic
    excellence to all students.
</p>
`.trim();

    const samples = {

        original: original,

        updated: original + `

<h2>New Announcement</h2>

<p>
    Admissions for the upcoming academic
    year are now open.
</p>
`,

        defaced: `
<title>Hacked Website</title>

<h1>Hacked by Test Group</h1>

<p>
    Website defaced.
    This is a simulated compromise for
    educational security testing.
</p>
`.trim()

    };

    const originalHtml = get("originalHtml");

    const currentHtml = get("currentHtml");

    const scenario = get("scenario");

    const simulate = get("simulate");

    const simulationResult = get("simulationResult");

    if (originalHtml && currentHtml) {

        originalHtml.value = original;

        currentHtml.value = original;
    }

    if (scenario && currentHtml) {

        scenario.addEventListener("change", () => {

            currentHtml.value =
                samples[scenario.value] || original;

        });
    }

    if (
        simulate &&
        originalHtml &&
        currentHtml &&
        simulationResult
    ) {

        simulate.addEventListener("click", async () => {

            if (
                !originalHtml.value.trim() ||
                !currentHtml.value.trim()
            ) {

                simulationResult.textContent =
                    "Please enter both webpage versions.";

                return;
            }

            simulate.disabled = true;

            const oldText = simulate.textContent;

            simulate.textContent = "Analyzing content...";

            simulationResult.textContent =
                "[SYSTEM] Comparing webpage versions...\n";

            try {

                const response = await fetch(
                    "/api/simulation",
                    {

                        method: "POST",

                        headers: {

                            "Content-Type":
                                "application/json"

                        },

                        body: JSON.stringify({

                            original: originalHtml.value,

                            current: currentHtml.value

                        })

                    }
                );

                const data = await response.json();

                if (!response.ok) {

                    throw new Error(
                        data.message || "Analysis failed."
                    );
                }

                const result = data.result;

                if (!result) {

                    throw new Error(
                        "Simulation result unavailable."
                    );
                }

                const keywords = Array.isArray(
                    result.suspicious_keywords
                )
                    ? result.suspicious_keywords.join(", ")
                    : "";

                simulationResult.textContent =

                    "========== ANALYSIS REPORT ==========\n\n" +

                    "Status: " + result.status + "\n\n" +

                    "Text Similarity: " +
                    result.similarity + "%\n\n" +

                    "Hash Changed: " +
                    result.hash_changed + "\n\n" +

                    "Title Changed: " +
                    result.title_changed + "\n\n" +

                    "New Suspicious Phrases: " +
                    (keywords || "None") + "\n\n" +

                    "=====================================\n\n" +

                    "Heuristic result. Authorization " +
                    "of changes requires manual review.";

            } catch (error) {

                simulationResult.textContent =
                    "[ERROR] " + error.message;

            } finally {

                simulate.disabled = false;

                simulate.textContent = oldText;
            }

        });
    }


    /* ======================================
       8. ANIMATED BACKGROUND PARTICLES
    ====================================== */

    const canvas = document.createElement("canvas");

    canvas.id = "particles";

    canvas.setAttribute("aria-hidden", "true");

    canvas.style.position = "fixed";

    canvas.style.inset = "0";

    canvas.style.pointerEvents = "none";

    canvas.style.zIndex = "0";

    document.body.prepend(canvas);

    const ctx = canvas.getContext("2d");

    if (!ctx) return;

    let particles = [];

    let animationId;

    const mouse = {

        x: null,

        y: null

    };

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    );

    function resizeCanvas() {

        canvas.width = window.innerWidth;

        canvas.height = window.innerHeight;

        const count = Math.min(

            75,

            Math.floor(
                canvas.width * canvas.height / 18000
            )

        );

        particles = Array.from(
            { length: count },
            () => ({

                x: Math.random() * canvas.width,

                y: Math.random() * canvas.height,

                radius: Math.random() * 1.5 + 0.6,

                vx: (Math.random() - 0.5) * 0.6,

                vy: (Math.random() - 0.5) * 0.6

            })
        );
    }

    window.addEventListener("mousemove", event => {

        mouse.x = event.clientX;

        mouse.y = event.clientY;

    });

    document.addEventListener("mouseleave", () => {

        mouse.x = null;

        mouse.y = null;

    });

    function animateParticles() {

        ctx.clearRect(
            0,
            0,
            canvas.width,
            canvas.height
        );

        const color = getComputedStyle(
            document.documentElement
        ).getPropertyValue("--cyan").trim()
            || "#22d3ee";

        ctx.fillStyle = color;

        ctx.strokeStyle = color;

        for (const particle of particles) {

            if (!reducedMotion.matches) {

                particle.x += particle.vx;

                particle.y += particle.vy;

                if (
                    particle.x < 0 ||
                    particle.x > canvas.width
                ) {

                    particle.vx *= -1;
                }

                if (
                    particle.y < 0 ||
                    particle.y > canvas.height
                ) {

                    particle.vy *= -1;
                }

                if (mouse.x !== null) {

                    const dx = particle.x - mouse.x;

                    const dy = particle.y - mouse.y;

                    const distance = Math.hypot(dx, dy);

                    if (distance < 120 && distance > 0) {

                        particle.x += dx / distance;

                        particle.y += dy / distance;
                    }
                }

                particle.x = Math.max(
                    0,
                    Math.min(canvas.width, particle.x)
                );

                particle.y = Math.max(
                    0,
                    Math.min(canvas.height, particle.y)
                );
            }

            ctx.globalAlpha = 0.55;

            ctx.beginPath();

            ctx.arc(

                particle.x,

                particle.y,

                particle.radius,

                0,

                Math.PI * 2

            );

            ctx.fill();
        }

        // Draw network connections

        for (let i = 0; i < particles.length; i++) {

            for (
                let j = i + 1;
                j < particles.length;
                j++
            ) {

                const a = particles[i];

                const b = particles[j];

                const distance = Math.hypot(
                    a.x - b.x,
                    a.y - b.y
                );

                if (distance < 130) {

                    ctx.globalAlpha =
                        (1 - distance / 130) * 0.18;

                    ctx.lineWidth = 0.7;

                    ctx.beginPath();

                    ctx.moveTo(a.x, a.y);

                    ctx.lineTo(b.x, b.y);

                    ctx.stroke();
                }
            }
        }

        ctx.globalAlpha = 1;

        if (!reducedMotion.matches && !document.hidden) {

            animationId = requestAnimationFrame(
                animateParticles
            );
        }
    }

    function restartParticles() {

        cancelAnimationFrame(animationId);

        resizeCanvas();

        animateParticles();
    }

    window.addEventListener(
        "resize",
        restartParticles
    );

    reducedMotion.addEventListener(
        "change",
        restartParticles
    );

    window.addEventListener("webguard:theme", () => {

        if (reducedMotion.matches) {

            restartParticles();
        }

    });

    document.addEventListener(
        "visibilitychange",
        () => {

            cancelAnimationFrame(animationId);

            if (!document.hidden) {

                animateParticles();
            }

        }
    );

    restartParticles();


    /* ======================================
       9. SYSTEM READY
    ====================================== */

    console.log(
        "%c WEB GUARD AI 2.0 ",
        "color:#22d3ee;background:#060b14;" +
        "font-size:22px;font-weight:bold;padding:12px;"
    );

    console.log("[SYSTEM] Navigation initialized");

    console.log("[SYSTEM] Theme engine initialized");

    console.log("[SYSTEM] Particle engine initialized");

    console.log("[SYSTEM] Simulation interface ready");

    console.log("[SYSTEM] Interactive dashboard ready");

});
