"use client";
import { useEffect, useRef, useState } from "react";
import { Icon } from "@/parts/Icon";

const EVERY_MS = 150;
const WIDTH = 480; // enough to read the code, small enough for an old phone

type State = "off" | "starting" | "on" | "refused" | "missing" | "insecure";
const PROBLEMS: Partial<Record<State, string>> = {
  refused: "The camera is blocked. Allow it in the settings of your browser, then try again.",
  missing: "No camera was found. Use the guest list below.",
  insecure: "The camera only works on a page that starts with https (or on localhost).",
};

/** Reads QR codes with the camera. The pictures never leave the phone. */
export function Scanner({ onCode }: { onCode: (code: string) => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const [state, setState] = useState<State>("off");
  const wanted = state === "starting" || state === "on";

  useEffect(() => {
    if (!wanted) return;
    let stopped = false;
    let stream: MediaStream | null = null;
    let timer: ReturnType<typeof setTimeout>;
    const canvas = document.createElement("canvas");
    const paper = canvas.getContext("2d", { willReadFrequently: true });

    async function start() {
      if (!navigator.mediaDevices?.getUserMedia) return setState("insecure");
      try {
        const [{ default: readQr }, camera] = await Promise.all([
          import("jsqr"),
          navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false }),
        ]);
        stream = camera;
        const screen = video.current;
        if (stopped || !screen) return stop();
        screen.srcObject = camera;
        await screen.play();
        setState("on");
        const look = () => {
          if (stopped) return;
          if (paper && screen.videoWidth) {
            canvas.width = WIDTH;
            canvas.height = Math.round((WIDTH * screen.videoHeight) / screen.videoWidth);
            paper.drawImage(screen, 0, 0, canvas.width, canvas.height);
            const picture = paper.getImageData(0, 0, canvas.width, canvas.height);
            const found = readQr(picture.data, picture.width, picture.height, { inversionAttempts: "dontInvert" });
            if (found?.data) onCode(found.data);
          }
          timer = setTimeout(look, EVERY_MS);
        };
        look();
      } catch (error) {
        if (!stopped) setState((error as Error).name === "NotAllowedError" ? "refused" : "missing");
        stop();
      }
    }
    function stop() {
      stream?.getTracks().forEach((track) => track.stop());
    }
    void start();
    return () => {
      stopped = true;
      clearTimeout(timer);
      stop();
    };
  }, [wanted, onCode]);

  return (
    <section className="m-card m-card--stack">
      <div className="m-scan">
        <video ref={video} muted playsInline hidden={state !== "on"} aria-label="Camera" />
        {state !== "on" && (
          <div className="m-empty">
            <p className="m-dim">{PROBLEMS[state] ?? (state === "starting" ? "Starting the camera…" : "Point the camera at the QR code of a ticket.")}</p>
            {state !== "starting" && <button className="m-btn" type="button" onClick={() => setState("starting")}><Icon name="scan" />Start scanning</button>}
          </div>
        )}
      </div>
      {state === "on" && <button className="m-btn m-btn--soft" type="button" onClick={() => setState("off")}>Stop scanning</button>}
    </section>
  );
}
