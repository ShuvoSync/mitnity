"use client";
import { useEffect, useId, useRef, type ReactNode } from "react";

type Props = { title: string; open: boolean; onClose: () => void; children: ReactNode };

/** The browser's own dialog: it keeps the keyboard inside, and Escape closes it. */
export function Dialog({ title, open, onClose, children }: Props) {
  const box = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    if (open) box.current?.showModal();
    else box.current?.close();
  }, [open]);
  return (
    <dialog ref={box} className="m-dialog" aria-labelledby={id} onClose={onClose}>
      <h2 className="m-card-big" id={id}>{title}</h2>
      {open && children}
    </dialog>
  );
}

type AskProps = Omit<Props, "children"> & {
  text: ReactNode;
  keep: string;
  action: string;
  busy: boolean;
  error?: string;
  onYes: () => void;
};

/** "Are you sure?" The only place for the red button. */
export function Ask({ text, keep, action, busy, error, onYes, ...dialog }: AskProps) {
  return (
    <Dialog {...dialog}>
      <p className="m-dim">{text}</p>
      {error && <p className="m-error" role="alert">{error}</p>}
      <div className="m-row">
        <button className="m-btn m-btn--soft" type="button" onClick={dialog.onClose}>{keep}</button>
        <button className="m-btn m-btn--bad" type="button" disabled={busy} onClick={onYes}>{action}</button>
      </div>
    </Dialog>
  );
}
