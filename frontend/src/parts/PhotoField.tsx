"use client";
import { useEffect, useId, useState } from "react";
import { Icon } from "./Icon";

const MAX_BYTES = 5 * 1024 * 1024; // the same as in backend/core/uploads.py

type Props = { name: string; label: string; current: string | null; round?: boolean; error?: string };

/** Choose a picture and see it before saving. */
export function PhotoField({ name, label, current, round = false, error }: Props) {
  const id = useId();
  const [chosen, setChosen] = useState<string | null>(null);
  const [problem, setProblem] = useState("");
  useEffect(() => () => { if (chosen) URL.revokeObjectURL(chosen); }, [chosen]);
  const shown = chosen ?? current;
  return (
    <div className="m-field">
      <label htmlFor={id}>{label}</label>
      {shown && (round ? <img className="m-face" src={shown} alt="" /> : <div className="m-cover"><img className="m-photo" src={shown} alt="" /></div>)}
      <input
        className="m-input m-input--file" id={id} name={name} type="file" accept="image/jpeg,image/png,image/webp"
        aria-describedby={`${id}-help`} aria-invalid={problem || error ? true : undefined}
        onChange={(event) => {
          const file = event.target.files?.[0];
          const tooBig = Boolean(file && file.size > MAX_BYTES);
          setProblem(tooBig ? "The picture is larger than 5 MB. Choose a smaller one." : "");
          if (tooBig) event.target.value = "";
          setChosen(file && !tooBig ? URL.createObjectURL(file) : null);
        }}
      />
      <span className="m-help" id={`${id}-help`}>JPG, PNG or WebP, up to 5 MB.</span>
      {(problem || error) && <span className="m-error" role="alert"><Icon name="alert" />{problem || error}</span>}
    </div>
  );
}
