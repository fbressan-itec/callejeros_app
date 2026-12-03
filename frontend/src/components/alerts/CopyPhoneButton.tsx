"use client";

import { useEffect, useState } from "react";

const FEEDBACK_MS = 2000;

type CopyStatus = "idle" | "copied" | "failed";

const COPY_LABELS: Record<CopyStatus, string> = {
  idle: "Copiar",
  copied: "✓ Copiado",
  failed: "No se pudo",
};

/** Copia el teléfono y avisa en el mismo botón (en lugar del `alert()` del maquetado). */
export function CopyPhoneButton({
  phone,
  className,
}: {
  phone: string;
  className: string;
}) {
  const [status, setStatus] = useState<CopyStatus>("idle");

  useEffect(() => {
    if (status === "idle") return;
    const timer = setTimeout(() => setStatus("idle"), FEEDBACK_MS);
    return () => clearTimeout(timer);
  }, [status]);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(phone);
      setStatus("copied");
    } catch {
      setStatus("failed");
    }
  }

  return (
    <button
      type="button"
      onClick={() => void handleCopy()}
      title="Copiar Teléfono"
      className={className}
    >
      <span aria-live="polite">{COPY_LABELS[status]}</span>
    </button>
  );
}
