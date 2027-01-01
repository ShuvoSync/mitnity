"use client";
import { useId, type ComponentProps, type ReactNode } from "react";
import { Icon } from "./Icon";

type Base = { label: string; help?: ReactNode; error?: string };

function Frame({ id, label, help, error, children }: Base & { id: string; children: ReactNode }) {
  return (
    <div className="m-field">
      <label htmlFor={id}>{label}</label>
      {children}
      {help && <span className="m-help" id={`${id}-help`}>{help}</span>}
      {error && <span className="m-error" id={`${id}-error`}><Icon name="alert" />{error}</span>}
    </div>
  );
}

const describe = (id: string, { help, error }: Base) => ({
  id,
  "aria-invalid": error ? true : undefined,
  "aria-describedby": [help && `${id}-help`, error && `${id}-error`].filter(Boolean).join(" ") || undefined,
});

/** Name above, field, help or error under it. */
export function Field({ label, help, error, className = "", ...input }: Base & ComponentProps<"input">) {
  const id = useId();
  const base = { label, help, error };
  return <Frame id={id} {...base}><input className={`m-input ${className}`} {...input} {...describe(id, base)} /></Frame>;
}

export function TextArea({ label, help, error, ...input }: Base & ComponentProps<"textarea">) {
  const id = useId();
  const base = { label, help, error };
  return <Frame id={id} {...base}><textarea className="m-input" {...input} {...describe(id, base)} /></Frame>;
}

export function Select({ label, help, error, options, ...input }: Base & ComponentProps<"select"> & { options: [value: string, name: string][] }) {
  const id = useId();
  const base = { label, help, error };
  return (
    <Frame id={id} {...base}>
      <select className="m-input" {...input} {...describe(id, base)}>
        {options.map(([value, name]) => <option key={value} value={value}>{name}</option>)}
      </select>
    </Frame>
  );
}
