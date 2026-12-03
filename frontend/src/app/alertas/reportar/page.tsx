import type { Metadata } from "next";

import { ReportAlertView } from "@/components/alerts/ReportAlertView";
import { RequireAuth } from "@/components/auth/RequireAuth";
import { LoadingScreen } from "@/components/ui/LoadingScreen";

export const metadata: Metadata = {
  title: "Publicar Alerta — Callejeros Río Cuarto",
  description:
    "Publicá una alerta de mascota perdida, avistada o en emergencia en Río Cuarto. Difusión comunitaria inmediata.",
};

export default function ReportAlertPage() {
  return (
    <RequireAuth fallback={<LoadingScreen message="Verificando sesión..." />}>
      <ReportAlertView />
    </RequireAuth>
  );
}
