// Small presentational components shared by every page.

export function Button({ children, onClick, secondary, disabled, type = "button" }) {
  return (
    <button type={type} className={secondary ? "secondary" : ""} onClick={onClick} disabled={disabled}>
      {children}
    </button>
  );
}

export function Heading({ title, subtitle }) {
  return (
    <>
      <h1>{title}</h1>
      {subtitle && <p className="muted">{subtitle}</p>}
    </>
  );
}

export function Stats({ items }) {
  return (
    <div className="stats">
      {items.map(([name, value]) => (
        <section key={name}>
          <small>{name}</small>
          <strong>{value}</strong>
        </section>
      ))}
    </div>
  );
}

// A row of toggle buttons. options = [[value, label], ...]
export function Tags({ options, value, onChange, label }) {
  return (
    <div className="tags" role="group" aria-label={label}>
      {options.map(([key, text]) => (
        <button
          key={key}
          type="button"
          aria-pressed={value === key}
          className={value === key ? "" : "secondary"}
          onClick={() => onChange(key)}
        >
          {text}
        </button>
      ))}
    </div>
  );
}

export function ErrorNote({ error }) {
  if (!error) return null;
  return (
    <p role="alert" className="notice error">
      {error}
    </p>
  );
}

export function Notice({ children }) {
  return (
    <p role="status" className="notice">
      {children}
    </p>
  );
}

export function CodeBlock({ code }) {
  return (
    <pre>
      <code>{code}</code>
    </pre>
  );
}

export function Loading({ what = "" }) {
  return <p className="muted">Loading{what ? ` ${what}` : ""}…</p>;
}
