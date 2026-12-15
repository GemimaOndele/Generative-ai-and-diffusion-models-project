import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./design-system.css";

const MODULE_LABELS = Object.freeze({
  "session-overview": "Ma session",
  "role-dashboard": "Tableau de bord",
  "business-panel": "Dossiers & interventions",
  "inventory-panel": "Stock & achats",
  "messages-panel": "Messages",
  "equipment-monitor": "Parc & flux",
  "maintenance-assistant": "RoboCare AI",
  "data-panel": "Données & qualité",
  "monitor-panel": "Monitoring",
  "account-panel": "Administration"
});

const ROLE_LABELS = Object.freeze({
  it_admin: "Administrateur IT",
  biomedical_manager: "Responsable biomédical",
  biomedical_technician: "Technicien biomédical",
  clinical_staff: "Médecin",
  operator: "Manipulateur",
  midwife: "Sage-femme",
  finance: "Finance",
  procurement: "Achats",
  supplier: "Fournisseur"
});

function Icon({ name }) {
  const paths = {
    search: "M20 20l-4.5-4.5M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0Z",
    arrow: "M5 12h14m-6-6 6 6-6 6",
    grid: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"
  };
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className="rcs-icon" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name] || paths.grid} />
    </svg>
  );
}

function StatusBadge({ children }) {
  return <span className="rcs-status-badge"><span aria-hidden="true" />{children}</span>;
}

function CommandBar() {
  const [query, setQuery] = useState("");
  const [activeId, setActiveId] = useState("role-dashboard");
  const [modules, setModules] = useState([]);
  const [open, setOpen] = useState(false);
  const [highlighted, setHighlighted] = useState(0);

  const readModules = () => {
    const links = Array.from(document.querySelectorAll("#workspace aside nav a"));
    return links
      .filter((link) => !link.hidden && link.getAttribute("href")?.startsWith("#"))
      .map((link) => {
        const id = link.getAttribute("href").slice(1);
        return { id, label: link.textContent.trim() || MODULE_LABELS[id] || id };
      });
  };

  useEffect(() => {
    const sync = (event) => {
      const id = event?.detail?.id;
      if (id) setActiveId(id);
      setModules(readModules());
    };
    const ready = () => {
      setModules(readModules());
      const current = document.getElementById("nav-current")?.textContent;
      const match = Object.entries(MODULE_LABELS).find(([, label]) => label === current);
      if (match) setActiveId(match[0]);
    };
    window.addEventListener("rcs:navigate", sync);
    window.addEventListener("rcs:workspace-ready", ready);
    ready();

    const shortcut = (event) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        document.getElementById("rcs-module-search")?.focus();
        setOpen(true);
      }
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", shortcut);
    return () => {
      window.removeEventListener("rcs:navigate", sync);
      window.removeEventListener("rcs:workspace-ready", ready);
      window.removeEventListener("keydown", shortcut);
    };
  }, []);

  const results = useMemo(() => {
    const needle = query.trim().toLocaleLowerCase("fr");
    if (!needle) return modules.slice(0, 5);
    return modules.filter((item) => item.label.toLocaleLowerCase("fr").includes(needle));
  }, [modules, query]);

  const activeLabel = MODULE_LABELS[activeId] || "Espace de travail";
  const role = ROLE_LABELS[document.body.dataset.role] || "Espace métier";

  function navigate(item) {
    const link = document.querySelector(
      `#workspace aside nav a[href="#${item.id}"]`
    );
    if (!link || link.hidden) return;
    link.click();
    setActiveId(item.id);
    setQuery("");
    setOpen(false);
    setHighlighted(0);
    document.getElementById("rcs-module-search")?.blur();
  }

  return (
    <section className="rcs-command-bar" aria-label="Outils de navigation">
      <div className="rcs-context">
        <span className="rcs-context-icon"><Icon name="grid" /></span>
        <div className="rcs-context-copy">
          <span className="rcs-overline">ESPACE DE TRAVAIL</span>
          <strong>{activeLabel}</strong>
          <span className="rcs-role-label">{role}</span>
        </div>
      </div>

      <div className="rcs-command-search">
        <label className="rcs-visually-hidden" htmlFor="rcs-module-search">
          Rechercher un module
        </label>
        <Icon name="search" />
        <input
          id="rcs-module-search"
          type="search"
          value={query}
          placeholder="Rechercher un module…"
          autoComplete="off"
          role="combobox"
          aria-expanded={open && results.length > 0}
          aria-controls="rcs-module-results"
          aria-autocomplete="list"
          onFocus={() => { setModules(readModules()); setOpen(true); }}
          onChange={(event) => { setQuery(event.target.value); setOpen(true); setHighlighted(0); }}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown" && results.length) {
              event.preventDefault();
              setOpen(true);
              setHighlighted((index) => (index + 1) % results.length);
            } else if (event.key === "ArrowUp" && results.length) {
              event.preventDefault();
              setHighlighted((index) => (index - 1 + results.length) % results.length);
            } else if (event.key === "Enter" && results[highlighted]) {
              event.preventDefault();
              navigate(results[highlighted]);
            }
          }}
        />
        <kbd>⌘ K</kbd>
        {open && results.length > 0 && (
          <div className="rcs-command-results" id="rcs-module-results" role="listbox"
            aria-label="Modules disponibles">
            {results.map((item, index) => (
              <button
                type="button"
                role="option"
                aria-selected={index === highlighted}
                className="rcs-command-result"
                key={item.id}
                onMouseEnter={() => setHighlighted(index)}
                onClick={() => navigate(item)}
              >
                <span className="rcs-result-icon"><Icon name="grid" /></span>
                <span>{item.label}</span>
                <Icon name="arrow" />
              </button>
            ))}
          </div>
        )}
      </div>

      <StatusBadge>Préproduction</StatusBadge>
    </section>
  );
}

const root = document.getElementById("rcs-react-command-bar");
if (root) createRoot(root).render(<CommandBar />);
