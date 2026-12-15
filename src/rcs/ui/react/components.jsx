import React from "react";

export function Icon({ name, className = "" }) {
  const paths = {
    search: "M20 20l-4.5-4.5M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0Z",
    arrow: "M5 12h14m-6-6 6 6-6 6",
    grid: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"
  };
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className={"rcs-icon " + className}
      fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name] || paths.grid} />
    </svg>
  );
}

export function Button({ variant = "primary", className = "", type = "button", children, ...props }) {
  return (
    <button type={type} className={("rcs-button rcs-button--" + variant + " " + className).trim()} {...props}>
      {children}
    </button>
  );
}

export function Badge({ tone = "brand", dot = false, className = "", children }) {
  return (
    <span className={("rcs-badge rcs-badge--" + tone + " " + className).trim()}>
      {dot && <span className="rcs-badge-dot" aria-hidden="true" />}
      {children}
    </span>
  );
}

export function Card({ as: Element = "section", className = "", children, ...props }) {
  return <Element className={("rcs-card " + className).trim()} {...props}>{children}</Element>;
}
